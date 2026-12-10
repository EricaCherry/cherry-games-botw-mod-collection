// Alternative shrine priest (monk) dialogue when the player windbombs or skips the puzzle
// without triggering the classic Zelda puzzle-solved chime (Demo024_* / Demo026_0).
#pragma once

#ifdef __cplusplus
extern "C" {
#endif

// Called once per game frame from rt_vfr_update() (runtime/hle/framepace.c).
void shrine_skip_tick(void);

// Called from rt_pause_msg() (runtime/ui/game_options.mm) on every MSBT label lookup.
// Returns an alternate UTF-8 dialogue string when Demo033_0 (or DLC Demo611_0) asks for
// the puzzle-shrine monk line after a windbomb/skip, or NULL to keep vanilla dialogue.
const char *shrine_skip_text(const char *label);

#ifdef __cplusplus
}
#endif
