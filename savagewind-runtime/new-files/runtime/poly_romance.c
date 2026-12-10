// Polycule House Romance Expansion — Native 3D-Dish Show-and-Tell Detector
// Detects when Linkle holds out (in her arms, via 3D Dish Hold) a partner's
// signature cooked dish within 20m of their romantic date spot, and sets
// Poly_<Key>_DishShown = true in both GameDataMgr buffers so her date
// immediately swoons over the 3D dish when talked to!
#include "poly_romance.h"
#include "game_sites.h"
#include "kernel.h"
#include "platform.h"
#include "rt.h"
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

extern bool game_data_get_bool(uint32_t hash, bool *out_val);
extern bool game_data_set_bool(uint32_t hash, bool val);

typedef struct {
    const char *key;
    const char *dish_actor;
    float       x, y, z;
    const char *flag_date;
    const char *flag_dish;
    const char *flag_home;
    uint32_t    h_date;
    uint32_t    h_dish;
    uint32_t    h_home;
} PolyDateSpot;

static PolyDateSpot g_spots[] = {
    {"Kyra",    "Item_Cook_F_04",  2580.61f, 290.86f,  3513.51f, "Poly_Kyra_Date",    "Poly_Kyra_DishShown",    "Poly_Kyra_Home",    0, 0, 0},
    {"Karsh",   "Item_Cook_D_07",  4538.00f, 106.60f, -2146.00f, "Poly_Karsh_Date",   "Poly_Karsh_DishShown",   "Poly_Karsh_Home",   0, 0, 0},
    {"Laroba",  "Item_Cook_I_17",  3326.00f, 298.70f, -3424.00f, "Poly_Laroba_Date",  "Poly_Laroba_DishShown",  "Poly_Laroba_Home",  0, 0, 0},
    {"Calisa",  "Item_Cook_I_09", -2222.88f, 369.73f,  2537.41f, "Poly_Calisa_Date",  "Poly_Calisa_DishShown",  "Poly_Calisa_Home",  0, 0, 0},
    {"Lonni",   "Item_Cook_I_11",  4012.00f, 107.20f,  2984.04f, "Poly_Lonni_Date",   "Poly_Lonni_DishShown",   "Poly_Lonni_Home",   0, 0, 0},
    {"Letty",   "Item_Cook_I_13",  1819.87f, 346.71f,  2869.65f, "Poly_Letty_Date",   "Poly_Letty_DishShown",   "Poly_Letty_Home",   0, 0, 0},
    {"Paya",    "Item_Cook_I_05", -2296.00f, 455.20f,   345.00f, "Poly_Paya_Date",    "Poly_Paya_DishShown",    "Poly_Paya_Home",    0, 0, 0},
    {"Lasli",   "Item_Cook_I_06",  1258.00f, 443.40f,  1854.00f, "Poly_Lasli_Date",   "Poly_Lasli_DishShown",   "Poly_Lasli_Home",   0, 0, 0},
    {"Ramella", "Item_Cook_I_14", -4076.00f, 132.60f, -2764.00f, "Poly_Ramella_Date", "Poly_Ramella_DishShown", "Poly_Ramella_Home", 0, 0, 0},
    {"Aliza",   "Item_Cook_I_02", -2706.00f, 321.40f,   127.00f, "Poly_Aliza_Date",   "Poly_Aliza_DishShown",   "Poly_Aliza_Home",   0, 0, 0},
    {"Pasha",   "Item_Cook_N_02", -4846.00f, 123.80f,  3785.00f, "Poly_Pasha_Date",   "Poly_Pasha_DishShown",   "Poly_Pasha_Home",   0, 0, 0},
    {"Deltan",  "Item_Cook_I_01",  -324.00f,  67.10f,  2604.00f, "Poly_Deltan_Date",  "Poly_Deltan_DishShown",  "Poly_Deltan_Home",  0, 0, 0},
    {"Dunma",   "Item_Cook_F_02",  3716.00f, 462.40f,  -561.00f, "Poly_Dunma_Date",   "Poly_Dunma_DishShown",   "Poly_Dunma_Home",   0, 0, 0},
    {"Bedoli",  "Item_Cook_I_08", -3821.00f, 339.20f, -1271.00f, "Poly_Bedoli_Date",  "Poly_Bedoli_DishShown",  "Poly_Bedoli_Home",  0, 0, 0},
    {"Amali",   "Item_Cook_H_03", -3796.00f, 267.45f, -2314.00f, "Poly_Amali_Date",   "Poly_Amali_DishShown",   "Poly_Amali_Home",   0, 0, 0},
};

static bool g_hashes_init = false;
static uint64_t g_last_check_ns = 0;

static uint32_t poly_crc32(const char *s) {
    uint32_t c = 0xffffffffu;
    for (; *s; s++) {
        c ^= (uint8_t)*s;
        for (int k = 0; k < 8; k++) c = (c & 1u) ? ((c >> 1) ^ 0xedb88320u) : (c >> 1);
    }
    return ~c;
}

static void init_hashes(void) {
    if (g_hashes_init) return;
    size_t n = sizeof(g_spots) / sizeof(g_spots[0]);
    for (size_t i = 0; i < n; i++) {
        g_spots[i].h_date = poly_crc32(g_spots[i].flag_date);
        g_spots[i].h_dish = poly_crc32(g_spots[i].flag_dish);
        g_spots[i].h_home = poly_crc32(g_spots[i].flag_home);
    }
    g_hashes_init = true;
}

static bool read_player_pos(float out[3]) {
    if (!g_site.player_info) return false;
    uint64_t pinfo = *(volatile uint64_t *)(uintptr_t)g_site.player_info;
    uint64_t top = HEAP_BASE + kernel_heap_size();
    bool ok = (pinfo >= HEAP_BASE && pinfo + 0x94 <= top) || (pinfo >= GUEST_LO && pinfo + 0x94 <= GUEST_HI);
    if (!ok) return false;
    const volatile float *p = (const volatile float *)(uintptr_t)(pinfo + 0x88);
    out[0] = p[0];
    out[1] = p[1];
    out[2] = p[2];
    return isfinite(out[0]) && isfinite(out[1]) && isfinite(out[2]);
}

void poly_romance_on_held_dish(const char *dish_actor) {
    if (!dish_actor || strncmp(dish_actor, "Item_Cook_", 10) != 0) return;
    init_hashes();

    // Quick match against the 15 signature dishes first (cheap strcmp, zero heap reads if not a date dish!)
    size_t n = sizeof(g_spots) / sizeof(g_spots[0]);
    int match_idx = -1;
    for (size_t i = 0; i < n; i++) {
        if (strcmp(g_spots[i].dish_actor, dish_actor) == 0) {
            match_idx = (int)i;
            break;
        }
    }
    if (match_idx < 0) return;

    float pos[3];
    if (!read_player_pos(pos)) return;

    PolyDateSpot *sp = &g_spots[match_idx];
    float dx = pos[0] - sp->x;
    float dy = pos[1] - sp->y;
    float dz = pos[2] - sp->z;
    if (dx * dx + dz * dz > 22.0f * 22.0f || fabsf(dy) > 15.0f) return;

    // Throttle GameDataMgr flag checks to at most 4x/sec while standing near date spot holding dish
    uint64_t now = plat_now_ns();
    if (g_last_check_ns && now - g_last_check_ns < 250000000ull) return;
    g_last_check_ns = now;

    bool is_date = false, is_home = false, is_shown = false;
    if (!game_data_get_bool(sp->h_date, &is_date) || !is_date) return;
    if (game_data_get_bool(sp->h_home, &is_home) && is_home) return;
    if (game_data_get_bool(sp->h_dish, &is_shown) && is_shown) return;

    if (game_data_set_bool(sp->h_dish, true)) {
        LOG("[poly_romance] 3D dish shown! partner=%s dish=%s at (%.1f, %.1f, %.1f) -> %s = true\n",
            sp->key, sp->dish_actor, pos[0], pos[1], pos[2], sp->flag_dish);
    }
}
