# Cherry Games — Breath of the Wild Mod Collection

Original Switch / SWMM+ mods, Blender 3D dish assets, Switch ports, and custom **Savage Wind Recomp** (`SavageWindRecomp`) C runtime extensions built for *The Legend of Zelda: Breath of the Wild* (Switch v1.9.0) on Steam Deck & PC.

> **Legal Note:** This repository contains **zero Nintendo / BotW RomFS game files**. Every mod builder reads from your own legal Switch v1.9.0 RomFS/DLC dump and outputs a clean Switch Atmosphere / SWMM+ `.zip` ready to merge alongside Second Wind, Linkle 3.0.1, and Linkle Dialogue Fix EN.

---

## Mods & Ports Included

### 1. Polycule House Romance Expansion (`mods/polycule-house/`)
A full wholesome sapphic romance expansion starring **Linkle**, **Purah**, and **15 romanceable adult women across Hyrule** who can all move into Linkle's House in Hateno Village simultaneously:
- **Purah (124-Year-Old Species Dating Coach)** at Hateno Ancient Tech Lab gives species-tailored advice for Gerudo, Sheikah, Hylian, Zora, and Rito partners without affecting vanilla rune upgrades or quests.
- **4-Stage Quest per Partner:**
  1. **Charismatic 3-step dating dialogue tree** at her original location (non-invasive hook—vanilla shops and quests stay 100% intact).
  2. **Romantic date** at a hard-to-reach scenic spot across Hyrule (Lover's Pond, Satori Cherry Blossom Tree, Rist Peninsula Spiral Tip, Skull Lake Pillar, Spectacle Rock, Tenoko Island, Riola Spring, Dueling Peaks North Summit, Sturnida Secret Hot Spring, Washa's Bluff, Gerudo Great Skeleton Oasis, Hylia Island, Lulu Lake, Cuho Mountain Summit, and the Flight Range Overlook).
  3. **3D Dish Show-and-Tell** — cook her signature dish and hold it out in Linkle's arms using our 3D Dish mod; `runtime/poly_romance.c` detects the held 3D dish live and unlocks her reaction.
  4. **Gemstone Confession + Move-In** — gift her signature gemstone (with Opal fallback for Second Wind Emeralds) to invite her home to Hateno Village.
- **Bonus Rito Comedy Quest — Amali + Kass Walk-In & Divorce:** Date **Amali** on the Flight Range Overlook and gift her a Diamond to trigger **Kass** walking in with his accordion, catching you both mid-date, and amicably divorcing her in dramatic verse so she moves straight into your polycule!
- **45 persistent GameData bool flags** (`Poly_<Key>_Date`, `Poly_<Key>_DishShown`, `Poly_<Key>_Home`) and **15 non-overlapping resident spots** around the indoor dining table and outdoor banquet table.

### 2. 3D Cooked Dishes (`mods/dish-3d/`)
- **133+ original procedural 3D dish models & painted PBR textures** (`mods/dish-3d/assets/`: `.obj`, `_Alb.png`, `_Nrm.png`, `_Spm.png`, and previews) generated in Blender, covering vanilla BotW recipes AND Second Wind custom dishes.
- Switch BFRES + `.sbactorpack` mod packager (`build_dish_bfres.py`, `build_dish_mod.py`).
- Paired with **`runtime/dish_hold.c`** in SavageWindRecomp so cooked dishes can be **Held** in Linkle's arms, placed on tables, and picked back up with **100% preserved hearts, extra hearts/stamina, buff effects, durations, sell prices, and recipe ingredients**.

### 3. Link's House Enlarged Dining & Outdoor Banquet Tables (`mods/link-house-tables/`)
- Clears clutter from Link's House living room (`TwnObj_Village_Hateno_A-35.sbfres`) while keeping the rug intact.
- Adds **`TwnObj_LinkHouseTable_In`** (enlarged 4.53 m × 2.43 m × 0.98 m indoor dining table with exact Havok `Wood` box collider, height-tuned for placing 3D dishes).
- Adds **`TwnObj_LinkHouseTable_Out`** (massive 10.46 m × 3.81 m outdoor front-lawn banquet table for hosting the whole polycule!).

### 4. Linkle High-Res Title Screen Switch Port (`mods/linkle-title-screen/`)
- High-resolution cleaned Linkle title/splash art (`mods/linkle-title-screen/cleaned/`) and Switch BNTX/SARC mod builder (`build_title_mod.py`).

### 5. Shrine of Transition (`mods/shrine-of-transition/`)
- Clean standalone Switch/SWMM+ builder (`build_shrine_of_transition_mod.py`) renaming **Shrine of Resurrection** -> **Shrine of Transition** across all English MSBT files.

---

## SavageWindRecomp Custom Runtime Extensions (`savagewind-runtime/`)

Applies cleanly on top of upstream `SavageWindRecomp` commit `8b473e8` (see `savagewind-runtime/BASE_COMMIT.txt` and `savagewind-cherry-games.patch`):

- **`runtime/dish_hold.c` / `dish_hold.h`** — Enables holding cooked `Item_Cook_*` 3D dishes via PauseMenu Hold & CarryBox, with continuous pouch caching and full `CookData` restoration across Hold, Put Away, Drop, and Pick Up.
- **`runtime/poly_romance.c` / `poly_romance.h`** — Live 3D-dish proximity detector for all 15 Polycule House romantic date spots.
- **`runtime/shrine_skip.c` / `shrine_skip.h`** — Detects when a shrine is beaten via windbomb/glitch without triggering the puzzle-solved chime and swaps the monk's dialogue for a rotating pool of snarky speedrunner roasts.
- **`runtime/services/test_warp.c` (patched)** — Adds version-independent `game_data_get_bool()` / `game_data_set_bool()` helpers updating both `pending` proxy and `current` primary `FlagBool` buffers in `GameDataMgr`.
- **`runtime/food_limit.c`** — Expanded food pouch save-array support.
- **Classic Havok Bomb Physics at 60 FPS** (`runtime/hle/framepace.c` & `tools/patches.py`) — Preserves reliable classic square-into-circle windbomb timing at 60 FPS.

---

## Building & Installing

### Prerequisites
- Python 3.11+ with `oead`, `evfl`, `numpy`, and `pillow`
- Your own legal Switch v1.9.0 BotW RomFS + DLC (`aoc/0010`) dump
- **SWMM+** (`swmm`) for merging Switch mods cleanly alongside Second Wind & Linkle

### Quick Start
1. Point each mod builder's `VAN_ROMFS` / `VAN_AOC1` (or `BOTW_ROMFS`) path to your extracted Switch dump.
2. Run the desired builder(s), e.g.:
   ```bash
   python mods/polycule-house/build_polycule_mod.py
   python mods/link-house-tables/build_house_tables_mod.py
   python mods/shrine-of-transition/build_shrine_of_transition_mod.py
   ```
3. Install the generated `.zip` with SWMM+ and run a full remerge so `Linkle Dialogue Fix EN` stays intact:
   ```bash
   swmm -D install Polycule_House_Switch.zip
   swmm -D remerge
   ```
4. For the native runtime hooks (3D dish hold/stats, Polycule 3D dish detection, Shrine skip roasts, classic bombs at 60 FPS):
   ```bash
   cd /path/to/SavageWindRecomp
   git apply /path/to/cherry-games-botw-mod-collection/savagewind-runtime/savagewind-cherry-games.patch
   cp /path/to/cherry-games-botw-mod-collection/savagewind-runtime/new-files/runtime/* runtime/
   ```
5. Use `scripts/build_linux_deck.sh` and `scripts/sync_overlay_to_deck.sh` to cross-build in WSL2 and deploy to a Steam Deck.

---

## License
MIT License — see [LICENSE](LICENSE).

## Twilight Princess / Dusklight

**Steam Deck graphics preview · Dusklight v2.0.3 · Vulkan**

The first area under review is Kakariko Village (`F_SP109`). The custom Aurora renderer reads packed material maps for relief and highlights. Village terrain uses a separate set of 15 texture replacements, so edits to the road and rock stay local to this stage. The preview keeps the original water for Deck performance.

- **Terrain** — Check the dirt road for repeated patterns and the base of the orange cliff for vertical smearing. The experimental cliff shader projects rock detail from the mesh position to avoid stretched UVs.
- **Lighting** — Check contact shadows at the feet while walking and jumping. A lightweight skin shader adds warm edge lighting on selected character materials.
- **Validation** — Stage warps run in a separate test profile. Close-up cliff alignment, character coverage and frame pacing still need gameplay checks.

This is a development preview. No game data, texture packs, saves or installable build are included here.
