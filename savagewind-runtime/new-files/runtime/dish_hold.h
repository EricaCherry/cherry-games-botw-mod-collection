// Hold Cooked Dishes native hooks (runtime/dish_hold.c)
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// Called from rt_item_tick() to supply the PauseMenuDataMgr singleton address (`mgr`).
void rt_dish_set_pmdm_ptr(uint64_t pmdm_ptr_addr);

// Called at the entry of PauseMenuDataMgr::itemGet (from runtime/items.c rt_item_get_scale).
// Returns the saved quarter-hearts heal value if this Item_Cook_* came from a held/dropped dish,
// or `value` unchanged otherwise.
uint32_t rt_dish_on_item_get(const char *actor, uint32_t value);

// Called every frame from rt_vfr_update() and rt_item_tick() to restore full CookData
// (hearts, buff effect/level/duration, sell price, ingredients) on newly re-added Item_Cook_* PouchItems.
void rt_dish_tick(void);

#ifdef __cplusplus
}
#endif
