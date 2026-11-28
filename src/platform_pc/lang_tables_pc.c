/*
 * lang_tables_pc.c - Localized names stored inside fixed-size game tables:
 *   species, moves, abilities, types, trainer classes, items, trainers,
 *   Pokedex categories, and berries.
 *
 * Supports both:
 *   - Embedded PT-BR patches (pc_lang_tables_apply_ptbr, from ptbr_data_gen.c)
 *   - Optional French ROM copy (pc_lang_tables_apply)
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "pc_hal.h"
#include "platform_pc.h"

#include "global.h"
#include "data.h"
#include "battle.h"
#include "battle_main.h"
#include "item.h"
#include "pokedex.h"
#include "berry.h"

void pc_lang_make_writable(const void *p, size_t n);   /* lang_pc.c */

extern const struct Item gItems[];
extern const struct PokedexEntry gPokedexEntries[];
extern const struct Berry gBerries[];

struct LangTable {
    const char *name;
    const void *table;   /* first PC entry */
    size_t pcStride, pcField;
    uint32_t frOffset, frStride, frField, size, count;
};

#define TABLE(sym, field, fr, frStride, frField, count)                          \
    { #sym, sym, sizeof(sym[0]), offsetof(__typeof__(sym[0]), field), fr, frStride, \
      frField, sizeof(((__typeof__(sym[0]) *)0)->field), count }
#define NAMES(sym, fr, count) \
    { #sym, sym, sizeof(sym[0]), 0, fr, sizeof(sym[0]), 0, sizeof(sym[0]), count }

static const struct LangTable sTables[] = {
#if !defined(LEAFGREEN)
    /* Pokemon - Version Rouge Feu (France) rev 0 (BPRF) */
    NAMES(gSpeciesNames, 0x2402EC, 412),
    NAMES(gMoveNames, 0x2414A0, 355),
    NAMES(gAbilityNames, 0x24A090, 78),
    NAMES(gTypeNames, 0x2495AC, 18),
    NAMES(gTrainerClassNames, 0x238964, 107),
    TABLE(gItems, name, 0x3D3324, 44, 0, 375),
    TABLE(gTrainers, trainerName, 0x238ED4, 40, 4, 743),
    TABLE(gPokedexEntries, categoryName, 0x447F70, 36, 0, 387),
#else
    /* Pokemon - Version Vert Feuille (France) rev 0 (BPGF) */
    NAMES(gSpeciesNames, 0x2402C8, 412),
    NAMES(gMoveNames, 0x24147C, 355),
    NAMES(gAbilityNames, 0x24A06C, 78),
    NAMES(gTypeNames, 0x249588, 18),
    NAMES(gTrainerClassNames, 0x238940, 107),
    TABLE(gItems, name, 0x3D3160, 44, 0, 375),
    TABLE(gTrainers, trainerName, 0x238EB0, 40, 4, 743),
    TABLE(gPokedexEntries, categoryName, 0x446D30, 36, 0, 387),
#endif
};

void pc_lang_tables_apply(const uint8_t *rom) {
    for (size_t t = 0; t < sizeof sTables / sizeof sTables[0]; t++) {
        const struct LangTable *lt = &sTables[t];
        if (lt->name == NULL) {
            continue;
        }
        int copied = 0;
        for (uint32_t k = 0; k < lt->count; k++) {
            const uint8_t *src = rom + lt->frOffset + k * lt->frStride + lt->frField;
            if (memchr(src, 0xFF, lt->size) == NULL) {
                continue;
            }
            uint8_t *dst = (uint8_t *)lt->table + k * lt->pcStride + lt->pcField;
            pc_lang_make_writable(dst, lt->size);
            memcpy(dst, src, lt->size);
            copied++;
        }
        pc_log("lang: %s: %d/%u French names", lt->name, copied, (unsigned)lt->count);
    }
}

#if defined(PFR_HAVE_PTBR)
struct PfrPtbrTableEntry {
    uint16_t index;
    uint8_t len;
    uint8_t data[14];
};

struct PfrPtbrTableDesc {
    const char *name;
    const struct PfrPtbrTableEntry *entries;
    uint32_t count;
};

extern const struct PfrPtbrTableDesc gPfrPtbrTables[];
extern const uint32_t gPfrPtbrTableCount;

static const struct LangTable sPtbrTargets[] = {
    NAMES(gSpeciesNames, 0, 412),
    NAMES(gMoveNames, 0, 355),
    NAMES(gAbilityNames, 0, 78),
    NAMES(gTypeNames, 0, 18),
    NAMES(gTrainerClassNames, 0, 107),
    TABLE(gItems, name, 0, 0, 0, 375),
    TABLE(gTrainers, trainerName, 0, 0, 0, 743),
    TABLE(gPokedexEntries, categoryName, 0, 0, 0, 387),
    TABLE(gBerries, name, 0, 0, 0, 43),
};

void pc_lang_tables_apply_ptbr(void) {
    for (uint32_t d = 0; d < gPfrPtbrTableCount; d++) {
        const struct PfrPtbrTableDesc *desc = &gPfrPtbrTables[d];
        const struct LangTable *lt = NULL;
        for (size_t t = 0; t < sizeof sPtbrTargets / sizeof sPtbrTargets[0]; t++) {
            if (strcmp(sPtbrTargets[t].name, desc->name) == 0) {
                lt = &sPtbrTargets[t];
                break;
            }
        }
        if (lt == NULL) {
            pc_warn("lang: unknown PT-BR table '%s'", desc->name);
            continue;
        }
        int applied = 0;
        for (uint32_t i = 0; i < desc->count; i++) {
            const struct PfrPtbrTableEntry *e = &desc->entries[i];
            if (e->index >= lt->count || e->len == 0 || e->len > lt->size || e->len > sizeof(e->data)) {
                continue;
            }
            if (e->data[e->len - 1] != 0xFF) {
                continue;
            }
            uint8_t *dst = (uint8_t *)lt->table + e->index * lt->pcStride + lt->pcField;
            pc_lang_make_writable(dst, lt->size);
            memcpy(dst, e->data, e->len);
            if (e->len < lt->size) {
                memset(dst + e->len, 0xFF, lt->size - e->len);
            }
            applied++;
        }
        pc_log("lang: %s: %d/%u PT-BR names", lt->name, applied, (unsigned)lt->count);
    }
}
#endif
