#pragma once

// Polycule House Romance Expansion — Native 3D-Dish Show-and-Tell Detector
// Called from dish_hold.c whenever Linkle holds out a cooked 3D dish near a
// romantic date spot; sets Poly_<Key>_DishShown = true in GameDataMgr!
void poly_romance_on_held_dish(const char *dish_actor);
