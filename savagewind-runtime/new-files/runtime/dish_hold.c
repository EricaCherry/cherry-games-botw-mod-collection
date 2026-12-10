// Hold Cooked Dishes native hooks (for 3D Dish Mod):
// Allows cooked dishes (PouchItemType::Food == 8) that have a 3D model to use the
// PauseMenu "Hold" button, spawn in Link's arms via CarryBox, and preserve their FULL
// cooked stats (hearts, extra yellow hearts/stamina/buff effect & duration, sell price,
// and recipe ingredients) across ALL hold/put-away/drop/pick-up paths:
//   - Pause Menu primary Hold (`f_7000d9784c` -> `f_7000d97a78`, which writes mGrabbedItems
//     and zeros mValue/mInInventory without calling `f_7000d9f0e8`)
//   - Secondary Hold (`f_7000d9f0e8` -> `rt_dish_record_grab`)
//   - Put Away in Pause Menu or in-world (`f_7000d9a8bc` -> `rt_dish_restore_ungrab`)
//   - Drop & Pick Up / in-world itemGet (`f_7000d921bc` -> `rt_dish_on_item_get` + `rt_dish_tick`)
#include "dish_hold.h"
#include "poly_romance.h"
#include "cpu.h"
#include "game_sites.h"
#include "hle.h"
#include "kernel.h"
#include "mods.h"
#include "rt.h"
#include <ctype.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_EXTRA_DISHES  256
#define MAX_DISH_NAME     64
#define MAX_POUCH_CACHE   128
#define MAX_GRAB_SLOTS    16
#define MAX_WORLD_DISHES  32
#define MAX_PENDING_REST  16
#define MAX_EXIST_PTRS    64
#define MAX_MODEL_CACHE   256

static int  g_init = 0;
static int  g_mode = 1; // 0=off, 1=auto (any Item_Cook_* with Model/<name>.sbfres or listed), 2=all Item_Cook_*
static int  g_extra_count = 0;
static char g_extra_names[MAX_EXTRA_DISHES][MAX_DISH_NAME];

typedef struct {
    char name[MAX_DISH_NAME];
    int  has_model;
} ModelCacheEntry;

static ModelCacheEntry g_model_cache[MAX_MODEL_CACHE];
static int             g_model_cache_count = 0;

// Full cooked-dish PouchItem snapshot (BotW 1.9.0 offsets verified from PauseMenuDataMgr):
//   +0x18 u32 mType (8 == Food)
//   +0x20 u32 mValue (quarter-hearts heal value / count)
//   +0x24 u8  mEquipped (always 0 for Food)
//   +0x25 u8  mInInventory (1 == present in inventory, 0 == removed/hidden)
//   +0x30 ptr mName.mStringTop (const char *)
//   +0x80 s32 mCookData.mHealthRecover
//   +0x84 s32 mCookData.mEffectDuration
//   +0x88 s32 mCookData.mSellPrice
//   +0x8c u32 mCookData.mEffect.x (float bits: effect type, -1.0f = none)
//   +0x90 u32 mCookData.mEffect.y (float bits: effect level)
//   +0x98 s32 mIngredients.mSize (5)
//   +0xa0 ptr mIngredients.mBuffer (sead::FixedSafeString<64> *[5])
typedef struct {
    uint64_t item_ptr;
    char     name[MAX_DISH_NAME];
    uint32_t saved_value;
    int32_t  health_recover;
    int32_t  effect_duration;
    int32_t  sell_price;
    uint32_t effect_x_bits;
    uint32_t effect_y_bits;
    int      has_ingredients;
    char     ingredients[5][64];
    int      from_cache;
    int      used;
} DishSnapshot;

typedef struct {
    DishSnapshot snap;
    uint64_t     existing[MAX_EXIST_PTRS];
    int          existing_count;
    int          ttl_frames;
    int          used;
} PendingRestore;

static DishSnapshot   g_pouch_cache[MAX_POUCH_CACHE]; // live pre-grab cache of all Food items in mItemLists
static DishSnapshot   g_grabs[MAX_GRAB_SLOTS];        // currently held dishes (by item_ptr)
static DishSnapshot   g_world_dishes[MAX_WORLD_DISHES]; // FIFO queue for itemGet restoration
static PendingRestore g_pending[MAX_PENDING_REST];
static uint64_t       g_preexisting_blanks[MAX_EXIST_PTRS];
static int            g_preexisting_blank_count = 0;
static uint64_t       g_pmdm_ptr_addr = 0;

void rt_dish_set_pmdm_ptr(uint64_t pmdm_ptr_addr) {
    if (pmdm_ptr_addr) g_pmdm_ptr_addr = pmdm_ptr_addr;
}

RT_ON_RESET(dish_hold_reset) {
    memset(g_pouch_cache, 0, sizeof g_pouch_cache);
    memset(g_grabs, 0, sizeof g_grabs);
    memset(g_world_dishes, 0, sizeof g_world_dishes);
    memset(g_pending, 0, sizeof g_pending);
    memset(g_preexisting_blanks, 0, sizeof g_preexisting_blanks);
    g_preexisting_blank_count = 0;
}

static bool dish_ptr_ok(uint64_t addr, size_t size) {
    if (!addr || addr + size < addr) return false;
    uint64_t top = HEAP_BASE + kernel_heap_size();
    if (addr >= HEAP_BASE && addr + size <= top) return true;
    if (addr >= GUEST_LO && addr + size <= GUEST_HI) return true;
    return false;
}

static void snapshot_read_from_pouch_item(DishSnapshot *dst, uint64_t item_ptr, uint32_t value) {
    memset(dst, 0, sizeof *dst);
    dst->item_ptr = item_ptr;
    dst->saved_value = value;
    dst->used = 1;
    if (!dish_ptr_ok(item_ptr, 0xa8)) return;

    uint64_t name_ptr = LD64(item_ptr + 0x30ull);
    if (dish_ptr_ok(name_ptr, 1)) {
        const char *ns = (const char *)(uintptr_t)name_ptr;
        snprintf(dst->name, sizeof dst->name, "%s", ns);
    }
    dst->health_recover  = (int32_t)LD32(item_ptr + 0x80ull);
    dst->effect_duration = (int32_t)LD32(item_ptr + 0x84ull);
    dst->sell_price      = (int32_t)LD32(item_ptr + 0x88ull);
    dst->effect_x_bits   = LD32(item_ptr + 0x8cull);
    dst->effect_y_bits   = LD32(item_ptr + 0x90ull);
    if (dst->saved_value == 0 && dst->health_recover > 0) {
        dst->saved_value = (uint32_t)dst->health_recover;
    }

    uint32_t ing_cnt = LD32(item_ptr + 0x98ull);
    uint64_t ing_arr = LD64(item_ptr + 0xa0ull);
    if (ing_cnt == 5 && dish_ptr_ok(ing_arr, 5 * 8)) {
        dst->has_ingredients = 1;
        for (int k = 0; k < 5; k++) {
            uint64_t ss = LD64(ing_arr + (uint64_t)k * 8ull);
            if (!dish_ptr_ok(ss, 0x14)) continue;
            uint64_t str_ptr = LD64(ss + 8ull);
            if (dish_ptr_ok(str_ptr, 1)) {
                snprintf(dst->ingredients[k], sizeof dst->ingredients[k], "%s", (const char *)(uintptr_t)str_ptr);
            }
        }
    }
}

static void snapshot_apply_to_pouch_item(uint64_t item_ptr, const DishSnapshot *src) {
    if (!dish_ptr_ok(item_ptr, 0xa8)) return;
    if (src->saved_value > 0 || src->from_cache) {
        ST32(item_ptr + 0x20ull, src->saved_value);
    }
    ST8(item_ptr + 0x24ull, 0u); // mEquipped = false (Food is never equipped)
    ST8(item_ptr + 0x25ull, 1u); // mInInventory = true
    ST32(item_ptr + 0x80ull, (uint32_t)src->health_recover);
    ST32(item_ptr + 0x84ull, (uint32_t)src->effect_duration);
    ST32(item_ptr + 0x88ull, (uint32_t)src->sell_price);
    ST32(item_ptr + 0x8cull, src->effect_x_bits);
    ST32(item_ptr + 0x90ull, src->effect_y_bits);

    if (src->has_ingredients) {
        uint32_t ing_cnt = LD32(item_ptr + 0x98ull);
        uint64_t ing_arr = LD64(item_ptr + 0xa0ull);
        if (ing_cnt == 5 && dish_ptr_ok(ing_arr, 5 * 8)) {
            for (int k = 0; k < 5; k++) {
                uint64_t ss = LD64(ing_arr + (uint64_t)k * 8ull);
                if (!dish_ptr_ok(ss, 0x14)) continue;
                uint64_t str_ptr = LD64(ss + 8ull);
                uint32_t buf_sz  = LD32(ss + 0x10ull);
                if (buf_sz > 1 && buf_sz <= 128 && dish_ptr_ok(str_ptr, buf_sz)) {
                    snprintf((char *)(uintptr_t)str_ptr, buf_sz, "%s", src->ingredients[k]);
                }
            }
        }
    }
}

static const DishSnapshot *pouch_cache_find(uint64_t item_ptr) {
    for (int i = 0; i < MAX_POUCH_CACHE; i++) {
        if (g_pouch_cache[i].used && g_pouch_cache[i].item_ptr == item_ptr) {
            return &g_pouch_cache[i];
        }
    }
    return NULL;
}

static void pouch_cache_put(const DishSnapshot *snap) {
    int free_idx = -1;
    for (int i = 0; i < MAX_POUCH_CACHE; i++) {
        if (g_pouch_cache[i].used && g_pouch_cache[i].item_ptr == snap->item_ptr) {
            g_pouch_cache[i] = *snap;
            return;
        }
        if (!g_pouch_cache[i].used && free_idx < 0) free_idx = i;
    }
    int slot = free_idx >= 0 ? free_idx : 0;
    g_pouch_cache[slot] = *snap;
}

static void record_grab_snapshot(const DishSnapshot *snap, const char *src_tag) {
    union { uint32_t u; float f; } ex = { .u = snap->effect_x_bits }, ey = { .u = snap->effect_y_bits };
    LOG("[dish_hold] %s %s ptr=%#llx val=%u hp=%d dur=%d price=%d eff=(%.1f,%.1f)\n",
        src_tag, snap->name, (unsigned long long)snap->item_ptr, snap->saved_value, snap->health_recover,
        snap->effect_duration, snap->sell_price, ex.f, ey.f);

    // 1. Store by item_ptr for PauseMenu / in-world ungrabItems restoration.
    int free_idx = -1, found = -1;
    for (int i = 0; i < MAX_GRAB_SLOTS; i++) {
        if (g_grabs[i].used && g_grabs[i].item_ptr == snap->item_ptr) { found = i; break; }
        if (!g_grabs[i].used && free_idx < 0) free_idx = i;
    }
    int slot = found >= 0 ? found : (free_idx >= 0 ? free_idx : 0);
    g_grabs[slot] = *snap;

    // 2. Also push onto FIFO world-dish queue (avoid duplicate push for the same item_ptr).
    for (int i = 0; i < MAX_WORLD_DISHES; i++) {
        if (g_world_dishes[i].used && g_world_dishes[i].item_ptr == snap->item_ptr) {
            g_world_dishes[i] = *snap;
            return;
        }
    }
    int wslot = -1;
    for (int i = 0; i < MAX_WORLD_DISHES; i++) {
        if (!g_world_dishes[i].used) { wslot = i; break; }
    }
    if (wslot < 0) {
        memmove(&g_world_dishes[0], &g_world_dishes[1], sizeof(DishSnapshot) * (MAX_WORLD_DISHES - 1));
        wslot = MAX_WORLD_DISHES - 1;
    }
    g_world_dishes[wslot] = *snap;
}

static void load_list_file(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) return;
    char line[128];
    while (fgets(line, sizeof(line), f) && g_extra_count < MAX_EXTRA_DISHES) {
        char *s = line;
        while (*s && isspace((unsigned char)*s)) s++;
        if (!*s || *s == '#') continue;
        size_t len = strlen(s);
        while (len > 0 && isspace((unsigned char)s[len - 1])) s[--len] = '\0';
        if (len > 0 && len < MAX_DISH_NAME) {
            memcpy(g_extra_names[g_extra_count], s, len + 1);
            g_extra_count++;
        }
    }
    fclose(f);
}

static void dish_hold_init(void) {
    if (g_init) return;
    g_init = 1;
    const char *env = getenv("SAVAGEWIND_HOLD_DISHES");
    if (env && *env) {
        if (strcmp(env, "0") == 0 || strcmp(env, "off") == 0) {
            g_mode = 0;
            return;
        }
        if (strcmp(env, "all") == 0 || strcmp(env, "ALL") == 0) {
            g_mode = 2;
            return;
        }
    }
    load_list_file("holdable_dishes.txt");
    const char *ov = getenv("SAVAGEWIND_ROMFS_OVERLAY");
    if (ov && *ov) {
        char path[1024];
        snprintf(path, sizeof(path), "%s/holdable_dishes.txt", ov);
        load_list_file(path);
    }
}

static int dish_has_mod_model(const char *name) {
    for (int i = 0; i < g_model_cache_count; i++) {
        if (strcmp(g_model_cache[i].name, name) == 0) {
            return g_model_cache[i].has_model;
        }
    }
    char rel[128], host[1024];
    snprintf(rel, sizeof(rel), "Model/%s.sbfres", name);
    int has = mods_find_file("", rel, host, sizeof(host), NULL, 0) ? 1 : 0;
    if (g_model_cache_count < MAX_MODEL_CACHE && strlen(name) < MAX_DISH_NAME) {
        strncpy(g_model_cache[g_model_cache_count].name, name, MAX_DISH_NAME - 1);
        g_model_cache[g_model_cache_count].name[MAX_DISH_NAME - 1] = '\0';
        g_model_cache[g_model_cache_count].has_model = has;
        g_model_cache_count++;
    }
    return has;
}

int rt_dish_can_hold(uint64_t cstr_addr) {
    dish_hold_init();
    if (g_mode == 0 || !cstr_addr) return 0;
    const char *name = (const char *)(uintptr_t)cstr_addr;
    if (strncmp(name, "Item_Cook_", 10) != 0) return 0;
    if (g_mode == 2) return 1;
    if (strcmp(name, "Item_Cook_A_01") == 0) return 1;
    for (int i = 0; i < g_extra_count; i++) {
        if (strcmp(name, g_extra_names[i]) == 0) return 1;
    }
    if (dish_has_mod_model(name)) return 1;
    return 0;
}

void rt_dish_record_grab(uint64_t item_ptr, uint32_t value) {
    if (!item_ptr) return;
    DishSnapshot snap;
    const DishSnapshot *cached = pouch_cache_find(item_ptr);
    if (cached && value == 0) {
        snap = *cached;
    } else {
        snapshot_read_from_pouch_item(&snap, item_ptr, value);
    }
    record_grab_snapshot(&snap, "record_grab");
}

void rt_dish_restore_ungrab(uint64_t grabbed_arr) {
    if (!grabbed_arr || !dish_ptr_ok(grabbed_arr, 5 * 0x10)) return;
    for (int i = 0; i < 5; i++) {
        uint64_t item = LD64(grabbed_arr + (uint64_t)i * 0x10ull);
        if (!item || !dish_ptr_ok(item, 0xa8)) continue;
        if (LD32(item + 0x18ull) != 8u) continue;

        const DishSnapshot *src = NULL;
        int grab_idx = -1;
        for (int k = 0; k < MAX_GRAB_SLOTS; k++) {
            if (g_grabs[k].used && g_grabs[k].item_ptr == item) {
                src = &g_grabs[k];
                grab_idx = k;
                break;
            }
        }
        DishSnapshot fallback;
        if (!src) {
            src = pouch_cache_find(item);
        }
        if (!src) {
            snapshot_read_from_pouch_item(&fallback, item, LD32(item + 0x80ull));
            if (fallback.saved_value > 0 || fallback.health_recover > 0) src = &fallback;
        }
        if (src) {
            union { uint32_t u; float f; } ex = { .u = src->effect_x_bits }, ey = { .u = src->effect_y_bits };
            LOG("[dish_hold] restore_ungrab %s ptr=%#llx val=%u hp=%d dur=%d price=%d eff=(%.1f,%.1f)\n",
                src->name, (unsigned long long)item, src->saved_value, src->health_recover,
                src->effect_duration, src->sell_price, ex.f, ey.f);
            snapshot_apply_to_pouch_item(item, src);
            if (grab_idx >= 0) g_grabs[grab_idx].used = 0;
            // Remove matching entry from g_world_dishes (it returned via ungrab, not itemGet).
            for (int w = 0; w < MAX_WORLD_DISHES; w++) {
                if (g_world_dishes[w].used && g_world_dishes[w].item_ptr == item) {
                    memmove(&g_world_dishes[w], &g_world_dishes[w + 1],
                            sizeof(DishSnapshot) * (MAX_WORLD_DISHES - 1 - w));
                    g_world_dishes[MAX_WORLD_DISHES - 1].used = 0;
                    break;
                }
            }
        } else {
            uint64_t np = LD64(item + 0x30ull);
            const char *nm = dish_ptr_ok(np, 1) ? (const char *)(uintptr_t)np : "?";
            LOG("[dish_hold] restore_ungrab %s ptr=%#llx: NO snapshot found (val=%u hp=%d dur=%d)\n",
                nm, (unsigned long long)item, LD32(item + 0x20ull),
                (int32_t)LD32(item + 0x80ull), (int32_t)LD32(item + 0x84ull));
        }
    }
}

static uint64_t get_pmdm(void) {
    if (!g_pmdm_ptr_addr) return 0;
    uint64_t pmdm = *(volatile uint64_t *)(uintptr_t)g_pmdm_ptr_addr;
    return dish_ptr_ok(pmdm, 0x44500) ? pmdm : 0;
}

static int collect_food_ptrs(uint64_t pmdm, const char *actor, uint64_t *out, int max_out) {
    if (!pmdm || !actor || !*actor) return 0;
    uint64_t list_end = pmdm + 0x68ull;
    int32_t  off      = (int32_t)LD32(pmdm + 0x7cull);
    uint64_t node     = LD64(pmdm + 0x70ull);
    int n = 0, guard = 0;
    while (node && node != list_end && guard++ < 420) {
        if (!dish_ptr_ok(node, 16)) break;
        uint64_t item = node - (uint64_t)(int64_t)off;
        uint64_t next = LD64(node + 8ull);
        if (dish_ptr_ok(item, 0xa8) && LD32(item + 0x18ull) == 8u) {
            uint64_t np = LD64(item + 0x30ull);
            if (dish_ptr_ok(np, 1) && strcmp((const char *)(uintptr_t)np, actor) == 0) {
                if (n < max_out) out[n++] = item;
            }
        }
        node = next;
    }
    return n;
}

static bool dish_item_is_blank(uint64_t it) {
    int32_t hp = (int32_t)LD32(it + 0x80ull);
    int32_t dur = (int32_t)LD32(it + 0x84ull);
    int32_t price = (int32_t)LD32(it + 0x88ull);
    uint32_t eff_x = LD32(it + 0x8cull);
    uint32_t eff_y = LD32(it + 0x90ull);
    if (dur != 0 || price != 0) return false;
    if (hp != 0 && hp != 4) return false;
    if (eff_x != 0xbf800000u && !(eff_x == 0u && eff_y == 0u)) return false;
    uint32_t ic = LD32(it + 0x98ull);
    uint64_t ia = LD64(it + 0xa0ull);
    if (ic == 5 && dish_ptr_ok(ia, 8)) {
        uint64_t ss0 = LD64(ia);
        if (dish_ptr_ok(ss0, 16)) {
            uint64_t sp0 = LD64(ss0 + 8ull);
            if (dish_ptr_ok(sp0, 1) && *(const char *)(uintptr_t)sp0 != '\0') return false;
        }
    }
    return true;
}

static bool is_preexisting_blank(uint64_t ptr) {
    for (int i = 0; i < g_preexisting_blank_count; i++) {
        if (g_preexisting_blanks[i] == ptr) return true;
    }
    return false;
}

static void add_preexisting_blank(uint64_t ptr) {
    if (is_preexisting_blank(ptr)) return;
    if (g_preexisting_blank_count < MAX_EXIST_PTRS) {
        g_preexisting_blanks[g_preexisting_blank_count++] = ptr;
    }
}

static bool ptr_is_in_grabbed(uint64_t pmdm, uint64_t item) {
    uint64_t grabbed_arr = pmdm + 0x444a0ull;
    if (!dish_ptr_ok(grabbed_arr, 5 * 0x10)) return false;
    for (int i = 0; i < 5; i++) {
        if (LD64(grabbed_arr + (uint64_t)i * 0x10ull) == item) return true;
    }
    return false;
}

static bool has_pending_for(const char *actor) {
    for (int i = 0; i < MAX_PENDING_REST; i++) {
        if (g_pending[i].used && strcmp(g_pending[i].snap.name, actor) == 0) return true;
    }
    return false;
}

// Scan PauseMenuDataMgr::mItemLists and mGrabbedItems[0..4] (at pmdm + 0x444a0) every frame:
//  1) Cache every active in-inventory Food PouchItem's full stats BEFORE any grab can zero them
//     (including 0-heart elixirs/buff dishes).
//  2) Detect any Food item placed into mGrabbedItems (e.g. by f_7000d9784c / f_7000d97a78)
//     and immediately record its full pre-grab snapshot into g_grabs[] & g_world_dishes[].
//  3) Belt-and-suspenders: if a grabbed dish returns to inventory without passing through
//     rt_dish_restore_ungrab or rt_dish_on_item_get (e.g. another itemGet overload), detect
//     the newly-appeared blank CookData entry (or zeroed mValue) and restore it immediately.
static void scan_pouch_and_grabs(uint64_t pmdm) {
    uint64_t list_end = pmdm + 0x68ull;
    int32_t  off      = (int32_t)LD32(pmdm + 0x7cull);
    uint64_t node     = LD64(pmdm + 0x70ull);
    int guard = 0;
    while (node && node != list_end && guard++ < 420) {
        if (!dish_ptr_ok(node, 16)) break;
        uint64_t item = node - (uint64_t)(int64_t)off;
        uint64_t next = LD64(node + 8ull);
        if (dish_ptr_ok(item, 0xa8) && LD32(item + 0x18ull) == 8u) {
            uint32_t val    = LD32(item + 0x20ull);
            uint8_t  in_inv = LD8(item + 0x25ull); // +0x25 is mInInventory (+0x24 is mEquipped!)
            int32_t  hp     = (int32_t)LD32(item + 0x80ull);
            int32_t  dur    = (int32_t)LD32(item + 0x84ull);
            int32_t  price  = (int32_t)LD32(item + 0x88ull);
            uint32_t eff_x  = LD32(item + 0x8cull);
            uint64_t np     = LD64(item + 0x30ull);
            if (in_inv && dish_ptr_ok(np, 10) &&
                strncmp((const char *)(uintptr_t)np, "Item_Cook_", 10) == 0) {
                const char *actor = (const char *)(uintptr_t)np;
                bool has_stats = (val > 0 || hp > 0 || dur > 0 || price > 0 ||
                                  (eff_x != 0xbf800000u && eff_x != 0u));
                if (has_stats && !dish_item_is_blank(item) && !ptr_is_in_grabbed(pmdm, item)) {
                    DishSnapshot s;
                    snapshot_read_from_pouch_item(&s, item, val);
                    s.from_cache = 1;
                    pouch_cache_put(&s);
                } else if (!ptr_is_in_grabbed(pmdm, item) && dish_item_is_blank(item) && !has_pending_for(actor)) {
                    // Check if we have a saved world snapshot for this dish actor.
                    int wmatch = -1;
                    for (int w = 0; w < MAX_WORLD_DISHES; w++) {
                        if (g_world_dishes[w].used && strcmp(g_world_dishes[w].name, actor) == 0) {
                            wmatch = w;
                            break;
                        }
                    }
                    if (wmatch >= 0 && !is_preexisting_blank(item)) {
                        DishSnapshot snap = g_world_dishes[wmatch];
                        memmove(&g_world_dishes[wmatch], &g_world_dishes[wmatch + 1],
                                sizeof(DishSnapshot) * (MAX_WORLD_DISHES - 1 - wmatch));
                        g_world_dishes[MAX_WORLD_DISHES - 1].used = 0;
                        for (int k = 0; k < MAX_GRAB_SLOTS; k++) {
                            if (g_grabs[k].used && g_grabs[k].item_ptr == snap.item_ptr) g_grabs[k].used = 0;
                        }
                        snapshot_apply_to_pouch_item(item, &snap);
                        DishSnapshot refreshed = snap;
                        refreshed.item_ptr = item;
                        pouch_cache_put(&refreshed);
                        union { uint32_t u; float f; } ex = { .u = snap.effect_x_bits }, ey = { .u = snap.effect_y_bits };
                        LOG("[dish_hold] auto_restore_blank %s ptr=%#llx val=%u hp=%d dur=%d price=%d eff=(%.1f,%.1f)\n",
                            snap.name, (unsigned long long)item, snap.saved_value, snap.health_recover,
                            snap.effect_duration, snap.sell_price, ex.f, ey.f);
                    } else if (wmatch < 0) {
                        add_preexisting_blank(item);
                    }
                }
            }
        }
        node = next;
    }

    uint64_t grabbed_arr = pmdm + 0x444a0ull;
    if (!dish_ptr_ok(grabbed_arr, 5 * 0x10)) return;
    for (int i = 0; i < 5; i++) {
        uint64_t item = LD64(grabbed_arr + (uint64_t)i * 0x10ull);
        if (!item || !dish_ptr_ok(item, 0xa8)) continue;
        if (LD32(item + 0x18ull) != 8u) continue;
        // Notify Polycule House 3D-dish show-and-tell detector whenever Linkle holds a cooked dish!
        uint64_t held_name_ptr = LD64(item + 0x30ull);
        if (dish_ptr_ok(held_name_ptr, 12)) {
            poly_romance_on_held_dish((const char *)(uintptr_t)held_name_ptr);
        }
        bool already = false;
        for (int k = 0; k < MAX_GRAB_SLOTS; k++) {
            if (g_grabs[k].used && g_grabs[k].item_ptr == item) { already = true; break; }
        }
        if (already) continue;

        DishSnapshot snap;
        const DishSnapshot *cached = pouch_cache_find(item);
        if (cached) {
            snap = *cached;
        } else {
            snapshot_read_from_pouch_item(&snap, item, LD32(item + 0x20ull));
        }
        if (snap.name[0] && strncmp(snap.name, "Item_Cook_", 10) == 0) {
            record_grab_snapshot(&snap, "scan_grab");
        }
    }
}

uint32_t rt_dish_on_item_get(const char *actor, uint32_t value) {
    if (!actor || strncmp(actor, "Item_Cook_", 10) != 0) return value;

    // Make sure we didn't miss a grab that happened since the last tick.
    uint64_t pmdm = get_pmdm();
    if (pmdm) scan_pouch_and_grabs(pmdm);

    // Pop oldest matching DishSnapshot from g_world_dishes (FIFO).
    int match = -1;
    for (int i = 0; i < MAX_WORLD_DISHES; i++) {
        if (g_world_dishes[i].used && strcmp(g_world_dishes[i].name, actor) == 0) {
            match = i;
            break;
        }
    }
    if (match < 0) {
        LOG("[dish_hold] itemGet %s val=%u (no saved world snapshot)\n", actor, value);
        return value;
    }

    DishSnapshot snap = g_world_dishes[match];
    memmove(&g_world_dishes[match], &g_world_dishes[match + 1],
            sizeof(DishSnapshot) * (MAX_WORLD_DISHES - 1 - match));
    g_world_dishes[MAX_WORLD_DISHES - 1].used = 0;

    // Clear any leftover g_grabs slot for the same original item_ptr.
    for (int k = 0; k < MAX_GRAB_SLOTS; k++) {
        if (g_grabs[k].used && g_grabs[k].item_ptr == snap.item_ptr) {
            g_grabs[k].used = 0;
        }
    }

    // Queue pending CookData restoration for the newly created PouchItem.
    int pslot = -1;
    for (int i = 0; i < MAX_PENDING_REST; i++) {
        if (!g_pending[i].used) { pslot = i; break; }
    }
    if (pslot >= 0) {
        PendingRestore *pr = &g_pending[pslot];
        memset(pr, 0, sizeof *pr);
        pr->snap = snap;
        pr->existing_count = collect_food_ptrs(pmdm, actor, pr->existing, MAX_EXIST_PTRS);
        pr->ttl_frames = 30;
        pr->used = 1;
    }

    uint32_t ret_val = snap.saved_value > 0 ? snap.saved_value : value;
    LOG("[dish_hold] itemGet %s: overriding val %u -> %u, queued full CookData restore\n",
        actor, value, ret_val);
    return ret_val;
}

void rt_dish_tick(void) {
    uint64_t pmdm = get_pmdm();
    if (!pmdm) return;

    // 1. Always keep Food cache & grabbed-dish detector up to date!
    scan_pouch_and_grabs(pmdm);

    // 2. Apply any pending CookData restores for freshly itemGet'd dishes.
    for (int i = 0; i < MAX_PENDING_REST; i++) {
        PendingRestore *pr = &g_pending[i];
        if (!pr->used) continue;

        uint64_t cur[MAX_EXIST_PTRS];
        int cur_n = collect_food_ptrs(pmdm, pr->snap.name, cur, MAX_EXIST_PTRS);

        // Find the newly added PouchItem* not in pr->existing[].
        uint64_t target = 0;
        for (int c = 0; c < cur_n; c++) {
            bool existed = false;
            for (int e = 0; e < pr->existing_count; e++) {
                if (cur[c] == pr->existing[e]) { existed = true; break; }
            }
            if (!existed) { target = cur[c]; break; }
        }
        // Fallback: if PauseMenuDataMgr reused the exact same PouchItem* slot, match a blank CookData entry.
        if (!target) {
            for (int c = 0; c < cur_n; c++) {
                uint64_t it = cur[c];
                int32_t hp = (int32_t)LD32(it + 0x80ull);
                int32_t dur = (int32_t)LD32(it + 0x84ull);
                int32_t price = (int32_t)LD32(it + 0x88ull);
                if (dur == 0 && price == 0 && (hp == 0 || hp == 4)) {
                    uint32_t ic = LD32(it + 0x98ull);
                    uint64_t ia = LD64(it + 0xa0ull);
                    bool empty_ing = true;
                    if (ic == 5 && dish_ptr_ok(ia, 8)) {
                        uint64_t ss0 = LD64(ia);
                        if (dish_ptr_ok(ss0, 16)) {
                            uint64_t sp0 = LD64(ss0 + 8ull);
                            if (dish_ptr_ok(sp0, 1) && *(const char *)(uintptr_t)sp0 != '\0') empty_ing = false;
                        }
                    }
                    if (empty_ing) { target = it; break; }
                }
            }
        }

        if (target) {
            snapshot_apply_to_pouch_item(target, &pr->snap);
            DishSnapshot refreshed = pr->snap;
            refreshed.item_ptr = target;
            pouch_cache_put(&refreshed);

            union { uint32_t u; float f; } ex = { .u = pr->snap.effect_x_bits }, ey = { .u = pr->snap.effect_y_bits };
            LOG("[dish_hold] restored itemGet %s ptr=%#llx val=%u hp=%d dur=%d price=%d eff=(%.1f,%.1f)\n",
                pr->snap.name, (unsigned long long)target, pr->snap.saved_value, pr->snap.health_recover,
                pr->snap.effect_duration, pr->snap.sell_price, ex.f, ey.f);
            pr->used = 0;
        } else if (--pr->ttl_frames <= 0) {
            LOG("[dish_hold] pending restore expired for %s\n", pr->snap.name);
            pr->used = 0;
        }
    }
}
