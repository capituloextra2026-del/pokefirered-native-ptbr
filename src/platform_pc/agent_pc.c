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
#include "field_player_avatar.h"
#include "fieldmap.h"
#include "item.h"
#include "item_menu.h"
#include "main.h"
#include "menu.h"
#include "metatile_behavior.h"
#include "money.h"
#include "overworld.h"
#include "party_menu.h"
#include "pokedex.h"
#include "pokemon.h"
#include "save.h"
extern u32 gSaveCounter;
extern u8 PC_GetStartMenuState(u8 *out_cursor, u8 *out_count, u8 *out_option);
extern char gPcWindowText[128];
#include "script.h"
#include "constants/battle.h"
#include "constants/event_objects.h"
#include "constants/flags.h"
#include "constants/items.h"
#include "constants/pokemon.h"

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
    uint8_t kind; /* 0=none, 1=NPC/person, 2=item_ball, 3=door/warp */
} AgentEntity;

typedef struct {
    uint16_t move_id;
    uint8_t  pp;
    uint8_t  power;
    uint8_t  type;
} AgentMove;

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
    /* --- v2 expansion (+167 bytes) --- */
    uint16_t map_width;
    uint16_t map_height;
    uint8_t  map_conn_mask;       /* bit0=N, bit1=S, bit2=W, bit3=E */
    uint8_t  player_elevation;
    uint8_t  local_grid[11 * 11]; /* egocentric [-5..+5]x[-5..+5] */
    uint8_t  battle_flags;        /* bit0=trainer, bit1=double, bit2=safari, bit3=legendary */
    uint8_t  battle_action_cursor;
    uint8_t  battle_move_cursor;
    uint8_t  active_party_idx;
    uint8_t  player_type1;
    uint8_t  player_type2;
    uint8_t  enemy_type1;
    uint8_t  enemy_type2;
    uint8_t  player_status;       /* bit0=SLP,1=PSN,2=BRN,3=FRZ,4=PAR,5=TOX */
    uint8_t  enemy_status;
    AgentMove active_moves[4];
    uint8_t  pokeballs_count;
    uint8_t  potions_count;
    uint8_t  status_heals_count;
    uint8_t  key_items_mask;
    uint8_t  hm_mask;
    uint8_t  party_status_mask;
    uint16_t dex_seen;
    uint16_t dex_caught;
    uint8_t  menu_id;     /* 0=none, 1=Start, 2=Bag, 3=Party, 4=Submenu, 5=Dialog/Choice, 6=Battle */
    uint8_t  menu_cursor;
    uint8_t  menu_option;
    char     window_text[128];
    uint8_t  screen_gray[120 * 80];
} AgentObs;
#pragma pack(pop)

static uint8_t pack_status1(u32 st) {
    uint8_t m = 0;
    if (st & STATUS1_SLEEP)        m |= (1u << 0);
    if (st & STATUS1_POISON)       m |= (1u << 1);
    if (st & STATUS1_BURN)         m |= (1u << 2);
    if (st & STATUS1_FREEZE)       m |= (1u << 3);
    if (st & STATUS1_PARALYSIS)    m |= (1u << 4);
    if (st & STATUS1_TOXIC_POISON) m |= (1u << 5);
    return m;
}

static uint8_t clamp_u8(u32 v) {
    return v > 255u ? 255u : (uint8_t)v;
}

static uint8_t classify_tile(int tx, int ty, const AgentEntity *ents, uint8_t ec) {
    for (uint8_t j = 0; j < ec; j++) {
        if (ents[j].x == tx && ents[j].y == ty) {
            if (ents[j].kind == 2) return 7;
            if (ents[j].kind == 3) return 2;
            return 6;
        }
    }
    u8 beh = (u8)MapGridGetMetatileBehaviorAt((s16)(tx + 7), (s16)(ty + 7));
    if (MetatileBehavior_IsWarpDoor(beh) || MetatileBehavior_IsWarpDoor_2(beh) || MetatileBehavior_IsWarpPad(beh)) {
        return 2;
    }
    if (MetatileBehavior_IsTallGrass(beh)) {
        return 3;
    }
    if (MetatileBehavior_IsSurfable(beh)) {
        return 4;
    }
    if (MetatileBehavior_IsJumpEast(beh) || MetatileBehavior_IsJumpWest(beh)
        || MetatileBehavior_IsJumpNorth(beh) || MetatileBehavior_IsJumpSouth(beh)) {
        return 5;
    }
    if (MapGridGetCollisionAt(tx + 7, ty + 7)) {
        return 1;
    }
    return 0;
}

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
    if (gMain.callback1 == CB1_Overworld) {
        obs.facing = (uint8_t)GetPlayerFacingDirection();
        obs.player_elevation = (uint8_t)PlayerGetElevation();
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
    if (FlagGet(FLAG_SYS_POKEMON_GET))                       fb |= (1ull << 0);
    if (FlagGet(FLAG_SYS_POKEDEX_GET))                       fb |= (1ull << 1);
    if (FlagGet(FLAG_SYS_B_DASH))                            fb |= (1ull << 2);
    if (FlagGet(FLAG_VISITED_OAKS_LAB))                      fb |= (1ull << 3);
    if (FlagGet(FLAG_BEAT_RIVAL_IN_OAKS_LAB))                fb |= (1ull << 4);
    if (FlagGet(FLAG_GOT_POTION_ON_ROUTE_1))                 fb |= (1ull << 5);
    if (FlagGet(FLAG_GOT_POKEBALLS_FROM_OAK_AFTER_22_RIVAL)) fb |= (1ull << 6);
    if (FlagGet(FLAG_GOT_TM39_FROM_BROCK))                   fb |= (1ull << 7);
    if (FlagGet(FLAG_GOT_FOSSIL_FROM_MT_MOON))               fb |= (1ull << 8);
    if (FlagGet(FLAG_HELPED_BILL_IN_SEA_COTTAGE))            fb |= (1ull << 9);
    if (FlagGet(FLAG_GOT_SS_TICKET))                         fb |= (1ull << 10);
    if (FlagGet(FLAG_GOT_HM01))                              fb |= (1ull << 11);
    if (FlagGet(FLAG_GOT_HM02))                              fb |= (1ull << 12);
    if (FlagGet(FLAG_GOT_HM03))                              fb |= (1ull << 13);
    if (FlagGet(FLAG_GOT_HM04))                              fb |= (1ull << 14);
    if (FlagGet(FLAG_GOT_HM05))                              fb |= (1ull << 15);
    if (FlagGet(FLAG_GOT_BICYCLE))                           fb |= (1ull << 16);
    if (FlagGet(FLAG_OPENED_ROCKET_HIDEOUT))                 fb |= (1ull << 17);
    if (FlagGet(FLAG_RESCUED_MR_FUJI))                       fb |= (1ull << 18);
    if (FlagGet(FLAG_GOT_POKE_FLUTE))                        fb |= (1ull << 19);
    if (FlagGet(FLAG_WOKE_UP_ROUTE_12_SNORLAX))              fb |= (1ull << 20);
    if (FlagGet(FLAG_GOT_MASTER_BALL_FROM_SILPH))            fb |= (1ull << 21);
    if (FlagGet(FLAG_GOT_EXP_SHARE_FROM_OAKS_AIDE))          fb |= (1ull << 22);
    if (FlagGet(FLAG_GOT_OLD_ROD))                           fb |= (1ull << 23);
    obs.flags_bitmap = fb;

    uint8_t pcount = 0;
    uint8_t pstat_mask = 0;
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
        if (GetMonData(&gPlayerParty[i], MON_DATA_STATUS) != 0) {
            pstat_mask |= (uint8_t)(1u << i);
        }
        pcount++;
    }
    obs.party_count = pcount;
    obs.party_status_mask = pstat_mask;

    if (obs.in_battle) {
        obs.enemy_species = (uint16_t)GetMonData(&gEnemyParty[0], MON_DATA_SPECIES);
        obs.enemy_level = (uint8_t)GetMonData(&gEnemyParty[0], MON_DATA_LEVEL);
        obs.enemy_hp = (uint16_t)GetMonData(&gEnemyParty[0], MON_DATA_HP);
        obs.enemy_max_hp = (uint16_t)GetMonData(&gEnemyParty[0], MON_DATA_MAX_HP);

        uint8_t bf = 0;
        if (gBattleTypeFlags & BATTLE_TYPE_TRAINER)                            bf |= (1u << 0);
        if (gBattleTypeFlags & BATTLE_TYPE_DOUBLE)                             bf |= (1u << 1);
        if (gBattleTypeFlags & BATTLE_TYPE_SAFARI)                             bf |= (1u << 2);
        if (gBattleTypeFlags & (BATTLE_TYPE_LEGENDARY | BATTLE_TYPE_LEGENDARY_FRLG)) bf |= (1u << 3);
        obs.battle_flags = bf;
        obs.battle_action_cursor = gActionSelectionCursor[0];
        obs.battle_move_cursor = gMoveSelectionCursor[0];
        obs.active_party_idx = (uint8_t)(gBattlerPartyIndexes[0] < PARTY_SIZE ? gBattlerPartyIndexes[0] : 0);
        obs.player_type1 = gBattleMons[0].type1;
        obs.player_type2 = gBattleMons[0].type2;
        obs.enemy_type1 = gBattleMons[1].type1;
        obs.enemy_type2 = gBattleMons[1].type2;
        obs.player_status = pack_status1(gBattleMons[0].status1);
        obs.enemy_status = pack_status1(gBattleMons[1].status1);
        for (int m = 0; m < MAX_MON_MOVES; m++) {
            u16 mid = gBattleMons[0].moves[m];
            obs.active_moves[m].move_id = mid;
            obs.active_moves[m].pp = gBattleMons[0].pp[m];
            obs.active_moves[m].power = mid ? gBattleMoves[mid].power : 0;
            obs.active_moves[m].type = mid ? gBattleMoves[mid].type : TYPE_NONE;
        }
    } else if (pcount > 0) {
        u16 sp0 = obs.party[0].species;
        obs.player_type1 = gSpeciesInfo[sp0].types[0];
        obs.player_type2 = gSpeciesInfo[sp0].types[1];
        obs.player_status = pack_status1(GetMonData(&gPlayerParty[0], MON_DATA_STATUS));
        for (int m = 0; m < MAX_MON_MOVES; m++) {
            u16 mid = (u16)GetMonData(&gPlayerParty[0], (s32)(MON_DATA_MOVE1 + m));
            obs.active_moves[m].move_id = mid;
            obs.active_moves[m].pp = (uint8_t)GetMonData(&gPlayerParty[0], (s32)(MON_DATA_PP1 + m));
            obs.active_moves[m].power = mid ? gBattleMoves[mid].power : 0;
            obs.active_moves[m].type = mid ? gBattleMoves[mid].type : TYPE_NONE;
        }
    }

    if (gSaveBlock1Ptr != NULL && gSaveBlock2Ptr != NULL) {
        u32 balls = BagGetQuantityByItemId(ITEM_POKE_BALL)
                  + BagGetQuantityByItemId(ITEM_GREAT_BALL)
                  + BagGetQuantityByItemId(ITEM_ULTRA_BALL)
                  + BagGetQuantityByItemId(ITEM_MASTER_BALL);
        u32 pots = BagGetQuantityByItemId(ITEM_POTION)
                 + BagGetQuantityByItemId(ITEM_SUPER_POTION)
                 + BagGetQuantityByItemId(ITEM_HYPER_POTION)
                 + BagGetQuantityByItemId(ITEM_MAX_POTION)
                 + BagGetQuantityByItemId(ITEM_FULL_RESTORE);
        u32 heals = BagGetQuantityByItemId(ITEM_ANTIDOTE)
                  + BagGetQuantityByItemId(ITEM_PARALYZE_HEAL)
                  + BagGetQuantityByItemId(ITEM_AWAKENING)
                  + BagGetQuantityByItemId(ITEM_BURN_HEAL)
                  + BagGetQuantityByItemId(ITEM_FULL_HEAL);
        obs.pokeballs_count = clamp_u8(balls);
        obs.potions_count = clamp_u8(pots);
        obs.status_heals_count = clamp_u8(heals);

        uint8_t km = 0;
        if (CheckBagHasItem(ITEM_OAKS_PARCEL, 1)) km |= (1u << 0);
        if (CheckBagHasItem(ITEM_TOWN_MAP, 1))    km |= (1u << 1);
        if (CheckBagHasItem(ITEM_BICYCLE, 1))     km |= (1u << 2);
        if (CheckBagHasItem(ITEM_POKE_FLUTE, 1))  km |= (1u << 3);
        if (CheckBagHasItem(ITEM_SILPH_SCOPE, 1)) km |= (1u << 4);
        if (FlagGet(FLAG_GOT_SS_TICKET))          km |= (1u << 5);
        if (CheckBagHasItem(ITEM_CARD_KEY, 1))    km |= (1u << 6);
        if (CheckBagHasItem(ITEM_GOLD_TEETH, 1))  km |= (1u << 7);
        obs.key_items_mask = km;

        uint8_t hm = 0;
        for (int h = 0; h < 6; h++) {
            if (CheckBagHasItem((u16)(ITEM_HM01 + h), 1)) {
                hm |= (uint8_t)(1u << h);
            }
        }
        obs.hm_mask = hm;
        obs.dex_seen = (uint16_t)GetNationalPokedexCount(FLAG_GET_SEEN);
        obs.dex_caught = (uint16_t)GetNationalPokedexCount(FLAG_GET_CAUGHT);
    }

    {
        u8 sm_cur = 0, sm_cnt = 0, sm_opt = 0;
        if (obs.in_battle) {
            obs.menu_id = 6;
            obs.menu_cursor = gActionSelectionCursor[0];
            obs.menu_option = gMoveSelectionCursor[0];
        } else if (PC_GetStartMenuState(&sm_cur, &sm_cnt, &sm_opt)) {
            obs.menu_id = 1;
            obs.menu_cursor = sm_cur;
            obs.menu_option = sm_opt;
        } else if (gMain.callback2 == CB2_BagMenuFromStartMenu || gMain.callback2 == CB2_BagMenuFromBattle) {
            obs.menu_id = 2;
            obs.menu_cursor = Menu_GetCursorPos();
            obs.menu_option = obs.menu_cursor;
        } else if (gMain.callback2 == CB2_PartyMenuFromStartMenu) {
            obs.menu_id = 3;
            obs.menu_cursor = Menu_GetCursorPos();
            obs.menu_option = obs.menu_cursor;
        } else if (obs.dialog_active) {
            obs.menu_id = 5;
            obs.menu_cursor = Menu_GetCursorPos();
            obs.menu_option = obs.menu_cursor;
        } else if (gMain.callback1 != CB1_Overworld || !obs.player_free) {
            obs.menu_id = 4;
            obs.menu_cursor = Menu_GetCursorPos();
            obs.menu_option = obs.menu_cursor;
        }
    }
    memcpy(obs.window_text, gPcWindowText, sizeof obs.window_text);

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
    /* Exporta gatilhos/colisores de cutscene carregados no mapa atual (coordEvents, kind = 4). */
    if (gMain.callback1 == CB1_Overworld && gMapHeader.events != NULL && gMapHeader.events->coordEvents != NULL) {
        int cc = gMapHeader.events->coordEventCount;
        for (int i = 0; i < cc && ec < 16; i++) {
            obs.entities[ec].x = (int16_t)gMapHeader.events->coordEvents[i].x;
            obs.entities[ec].y = (int16_t)gMapHeader.events->coordEvents[i].y;
            obs.entities[ec].kind = 4;
            ec++;
        }
    }
    obs.entity_count = ec;

    if (gSaveBlock1Ptr != NULL && !obs.in_battle && gMain.callback1 == CB1_Overworld) {
        if (gMapHeader.mapLayout != NULL) {
            obs.map_width = (uint16_t)gMapHeader.mapLayout->width;
            obs.map_height = (uint16_t)gMapHeader.mapLayout->height;
        }
        if (gMapHeader.connections != NULL && gMapHeader.connections->connections != NULL) {
            uint8_t cm = 0;
            for (s32 c = 0; c < gMapHeader.connections->count; c++) {
                u8 dir = gMapHeader.connections->connections[c].direction;
                if (dir == CONNECTION_NORTH)      cm |= (1u << 0);
                else if (dir == CONNECTION_SOUTH) cm |= (1u << 1);
                else if (dir == CONNECTION_WEST)  cm |= (1u << 2);
                else if (dir == CONNECTION_EAST)  cm |= (1u << 3);
            }
            obs.map_conn_mask = cm;
        }
        for (int dy = -5; dy <= 5; dy++) {
            for (int dx = -5; dx <= 5; dx++) {
                obs.local_grid[(dy + 5) * 11 + (dx + 5)] = classify_tile((int)obs.x + dx, (int)obs.y + dy, obs.entities, ec);
            }
        }
        obs.adj_tiles[0] = obs.local_grid[4 * 11 + 5]; /* UP    */
        obs.adj_tiles[1] = obs.local_grid[6 * 11 + 5]; /* DOWN  */
        obs.adj_tiles[2] = obs.local_grid[5 * 11 + 4]; /* LEFT  */
        obs.adj_tiles[3] = obs.local_grid[5 * 11 + 6]; /* RIGHT */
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
