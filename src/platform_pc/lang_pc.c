/*
 * lang_pc.c - runtime language selection:
 *   - pt-br (default): embedded Brazilian Portuguese strings + tables
 *     (compiled directly into pokefirered.exe, no external ROM needed)
 *   - en: built-in English strings from pret/pokefirered Rev 1
 *   - fr: optional French text loaded from the player's own French ROM
 *
 * Priority: CLI (--lang) > env (PFR_LANG) > config.ini ([game] language, default pt-br).
 */
#include "pc_hal.h"
#include "platform_pc.h"

#include <SDL.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <sys/mman.h>
#include <unistd.h>
#endif

/* The French ROM of this game (16 MiB). */
#define FR_ROM_SIZE  0x1000000u
#if defined(LEAFGREEN)
#if defined(PFR_HAVE_LANG_MAP)
#define FR_ROM_LANG_MAP 1
#else
#define FR_ROM_LANG_MAP 0
#endif
#define FR_ROM_CODE  "BPGF"
#define FR_ROM_CRC32 0xBA3285E3u
#define FR_ROM_NAME  "French LeafGreen"
#else
#define FR_ROM_LANG_MAP 1
#define FR_ROM_CODE  "BPRF"
#define FR_ROM_CRC32 0x5DC668F6u
#define FR_ROM_NAME  "French FireRed"
#endif

struct PfrLangText {
    const unsigned char *text;
    unsigned int offset, length;
};

/* Registry bounds: French ROM section + embedded PT-BR section. */
#if defined(_WIN32)
__attribute__((section(".rdata$pfrlang0"), used, aligned(8))) static const struct PfrLangText s_lang_begin[1];
__attribute__((section(".rdata$pfrlang2"), used, aligned(8))) static const struct PfrLangText s_lang_end[1];
#define LANG_BEGIN (s_lang_begin + 1)
#define LANG_END   (s_lang_end)

__attribute__((section(".rdata$pfrptbr0"), used, aligned(8))) static const struct PfrLangText s_ptbr_begin[1];
__attribute__((section(".rdata$pfrptbr2"), used, aligned(8))) static const struct PfrLangText s_ptbr_end[1];
#define PTBR_BEGIN (s_ptbr_begin + 1)
#define PTBR_END   (s_ptbr_end)
#elif defined(__APPLE__)
extern const struct PfrLangText s_lang_start[] __asm("section$start$__DATA$__pfrlang");
extern const struct PfrLangText s_lang_stop[] __asm("section$end$__DATA$__pfrlang");
#define LANG_BEGIN s_lang_start
#define LANG_END   s_lang_stop

extern const struct PfrLangText s_ptbr_start[] __asm("section$start$__DATA$__pfrptbr");
extern const struct PfrLangText s_ptbr_stop[] __asm("section$end$__DATA$__pfrptbr");
#define PTBR_BEGIN s_ptbr_start
#define PTBR_END   s_ptbr_stop
#else
extern const struct PfrLangText __start_pfr_lang[] __attribute__((weak));
extern const struct PfrLangText __stop_pfr_lang[] __attribute__((weak));
#define LANG_BEGIN __start_pfr_lang
#define LANG_END   __stop_pfr_lang

extern const struct PfrLangText __start_pfr_ptbr[] __attribute__((weak));
extern const struct PfrLangText __stop_pfr_ptbr[] __attribute__((weak));
#define PTBR_BEGIN __start_pfr_ptbr
#define PTBR_END   __stop_pfr_ptbr
#endif

#if defined(PFR_HAVE_PTBR)
extern const unsigned char gPfrPtbrStringBlob[];
extern const unsigned int gPfrPtbrStringBlobSize;
void pc_lang_tables_apply_ptbr(void);
#endif

static char s_lang[8] = "en";
static char s_cli_lang[16];

const char *pc_lang_current(void) {
    return s_lang;
}

void pc_lang_set_cli(const char *lang) {
    snprintf(s_cli_lang, sizeof s_cli_lang, "%s", lang ? lang : "");
}

#if FR_ROM_LANG_MAP
static uint32_t crc32_of(const uint8_t *p, size_t n) {
    static uint32_t table[256];
    if (table[1] == 0) {
        for (uint32_t i = 0; i < 256; i++) {
            uint32_t c = i;
            for (int k = 0; k < 8; k++) {
                c = (c & 1) ? 0xEDB88320u ^ (c >> 1) : c >> 1;
            }
            table[i] = c;
        }
    }
    uint32_t c = 0xFFFFFFFFu;
    for (size_t i = 0; i < n; i++) {
        c = table[(c ^ p[i]) & 0xFF] ^ (c >> 8);
    }
    return c ^ 0xFFFFFFFFu;
}

static uint8_t *load_rom(const char *path) {
    FILE *f = fopen(path, "rb");
    if (f == NULL) {
        return NULL;
    }
    uint8_t *rom = malloc(FR_ROM_SIZE);
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (rom == NULL || size != (long)FR_ROM_SIZE || fread(rom, 1, FR_ROM_SIZE, f) != FR_ROM_SIZE) {
        free(rom);
        rom = NULL;
    }
    fclose(f);
    return rom;
}
#endif

/* Makes the page(s) of [p, p+n) writable (strings live in read-only data). */
void pc_lang_make_writable(const void *p, size_t n) {
    static uintptr_t last_page = 0;
#if defined(_WIN32)
    const uintptr_t page = 4096;
#else
    const uintptr_t page = (uintptr_t)sysconf(_SC_PAGESIZE);
#endif
    uintptr_t a = (uintptr_t)p & ~(page - 1);
    uintptr_t end = ((uintptr_t)p + n + page - 1) & ~(page - 1);
    for (; a < end; a += page) {
        if (a == last_page) {
            continue;
        }
#if defined(_WIN32)
        DWORD old;
        VirtualProtect((void *)a, page, PAGE_READWRITE, &old);
#else
        mprotect((void *)a, page, PROT_READ | PROT_WRITE);
#endif
        last_page = a;
    }
}

void pc_lang_tables_apply(const uint8_t *rom);   /* lang_tables_pc.c */

static bool is_ptbr_name(const char *w) {
    return SDL_strcasecmp(w, "pt-br") == 0
        || SDL_strcasecmp(w, "pt_br") == 0
        || SDL_strcasecmp(w, "ptbr") == 0
        || SDL_strcasecmp(w, "pt") == 0
        || SDL_strcasecmp(w, "auto") == 0;
}

void pc_lang_apply(void) {
    const char *want = s_cli_lang[0] ? s_cli_lang : getenv("PFR_LANG");
    if (want == NULL || *want == '\0') {
        want = pc_config_get("game", "language", "pt-br");
    }
    if (SDL_strcasecmp(want, "en") == 0) {
        snprintf(s_lang, sizeof s_lang, "en");
        pc_log("lang: English");
        return;
    }

#if defined(PFR_HAVE_PTBR)
    if (is_ptbr_name(want)) {
        int applied = 0, skipped = 0;
        for (const struct PfrLangText *e = PTBR_BEGIN; e < PTBR_END; e++) {
            if (e->text == NULL) {
                continue;   /* section padding */
            }
            if (e->length == 0 || e->offset + e->length > gPfrPtbrStringBlobSize
                || gPfrPtbrStringBlob[e->offset + e->length - 1] != 0xFF) {
                skipped++;
                continue;
            }
            pc_lang_make_writable(e->text, e->length);
            memcpy((void *)e->text, gPfrPtbrStringBlob + e->offset, e->length);
            applied++;
        }
        pc_lang_tables_apply_ptbr();
        snprintf(s_lang, sizeof s_lang, "pt-br");
        pc_log("lang: Portuguese (BR) embedded (%d strings%s)", applied, skipped ? ", some skipped" : "");
        return;
    }
#endif

    bool asked_fr = SDL_strcasecmp(want, "fr") == 0;
#if !FR_ROM_LANG_MAP
    pc_log("lang: English (%s: language not available)", want);
#else
    if (!asked_fr) {
        pc_log("lang: English (unknown language '%s')", want);
        return;
    }
    char path[1100];
    if (!pc_rom_find_language('F', path, sizeof path)) {
        pc_log("lang: French asked, but no " FR_ROM_NAME " ROM (" FR_ROM_CODE ") found: English");
        return;
    }
    uint8_t *rom = load_rom(path);
    if (rom == NULL) {
        pc_log("lang: cannot read %s (expected 16 MiB): English", path);
        return;
    }
    uint32_t crc = crc32_of(rom, FR_ROM_SIZE);
    if (crc != FR_ROM_CRC32) {
        pc_log("lang: %s is a " FR_ROM_NAME " ROM but not the expected one (CRC %08X, want %08X): English",
               path, (unsigned)crc, (unsigned)FR_ROM_CRC32);
        free(rom);
        return;
    }
    int applied = 0, skipped = 0;
    for (const struct PfrLangText *e = LANG_BEGIN; e < LANG_END; e++) {
        if (e->text == NULL) {
            continue;
        }
        if (e->offset + e->length > FR_ROM_SIZE || e->length == 0
            || rom[e->offset + e->length - 1] != 0xFF) {
            skipped++;
            continue;
        }
        pc_lang_make_writable(e->text, e->length);
        memcpy((void *)e->text, rom + e->offset, e->length);
        applied++;
    }
    pc_lang_tables_apply(rom);
    free(rom);
    snprintf(s_lang, sizeof s_lang, "fr");
    pc_log("lang: French from %s (%d strings%s)", path, applied, skipped ? ", some skipped" : "");
#endif
}

int pc_lang_is_french(void) {
    return s_lang[0] == 'f';
}

int pc_lang_is_ptbr(void) {
    return strcmp(s_lang, "pt-br") == 0;
}
