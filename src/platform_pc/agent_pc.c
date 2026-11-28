/*
 * agent_pc.c - binary stdin/stdout protocol for RL training (--agent).
 * Built with game headers so structured state (map, pos, party, enemy, badges,
 * flags) is exported directly without fragile RAM scanning.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if defined(_WIN32)
#include <fcntl.h>
#include <io.h>
#endif

#include "agent_pc.h"
#include "pc_hal.h"
#include "platform_pc.h"
#include "savestate_pc.h"

#include "global.h"
#include "battle.h"
#include "event_data.h"
#include "fieldmap.h"
#include "main.h"
#include "metatile_behavior.h"
#include "money.h"
#include "overworld.h"
#include "pokemon.h"
#include "save.h"
extern u32 gSaveCounter;
#include "script.h"
#include "constants/event_objects.h"
#include "constants/flags.h"

enum {
    CMD_STEP      = 1,
    CMD_SAVE_CKPT = 3,
    CMD_LOAD_CKPT = 4,
    CMD_QUIT      = 9,
};

#pragma pack(push, 1)
typedef struct {
    uint16_t species;
    uint8_t  level;
    uint16_t hp;
    uint16_t max_hp;
    uint32_t exp;
} AgentMon;

typedef struct {
    int16_t x;
    int16_t y;
    uint8_t kind; /* 0=none, 1=NPC/person, 2=item_ball */
} AgentEntity;

typedef struct {
    uint32_t frame;
    uint8_t  map_group;
    uint8_t  map_num;
    int16_t  x;
    int16_t  y;
    uint8_t  facing;
    uint8_t  in_battle;
    uint8_t  dialog_active;
    uint8_t  menu_state;
    uint8_t  player_free;
    uint8_t  badges;
    uint32_t money;
    uint8_t  party_count;
    AgentMon party[6];
    uint16_t enemy_species;
    uint8_t  enemy_level;
    uint16_t enemy_hp;
    uint16_t enemy_max_hp;
    uint64_t flags_bitmap;
    uint8_t  entity_count;
    AgentEntity entities[16];
    uint8_t  adj_tiles[4]; /* 0=UP, 1=DOWN, 2=LEFT, 3=RIGHT: 0=livre,1=parede,2=porta/warp,3=mato,4=agua,5=pulo,6=npc,7=item */
    uint8_t  screen_gray[120 * 80];
} AgentObs;
#pragma pack(pop)

static bool     s_enabled;
static bool     s_started;
static uint16_t s_keys;
static int      s_steps_left;
static uint8_t  s_want_rgb;
static FILE    *s_out;

void pc_agent_enable(void) {
    s_enabled = true;
#if defined(_WIN32)
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
    int bin_fd = _dup(_fileno(stdout));
    _dup2(_fileno(stderr), _fileno(stdout));
    s_out = _fdopen(bin_fd, "wb");
#else
    int bin_fd = dup(fileno(stdout));
    dup2(fileno(stderr), fileno(stdout));
    s_out = fdopen(bin_fd, "wb");
#endif
}

bool pc_agent_enabled(void) {
    return s_enabled;
}

uint16_t pc_agent_input(uint64_t frame) {
    (void)frame;
    return s_keys;
}

static bool read_exact(void *buf, size_t n) {
    uint8_t *p = (uint8_t *)buf;
    while (n > 0) {
        size_t r = fread(p, 1, n, stdin);
        if (r == 0) {
            return false;
        }
        p += r;
        n -= r;
    }
    return true;
}

static void write_obs(uint64_t frame, const uint32_t *argb, uint8_t want_rgb) {
    static AgentObs obs;
    static uint8_t rgb[240 * 160 * 3];
    memset(&obs, 0, sizeof obs);
    obs.frame = (uint32_t)frame;

    if (gSaveBlock1Ptr != NULL) {
        obs.map_group = (uint8_t)gSaveBlock1Ptr->location.mapGroup;
        obs.map_num = (uint8_t)gSaveBlock1Ptr->location.mapNum;
        obs.x = (int16_t)gSaveBlock1Ptr->pos.x;
        obs.y = (int16_t)gSaveBlock1Ptr->pos.y;
        obs.money = GetMoney(&gSaveBlock1Ptr->money);
    }
    obs.in_battle = (gMain.inBattle != 0) ? 1 : 0;
    obs.dialog_active = ScriptContext_IsEnabled() ? 1 : 0;
    obs.menu_state = (uint8_t)(gSaveCounter & 0xFFu); /* contador real de saves in-game */
    obs.player_free = (gMain.callback1 == CB1_Overworld && !ArePlayerFieldControlsLocked() && !ScriptContext_IsEnabled()) ? 1 : 0;

    uint8_t badges = 0;
    for (int b = 0; b < 8; b++) {
        if (FlagGet((u16)(FLAG_BADGE01_GET + b))) {
            badges |= (uint8_t)(1u << b);
        }
    }
    obs.badges = badges;

    uint64_t fb = 0;
    if (FlagGet(FLAG_SYS_POKEMON_GET)) fb |= (1ull << 0);
    if (FlagGet(FLAG_SYS_POKEDEX_GET)) fb |= (1ull << 1);
    if (FlagGet(FLAG_SYS_B_DASH))      fb |= (1ull << 2);
    obs.flags_bitmap = fb;

    uint8_t pcount = 0;
    for (int i = 0; i < PARTY_SIZE; i++) {
        u16 sp = GetMonData(&gPlayerParty[i], MON_DATA_SPECIES);
        if (sp == 0) {
            break;
        }
        obs.party[i].species = sp;
        obs.party[i].level = (uint8_t)GetMonData(&gPlayerParty[i], MON_DATA_LEVEL);
        obs.party[i].hp = (uint16_t)GetMonData(&gPlayerParty[i], MON_DATA_HP);
        obs.party[i].max_hp = (uint16_t)GetMonData(&gPlayerParty[i], MON_DATA_MAX_HP);
        obs.party[i].exp = (uint32_t)GetMonData(&gPlayerParty[i], MON_DATA_EXP);
        pcount++;
    }
    obs.party_count = pcount;

    if (obs.in_battle) {
        obs.enemy_species = (uint16_t)GetMonData(&gEnemyParty[0], MON_DATA_SPECIES);
        obs.enemy_level = (uint8_t)GetMonData(&gEnemyParty[0], MON_DATA_LEVEL);
        obs.enemy_hp = (uint16_t)GetMonData(&gEnemyParty[0], MON_DATA_HP);
        obs.enemy_max_hp = (uint16_t)GetMonData(&gEnemyParty[0], MON_DATA_MAX_HP);
    }

    uint8_t ec = 0;
    for (int i = 0; i < OBJECT_EVENTS_COUNT && ec < 16; i++) {
        if (!gObjectEvents[i].active || gObjectEvents[i].isPlayer) {
            continue;
        }
        obs.entities[ec].x = (int16_t)(gObjectEvents[i].currentCoords.x - 7);
        obs.entities[ec].y = (int16_t)(gObjectEvents[i].currentCoords.y - 7);
        obs.entities[ec].kind = (gObjectEvents[i].graphicsId == OBJ_EVENT_GFX_ITEM_BALL) ? 2 : 1;
        ec++;
    }
    /* Exporta todas as portas, escadas e warps do mapa atual (kind = 3). */
    if (gMain.callback1 == CB1_Overworld && gMapHeader.events != NULL && gMapHeader.events->warps != NULL) {
        int wc = gMapHeader.events->warpCount;
        for (int i = 0; i < wc && ec < 16; i++) {
            obs.entities[ec].x = gMapHeader.events->warps[i].x;
            obs.entities[ec].y = gMapHeader.events->warps[i].y;
            obs.entities[ec].kind = 3;
            ec++;
        }
    }
    obs.entity_count = ec;

    if (gSaveBlock1Ptr != NULL && !obs.in_battle && gMain.callback1 == CB1_Overworld) {
        static const int kDx[4] = { 0, 0, -1, 1 };
        static const int kDy[4] = { -1, 1, 0, 0 };
        for (int d = 0; d < 4; d++) {
            int tx = (int)obs.x + kDx[d];
            int ty = (int)obs.y + kDy[d];
            uint8_t code = 0;
            for (uint8_t j = 0; j < ec; j++) {
                if (obs.entities[j].x == tx && obs.entities[j].y == ty) {
                    code = (obs.entities[j].kind == 2) ? 7 : 6;
                    break;
                }
            }
            if (code == 0) {
                u8 beh = (u8)MapGridGetMetatileBehaviorAt((s16)(tx + 7), (s16)(ty + 7));
                if (MetatileBehavior_IsWarpDoor(beh) || MetatileBehavior_IsWarpDoor_2(beh) || MetatileBehavior_IsWarpPad(beh)) {
                    code = 2;
                } else if (MetatileBehavior_IsTallGrass(beh)) {
                    code = 3;
                } else if (MetatileBehavior_IsSurfable(beh)) {
                    code = 4;
                } else if (MetatileBehavior_IsJumpEast(beh) || MetatileBehavior_IsJumpWest(beh)
                           || MetatileBehavior_IsJumpNorth(beh) || MetatileBehavior_IsJumpSouth(beh)) {
                    code = 5;
                } else if (MapGridGetCollisionAt(tx + 7, ty + 7)) {
                    code = 1;
                }
            }
            obs.adj_tiles[d] = code;
        }
    }

    if (argb) {
        /* Downsample 240x160 ARGB -> 120x80 grayscale (2x2 nearest). */
        for (int y = 0; y < 80; y++) {
            const uint32_t *row = argb + (y * 2) * 240;
            uint8_t *dst = obs.screen_gray + y * 120;
            for (int x = 0; x < 120; x++) {
                uint32_t c = row[x * 2];
                uint32_t r = (c >> 16) & 0xFFu;
                uint32_t g = (c >> 8) & 0xFFu;
                uint32_t b = c & 0xFFu;
                dst[x] = (uint8_t)((r * 77u + g * 150u + b * 29u) >> 8);
            }
        }
    }

    fwrite(&obs, 1, sizeof obs, s_out);
    if (want_rgb && argb) {
        uint8_t *d = rgb;
        for (int i = 0; i < 240 * 160; i++) {
            uint32_t c = argb[i];
            *d++ = (uint8_t)((c >> 16) & 0xFFu);
            *d++ = (uint8_t)((c >> 8) & 0xFFu);
            *d++ = (uint8_t)(c & 0xFFu);
        }
        fwrite(rgb, 1, sizeof rgb, s_out);
    }
    fflush(s_out);
}

void pc_agent_on_frame(uint64_t frame, const uint32_t *argb) {
    /* Let first 3 frames boot hardware/saveblock before serving commands. */
    if (!s_started) {
        if (frame < 3) {
            pc_irq_set_skip_render(true);
            return;
        }
        s_started = true;
        s_steps_left = 0;
        write_obs(frame, argb, 0);
    } else if (s_steps_left > 0) {
        s_steps_left--;
        if (s_steps_left > 0) {
            pc_irq_set_skip_render(s_steps_left > 1);
            return;
        }
        write_obs(frame, argb, s_want_rgb);
    }

    /* Command loop at safe frame boundary. */
    for (;;) {
        uint8_t op = 0;
        if (!read_exact(&op, 1)) {
            exit(0);
        }
        if (op == CMD_STEP) {
            uint8_t frames = 1;
            uint16_t keys = 0;
            uint8_t want_rgb = 0;
            if (!read_exact(&frames, 1) || !read_exact(&keys, 2) || !read_exact(&want_rgb, 1)) {
                exit(0);
            }
            s_keys = keys;
            s_steps_left = frames > 0 ? (int)frames : 1;
            s_want_rgb = want_rgb;
            pc_irq_set_skip_render(s_steps_left > 1);
            return;
        } else if (op == CMD_SAVE_CKPT) {
            uint16_t plen = 0;
            char path[512];
            if (!read_exact(&plen, 2) || plen >= sizeof path || !read_exact(path, plen)) {
                exit(0);
            }
            path[plen] = '\0';
            char err[128] = {0};
            uint8_t ok = pc_savestate_save_file(path, argb, "agent", err, sizeof err) ? 1 : 0;
            fwrite(&ok, 1, 1, s_out);
            fflush(s_out);
        } else if (op == CMD_LOAD_CKPT) {
            uint16_t plen = 0;
            char path[512];
            if (!read_exact(&plen, 2) || plen >= sizeof path || !read_exact(path, plen)) {
                exit(0);
            }
            path[plen] = '\0';
            char err[128] = {0};
            uint8_t ok = pc_savestate_load_file(path, err, sizeof err) ? 1 : 0;
            fwrite(&ok, 1, 1, s_out);
            write_obs(frame, argb, 0);
        } else if (op == CMD_QUIT) {
            exit(0);
        } else {
            exit(2);
        }
    }
}
