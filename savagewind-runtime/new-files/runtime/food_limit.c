// Food Limit+ native port (expanded from Wii U Cemu patch_FoodLimitPlus.asm):
// Raises PauseMenuDataMgr's cooked meal limit from 60 (3 pages) up to 160 (8 pages) and
// expands SaveMgr's buffer & RetryBuffer from 1 MiB (0x100000) to 1.5 MiB (0x180000) so
// expanded food save-data arrays (paired with Food_Limit+_(GameData)) save cleanly.
// Override at runtime via SAVAGEWIND_FOOD_LIMIT (60..160; default 160).
#include <stdint.h>
#include <stdlib.h>

static uint32_t g_food_limit = 0;

uint32_t rt_food_limit(void) {
    uint32_t lim = g_food_limit;
    if (!lim) {
        lim = 160;
        const char *env = getenv("SAVAGEWIND_FOOD_LIMIT");
        if (env && *env) {
            long v = strtol(env, NULL, 10);
            if (v >= 60 && v <= 160) lim = (uint32_t)v;
        }
        g_food_limit = lim;
    }
    return lim;
}

uint32_t rt_food_save_buf_size(void) {
    return rt_food_limit() > 60 ? 0x180000u : 0x100000u;
}
