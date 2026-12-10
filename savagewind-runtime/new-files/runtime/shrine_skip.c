// Alternative shrine priest (monk) dialogue when the player windbombs or skips the puzzle
// without triggering the classic Zelda puzzle-solved chime (Demo024_0 / Demo024_1 / Demo024_2 / Demo026_0).
#include "shrine_skip.h"

#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "framepace.h"
#include "game_sites.h"
#include "hle.h"
#include "platform.h"
#include "rt.h"

// Rotating pool of shrine skip lines. Each entry is Page 1 (+ optional setup); "%s" is replaced
// with either "Spirit Orb" (standard puzzle shrines, Demo033_0:talk00) or "<Beast>'s Emblem"
// (DLC Champions' Ballad shrines, Demo611_0:Npc_DungeonPriest_*_talk000).
// Lines are wrapped around ~38-42 chars to fit BotW's dialogue box cleanly.
static const char *const k_skip_lines[] = {
    "A trans-girl speedrunning Zelda?\nHow original...\n\nIn the name of Goddess Hylia, I bestow\nupon you this %s.",
    "Fuck you, cheating piece of shit.\n\n...In the name of Goddess Hylia,\ntake your %s and get out.",
    "Nice hack, loser.\n\nIn the name of Goddess Hylia, I bestow\nupon you this %s.",
    "Miyamoto-san would be ashamed of how\nyou completed this shrine.\n\nIn the name of Goddess Hylia, I bestow\nupon you this %s.",
    "That wasn't how the developers intended\nfor you to beat this shrine.\n\nIn the name of Goddess Hylia, I bestow\nupon you this %s.",
    "I sat in this box for ten thousand years\nwaiting for a hero to solve my puzzle...\n\nAnd you just blew yourself over the wall.\nHere. Take your %s.",
    "That puzzle took three Sheikah architects\nand a century of sacred craftsmanship.\n\nYou skipped it with two blue rocks.\nTake your %s and leave.",
    "Wait... the puzzle chime didn't even play.\nDid you seriously just launch yourself\nstraight into the altar?\n\nWhatever. In the name of Goddess Hylia,\nhave a %s.",
    "Your complete disregard for the laws of\nphysics speaks to the... 'promise' of a\nhero, I guess.\n\nIn the name of Goddess Hylia, I bestow\nupon you this %s.",
    "Ten millennia of contemplation, and not\nonce did the Goddess foresee the hero\nragdolling in at Mach 3.\n\nPlease accept this %s before\nyou break anything else.",
    "I am not even going to ask how you got\nbehind this gate without opening it.\n\nIn the name of Goddess Hylia, I bestow\nupon you this %s.",
    "The ancient texts said the hero would\nshow wisdom and courage.\n\nThey said nothing about detonating\nexplosives against your own spine.\nHere is your %s.",
};

#define SKIP_POOL_COUNT ((int)(sizeof(k_skip_lines) / sizeof(k_skip_lines[0])))

static bool g_chime_heard;
static bool g_windbombed;
static bool g_was_loading;
static bool g_has_prev_pos;
static float g_prev_x, g_prev_z;
static uint64_t g_prev_ns;
static int g_fast_streak;

static bool g_in_priest_demo;
static int g_picked_idx = -1;
static int g_next_idx = -1;
static char g_last_ev[40];
static char g_formatted[512];

static void reset_visit(const char *reason) {
    if (g_chime_heard || g_windbombed) {
        LOG("[shrine-skip] reset (%s; prev chime=%d windbomb=%d)\n",
            reason, g_chime_heard ? 1 : 0, g_windbombed ? 1 : 0);
    }
    g_chime_heard = false;
    g_windbombed = false;
    g_has_prev_pos = false;
    g_fast_streak = 0;
}

RT_ON_RESET(shrine_skip_reset) {
    g_chime_heard = false;
    g_windbombed = false;
    g_was_loading = false;
    g_has_prev_pos = false;
    g_fast_streak = 0;
    g_in_priest_demo = false;
    g_picked_idx = -1;
    g_last_ev[0] = '\0';
}

static bool is_puzzle_chime_event(const char *ev) {
    return !strcmp(ev, "Demo024_0") || !strcmp(ev, "Demo024_1") ||
           !strcmp(ev, "Demo024_2") || !strcmp(ev, "Demo026_0");
}

static bool is_shrine_enter_event(const char *ev) {
    return !strcmp(ev, "Demo008_2") || !strcmp(ev, "Demo008_3");
}

static bool is_priest_demo_event(const char *ev) {
    return !strcmp(ev, "Demo033_0") || !strcmp(ev, "Demo611_0");
}

void shrine_skip_tick(void) {
    bool loading = framepace_loading_ui();
    if (g_was_loading && !loading) {
        reset_visit("load-complete");
    }
    g_was_loading = loading;

    const char *ev = framepace_event_name();
    if (ev && *ev) {
        if (strcmp(ev, g_last_ev) != 0) {
            snprintf(g_last_ev, sizeof g_last_ev, "%s", ev);
            if (is_shrine_enter_event(ev)) {
                reset_visit(ev);
            } else if (is_puzzle_chime_event(ev) && !g_chime_heard) {
                g_chime_heard = true;
                LOG("[shrine-skip] puzzle chime heard (%s)\n", ev);
            }
        }
        if (is_priest_demo_event(ev)) {
            g_in_priest_demo = true;
        }
        // Don't track player velocity during cutscenes/events (teleports/rail moves).
        g_has_prev_pos = false;
        g_fast_streak = 0;
        return;
    }

    if (g_last_ev[0]) g_last_ev[0] = '\0';
    if (g_in_priest_demo) {
        g_in_priest_demo = false;
        g_picked_idx = -1;
    }

    if (loading || framepace_paused()) {
        g_has_prev_pos = false;
        g_fast_streak = 0;
        return;
    }

    // Track sustained windbomb-like horizontal launch speed (> 26 m/s for >= 3 consecutive frames,
    // filtering out 1-frame void-respawn teleports > 5 m/frame or > 160 m/s).
    uint64_t pinfo = g_site.player_info ? *(uint64_t *)(uintptr_t)g_site.player_info : 0;
    if (!pinfo) {
        g_has_prev_pos = false;
        g_fast_streak = 0;
        return;
    }
    float x = *(float *)(uintptr_t)(pinfo + 0x88);
    float z = *(float *)(uintptr_t)(pinfo + 0x90);
    uint64_t now = plat_now_ns();
    if (g_has_prev_pos && now > g_prev_ns) {
        double dt = (now - g_prev_ns) / 1e9;
        if (dt >= 0.004 && dt <= 0.1) {
            float dx = x - g_prev_x;
            float dz = z - g_prev_z;
            float dist = sqrtf(dx * dx + dz * dz);
            float hspeed = (float)(dist / dt);
            if (dist <= 5.0f && hspeed >= 26.0f && hspeed <= 160.0f) {
                g_fast_streak++;
                if (g_fast_streak >= 3 && !g_windbombed) {
                    g_windbombed = true;
                    LOG("[shrine-skip] windbomb speed detected (%.1f m/s)\n", hspeed);
                }
            } else {
                g_fast_streak = 0;
            }
        } else {
            g_fast_streak = 0;
        }
    }
    g_prev_x = x;
    g_prev_z = z;
    g_prev_ns = now;
    g_has_prev_pos = true;
}

const char *shrine_skip_text(const char *label) {
    if (!label) return NULL;
    const char *ev = framepace_event_name();
    if (!ev || !*ev) return NULL;

    const char *reward = NULL;
    if (!strcmp(ev, "Demo033_0") && !strcmp(label, "talk00")) {
        reward = "Spirit Orb";
    } else if (!strcmp(ev, "Demo611_0")) {
        if (!strcmp(label, "Npc_DungeonPriest_Zo_talk000")) reward = "Ruta's Emblem";
        else if (!strcmp(label, "Npc_DungeonPriest_Ri_talk000")) reward = "Medoh's Emblem";
        else if (!strcmp(label, "Npc_DungeonPriest_Go_talk000")) reward = "Rudania's Emblem";
        else if (!strcmp(label, "Npc_DungeonPriest_Ge_talk000")) reward = "Naboris's Emblem";
    }
    if (!reward) return NULL;

    bool skipped = g_windbombed || !g_chime_heard;
    if (!skipped) {
        LOG("[shrine-skip] legit clear (%s:%s, chime=%d windbomb=%d)\n",
            ev, label, g_chime_heard ? 1 : 0, g_windbombed ? 1 : 0);
        return NULL;
    }

    if (g_picked_idx < 0) {
        if (g_next_idx < 0) {
            g_next_idx = (int)((plat_now_ns() / 1000ull) % (uint64_t)SKIP_POOL_COUNT);
        }
        g_picked_idx = g_next_idx;
        g_next_idx = (g_next_idx + 1) % SKIP_POOL_COUNT;
        g_in_priest_demo = true;
        LOG("[shrine-skip] skipped shrine (%s:%s, windbomb=%d chime=%d) -> pool #%d\n",
            ev, label, g_windbombed ? 1 : 0, g_chime_heard ? 1 : 0, g_picked_idx);
    }

    snprintf(g_formatted, sizeof g_formatted, k_skip_lines[g_picked_idx], reward);
    return g_formatted;
}
