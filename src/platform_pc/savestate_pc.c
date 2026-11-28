/*
 * savestate_pc.c - deterministic native Save State engine for pokefirered PC.
 */
#include "savestate_pc.h"

#include "hw_pc.h"
#include "platform_pc.h"

#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#if defined(_WIN32)
#include <direct.h>
#define PFR_MKDIR(p) _mkdir(p)
#else
#include <sys/stat.h>
#define PFR_MKDIR(p) mkdir((p), 0755)
#endif

_Static_assert(sizeof(PfrStateHeader) == 176, "PfrStateHeader must be 176 bytes");

#define MAX_AUTO_SAVES 16
#define STATUS_MS      2600u

typedef struct {
    uint64_t frame;
    char     path[1024];
    bool     done;
} AutoSaveEntry;

static void     *s_game_data_ptr;
static size_t    s_game_data_size;
static uintptr_t s_code_anchor;
static char      s_lang[8] = "en";
static PcSavestateLabelProvider s_label_provider;

static char          s_states_dir[512] = "states";
static int           s_active_slot = PFR_STATE_MIN_SLOT;
static bool          s_req_save_slot;
static bool          s_req_load_slot;
static bool          s_req_screenshot;

static AutoSaveEntry s_auto_saves[MAX_AUTO_SAVES];
static int           s_auto_save_count;
static char          s_load_on_boot_path[1024];
static bool          s_load_on_boot_pending;

/* ---- helpers -------------------------------------------------------------- */

static void set_err(char *err, size_t cap, const char *fmt, ...) {
    if (!err || cap == 0) {
        return;
    }
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(err, cap, fmt, ap);
    va_end(ap);
}

static bool is_sep(char c) {
    return c == '/' || c == '\\';
}

static void make_dir_recursive(const char *dir) {
    if (!dir || !*dir) {
        return;
    }
    char buf[1024];
    size_t len = strlen(dir);
    if (len >= sizeof buf) {
        return;
    }
    memcpy(buf, dir, len + 1);
    /* Trim trailing separators. */
    while (len > 1 && is_sep(buf[len - 1])) {
        buf[--len] = '\0';
    }
    for (size_t i = 1; i < len; i++) {
        if (is_sep(buf[i])) {
            /* Skip Windows drive root like "C:\". */
            if (i == 2 && buf[1] == ':') {
                continue;
            }
            char saved = buf[i];
            buf[i] = '\0';
            PFR_MKDIR(buf);
            buf[i] = saved;
        }
    }
    if (!(len == 2 && buf[1] == ':')) {
        PFR_MKDIR(buf);
    }
}

static void ensure_parent_dir(const char *filepath) {
    if (!filepath || !*filepath) {
        return;
    }
    const char *last = NULL;
    for (const char *p = filepath; *p; p++) {
        if (is_sep(*p)) {
            last = p;
        }
    }
    if (!last || last == filepath) {
        return;
    }
    size_t n = (size_t)(last - filepath);
    if (n == 2 && filepath[1] == ':') {
        return;
    }
    char dir[1024];
    if (n >= sizeof dir) {
        return;
    }
    memcpy(dir, filepath, n);
    dir[n] = '\0';
    make_dir_recursive(dir);
}

uint32_t pc_savestate_crc32(const uint8_t *data, size_t len) {
    static uint32_t table[256];
    static bool init;
    if (!init) {
        for (uint32_t i = 0; i < 256; i++) {
            uint32_t c = i;
            for (int k = 0; k < 8; k++) {
                c = (c & 1u) ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
            }
            table[i] = c;
        }
        init = true;
    }
    uint32_t c = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; i++) {
        c = table[(c ^ data[i]) & 0xFFu] ^ (c >> 8);
    }
    return c ^ 0xFFFFFFFFu;
}

static void put_u16_le(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
}

static void put_u32_le(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)((v >> 24) & 0xFFu);
}

/* Encodes a 240x160 ARGB8888 framebuffer into a standard 24-bit bottom-up BMP
 * (exact size PFR_STATE_BMP24_SIZE = 115254 bytes, zero row padding since 240*3 % 4 == 0). */
static void encode_bmp24(uint8_t *out, const uint32_t *argb) {
    const uint32_t w = PC_GBA_WIDTH;
    const uint32_t h = PC_GBA_HEIGHT;
    const uint32_t pixel_bytes = w * h * 3u;
    const uint32_t file_size = 54u + pixel_bytes;

    memset(out, 0, 54);
    /* BITMAPFILEHEADER (14 bytes) */
    out[0] = 'B';
    out[1] = 'M';
    put_u32_le(out + 2, file_size);
    put_u32_le(out + 10, 54u);
    /* BITMAPINFOHEADER (40 bytes) */
    put_u32_le(out + 14, 40u);
    put_u32_le(out + 18, w);
    put_u32_le(out + 22, h);
    put_u16_le(out + 26, 1u);   /* planes */
    put_u16_le(out + 28, 24u);  /* bpp */
    put_u32_le(out + 30, 0u);   /* BI_RGB */
    put_u32_le(out + 34, pixel_bytes);
    put_u32_le(out + 38, 2835u);
    put_u32_le(out + 42, 2835u);

    uint8_t *dst = out + 54;
    for (int y = (int)h - 1; y >= 0; y--) {
        const uint32_t *row = argb + (size_t)y * w;
        for (uint32_t x = 0; x < w; x++) {
            uint32_t px = row[x];
            dst[0] = (uint8_t)(px & 0xFFu);         /* B */
            dst[1] = (uint8_t)((px >> 8) & 0xFFu);  /* G */
            dst[2] = (uint8_t)((px >> 16) & 0xFFu); /* R */
            dst += 3;
        }
    }
}

bool pc_savestate_write_bmp24(const char *path, const uint32_t *argb) {
    if (!path || !*path || !argb) {
        return false;
    }
    ensure_parent_dir(path);
    uint8_t *buf = malloc(PFR_STATE_BMP24_SIZE);
    if (!buf) {
        return false;
    }
    encode_bmp24(buf, argb);
    FILE *f = fopen(path, "wb");
    if (!f) {
        free(buf);
        return false;
    }
    bool ok = fwrite(buf, 1, PFR_STATE_BMP24_SIZE, f) == PFR_STATE_BMP24_SIZE;
    ok = (fclose(f) == 0) && ok;
    free(buf);
    return ok;
}

static void slot_path(int slot, char *out, size_t cap) {
    snprintf(out, cap, "%s/slot_%d.pfrstate", s_states_dir, slot);
}

/* ---- configuration -------------------------------------------------------- */

void pc_savestate_set_game_region(void *base, size_t size, uintptr_t code_anchor) {
    s_game_data_ptr = base;
    s_game_data_size = size;
    s_code_anchor = code_anchor;
}

void pc_savestate_set_lang(const char *lang) {
    snprintf(s_lang, sizeof s_lang, "%s", (lang && *lang) ? lang : "en");
}

void pc_savestate_set_label_provider(PcSavestateLabelProvider fn) {
    s_label_provider = fn;
}

void pc_savestate_init(void) {
    s_auto_save_count = 0;
    s_load_on_boot_pending = false;
    s_load_on_boot_path[0] = '\0';
    s_req_save_slot = false;
    s_req_load_slot = false;
    s_req_screenshot = false;

    const char *dir = getenv("PFR_STATES_DIR");
    if (dir && *dir) {
        snprintf(s_states_dir, sizeof s_states_dir, "%s", dir);
    } else {
        snprintf(s_states_dir, sizeof s_states_dir, "states");
    }

    const char *save_env = getenv("PFR_SAVE_STATE");
    if (save_env && *save_env) {
        char *list = strdup(save_env);
        if (list) {
            char *saveptr = NULL;
            for (char *tok = strtok_r(list, ",", &saveptr); tok; tok = strtok_r(NULL, ",", &saveptr)) {
                while (*tok == ' ') tok++;
                char *colon = strchr(tok, ':');
                if (!colon || colon == tok || !colon[1]) {
                    pc_warn("PFR_SAVE_STATE: invalid entry '%s' (expected FRAME:path.pfrstate)", tok);
                    continue;
                }
                if (s_auto_save_count >= MAX_AUTO_SAVES) {
                    pc_warn("PFR_SAVE_STATE: max %d entries reached, ignoring '%s'", MAX_AUTO_SAVES, tok);
                    break;
                }
                char *endp = NULL;
                unsigned long long frame = strtoull(tok, &endp, 10);
                if (endp != colon) {
                    pc_warn("PFR_SAVE_STATE: invalid frame number in '%s'", tok);
                    continue;
                }
                AutoSaveEntry *e = &s_auto_saves[s_auto_save_count++];
                e->frame = (uint64_t)frame;
                e->done = false;
                snprintf(e->path, sizeof e->path, "%s", colon + 1);
                pc_log("savestate: scheduled auto-save at frame %llu -> %s",
                       (unsigned long long)e->frame, e->path);
            }
            free(list);
        }
    }

    const char *load_env = getenv("PFR_LOAD_STATE");
    if (load_env && *load_env) {
        snprintf(s_load_on_boot_path, sizeof s_load_on_boot_path, "%s", load_env);
        s_load_on_boot_pending = true;
        pc_log("savestate: scheduled startup load <- %s", s_load_on_boot_path);
    }
}

/* ---- save / load implementation ------------------------------------------ */

static uint64_t expected_payload_size(uint32_t game_data_size, uint32_t thumb_size) {
    return (uint64_t)game_data_size
         + (uint64_t)PC_EWRAM_SIZE
         + (uint64_t)PC_IWRAM_SIZE
         + (uint64_t)PC_IO_SIZE
         + (uint64_t)PC_PLTT_SIZE
         + (uint64_t)PC_VRAM_SIZE
         + (uint64_t)PC_OAM_SIZE
         + (uint64_t)PFR_STATE_FLASH_SIZE
         + (uint64_t)sizeof(PfrHalState)
         + (uint64_t)thumb_size;
}

bool pc_savestate_save_file(const char *path, const uint32_t *argb, const char *label,
                            char *err, size_t err_cap) {
    if (!path || !*path) {
        set_err(err, err_cap, "empty output path");
        return false;
    }
    if (!pc_hw_is_mapped(PC_EWRAM_BASE, PC_EWRAM_SIZE) ||
        !pc_hw_is_mapped(PC_IWRAM_BASE, PC_IWRAM_SIZE) ||
        !pc_hw_is_mapped(PC_IO_BASE,    PC_IO_SIZE)    ||
        !pc_hw_is_mapped(PC_PLTT_BASE,  PC_PLTT_SIZE)  ||
        !pc_hw_is_mapped(PC_VRAM_BASE,  PC_VRAM_SIZE)  ||
        !pc_hw_is_mapped(PC_OAM_BASE,   PC_OAM_SIZE)) {
        set_err(err, err_cap, "GBA memory map is not initialized");
        return false;
    }

    uint32_t thumb_size = argb ? PFR_STATE_BMP24_SIZE : 0u;
    uint64_t payload64 = expected_payload_size((uint32_t)s_game_data_size, thumb_size);
    if (payload64 > 0x10000000ull) {
        set_err(err, err_cap, "payload size overflow (%llu)", (unsigned long long)payload64);
        return false;
    }
    size_t payload_size = (size_t)payload64;
    uint8_t *payload = malloc(payload_size);
    if (!payload) {
        set_err(err, err_cap, "out of memory (%zu bytes)", payload_size);
        return false;
    }

    PfrHalState hal;
    memset(&hal, 0, sizeof hal);
    pc_dma_save_state(hal.dma);
    pc_timers_save_state(hal.timers);
    pc_gpu_save_state(&hal.gpu);
    pc_irq_save_state(&hal.irq);
    pc_audio_save_state(&hal.audio);

    const uint8_t *flash = pc_flash_data();

    uint8_t *p = payload;
    if (s_game_data_ptr && s_game_data_size > 0) {
        memcpy(p, s_game_data_ptr, s_game_data_size);
        p += s_game_data_size;
    }
    memcpy(p, (const void *)(uintptr_t)PC_EWRAM_BASE, PC_EWRAM_SIZE); p += PC_EWRAM_SIZE;
    memcpy(p, (const void *)(uintptr_t)PC_IWRAM_BASE, PC_IWRAM_SIZE); p += PC_IWRAM_SIZE;
    memcpy(p, (const void *)(uintptr_t)PC_IO_BASE,    PC_IO_SIZE);    p += PC_IO_SIZE;
    memcpy(p, (const void *)(uintptr_t)PC_PLTT_BASE,  PC_PLTT_SIZE);  p += PC_PLTT_SIZE;
    memcpy(p, (const void *)(uintptr_t)PC_VRAM_BASE,  PC_VRAM_SIZE);  p += PC_VRAM_SIZE;
    memcpy(p, (const void *)(uintptr_t)PC_OAM_BASE,   PC_OAM_SIZE);   p += PC_OAM_SIZE;
    memcpy(p, flash, PFR_STATE_FLASH_SIZE);                           p += PFR_STATE_FLASH_SIZE;
    memcpy(p, &hal, sizeof hal);                                      p += sizeof hal;
    if (argb) {
        encode_bmp24(p, argb);
        p += PFR_STATE_BMP24_SIZE;
    }

    PfrStateHeader hdr;
    memset(&hdr, 0, sizeof hdr);
    memcpy(hdr.magic, PFR_STATE_MAGIC, PFR_STATE_MAGIC_LEN);
    hdr.version        = PFR_STATE_VERSION;
    hdr.header_size    = (uint32_t)sizeof(PfrStateHeader);
    hdr.flags          = argb ? PFR_STATE_FLAG_THUMB : 0u;
    hdr.payload_crc32  = pc_savestate_crc32(payload, payload_size);
    hdr.payload_size   = (uint32_t)payload_size;
    hdr.timestamp_unix = (uint64_t)time(NULL);
    hdr.frame_count    = pc_frame_count();
    hdr.game_data_base = (uint64_t)(uintptr_t)s_game_data_ptr;
    hdr.code_anchor    = (uint64_t)s_code_anchor;
    hdr.game_data_size = (uint32_t)s_game_data_size;
    hdr.ewram_size     = PC_EWRAM_SIZE;
    hdr.iwram_size     = PC_IWRAM_SIZE;
    hdr.io_size        = PC_IO_SIZE;
    hdr.pltt_size      = PC_PLTT_SIZE;
    hdr.vram_size      = PC_VRAM_SIZE;
    hdr.oam_size       = PC_OAM_SIZE;
    hdr.flash_size     = PFR_STATE_FLASH_SIZE;
    hdr.hal_state_size = (uint32_t)sizeof(PfrHalState);
    hdr.thumb_size     = thumb_size;
    snprintf(hdr.lang, sizeof hdr.lang, "%s", s_lang);

    if (label && *label) {
        snprintf(hdr.label, sizeof hdr.label, "%s", label);
    } else if (s_label_provider) {
        s_label_provider(hdr.label, sizeof hdr.label);
    } else {
        snprintf(hdr.label, sizeof hdr.label, "Frame %llu", (unsigned long long)hdr.frame_count);
    }

    ensure_parent_dir(path);
    char tmp[1100];
    snprintf(tmp, sizeof tmp, "%s.tmp", path);
    FILE *f = fopen(tmp, "wb");
    if (!f) {
        set_err(err, err_cap, "cannot open '%s' for writing: %s", tmp, strerror(errno));
        free(payload);
        return false;
    }
    bool ok = (fwrite(&hdr, 1, sizeof hdr, f) == sizeof hdr)
           && (fwrite(payload, 1, payload_size, f) == payload_size);
    ok = (fclose(f) == 0) && ok;
    free(payload);
    if (!ok) {
        remove(tmp);
        set_err(err, err_cap, "short write to '%s'", tmp);
        return false;
    }
    remove(path);   /* rename() does not overwrite on Windows */
    if (rename(tmp, path) != 0) {
        remove(tmp);
        set_err(err, err_cap, "cannot rename '%s' to '%s': %s", tmp, path, strerror(errno));
        return false;
    }
    pc_log("savestate: saved %s (frame=%llu, %zu KiB, lang=%s, crc32=%08X)",
           path, (unsigned long long)hdr.frame_count, (sizeof hdr + payload_size) / 1024,
           hdr.lang, (unsigned)hdr.payload_crc32);
    return true;
}

bool pc_savestate_load_file(const char *path, char *err, size_t err_cap) {
    if (!path || !*path) {
        set_err(err, err_cap, "empty path");
        return false;
    }
    if (!pc_hw_is_mapped(PC_EWRAM_BASE, PC_EWRAM_SIZE) ||
        !pc_hw_is_mapped(PC_IWRAM_BASE, PC_IWRAM_SIZE) ||
        !pc_hw_is_mapped(PC_IO_BASE,    PC_IO_SIZE)    ||
        !pc_hw_is_mapped(PC_PLTT_BASE,  PC_PLTT_SIZE)  ||
        !pc_hw_is_mapped(PC_VRAM_BASE,  PC_VRAM_SIZE)  ||
        !pc_hw_is_mapped(PC_OAM_BASE,   PC_OAM_SIZE)) {
        set_err(err, err_cap, "GBA memory map is not initialized");
        return false;
    }

    FILE *f = fopen(path, "rb");
    if (!f) {
        set_err(err, err_cap, "cannot open '%s': %s", path, strerror(errno));
        return false;
    }
    PfrStateHeader hdr;
    if (fread(&hdr, 1, sizeof hdr, f) != sizeof hdr) {
        fclose(f);
        set_err(err, err_cap, "file too short for header");
        return false;
    }
    if (memcmp(hdr.magic, PFR_STATE_MAGIC, PFR_STATE_MAGIC_LEN) != 0) {
        fclose(f);
        set_err(err, err_cap, "invalid magic (not a .pfrstate file)");
        return false;
    }
    if (hdr.version != PFR_STATE_VERSION || hdr.header_size != sizeof(PfrStateHeader)) {
        fclose(f);
        set_err(err, err_cap, "unsupported version %u (header_size=%u)",
                (unsigned)hdr.version, (unsigned)hdr.header_size);
        return false;
    }
    if (hdr.game_data_size != (uint32_t)s_game_data_size ||
        hdr.game_data_base != (uint64_t)(uintptr_t)s_game_data_ptr ||
        hdr.code_anchor != (uint64_t)s_code_anchor) {
        fclose(f);
        set_err(err, err_cap,
                "build layout mismatch (state data=%u@0x%llX anchor=0x%llX vs current data=%zu@0x%llX anchor=0x%llX)",
                (unsigned)hdr.game_data_size, (unsigned long long)hdr.game_data_base,
                (unsigned long long)hdr.code_anchor, s_game_data_size,
                (unsigned long long)(uintptr_t)s_game_data_ptr, (unsigned long long)s_code_anchor);
        return false;
    }
    if (hdr.ewram_size != PC_EWRAM_SIZE ||
        hdr.iwram_size != PC_IWRAM_SIZE ||
        hdr.io_size    != PC_IO_SIZE    ||
        hdr.pltt_size  != PC_PLTT_SIZE  ||
        hdr.vram_size  != PC_VRAM_SIZE  ||
        hdr.oam_size   != PC_OAM_SIZE   ||
        hdr.flash_size != PFR_STATE_FLASH_SIZE ||
        hdr.hal_state_size != (uint32_t)sizeof(PfrHalState)) {
        fclose(f);
        set_err(err, err_cap, "GBA RAM/HAL section sizes do not match this binary");
        return false;
    }
    if (hdr.thumb_size != 0 && hdr.thumb_size != PFR_STATE_BMP24_SIZE) {
        fclose(f);
        set_err(err, err_cap, "unexpected thumbnail size (%u)", (unsigned)hdr.thumb_size);
        return false;
    }
    uint64_t want_payload = expected_payload_size(hdr.game_data_size, hdr.thumb_size);
    if ((uint64_t)hdr.payload_size != want_payload) {
        fclose(f);
        set_err(err, err_cap, "payload size mismatch (header=%u, expected=%llu)",
                (unsigned)hdr.payload_size, (unsigned long long)want_payload);
        return false;
    }

    uint8_t *payload = malloc(hdr.payload_size);
    if (!payload) {
        fclose(f);
        set_err(err, err_cap, "out of memory (%u bytes)", (unsigned)hdr.payload_size);
        return false;
    }
    size_t got = fread(payload, 1, hdr.payload_size, f);
    int extra = fgetc(f);
    fclose(f);
    if (got != hdr.payload_size || extra != EOF) {
        free(payload);
        set_err(err, err_cap, "file truncated or trailing garbage (read %zu/%u)",
                got, (unsigned)hdr.payload_size);
        return false;
    }

    uint32_t calc_crc = pc_savestate_crc32(payload, hdr.payload_size);
    if (calc_crc != hdr.payload_crc32) {
        free(payload);
        set_err(err, err_cap, "CRC-32 mismatch (expected %08X, got %08X)",
                (unsigned)hdr.payload_crc32, (unsigned)calc_crc);
        return false;
    }

    /* Validation succeeded: atomically commit everything into live state. */
    hdr.lang[sizeof hdr.lang - 1] = '\0';
    if (hdr.lang[0] && strcmp(hdr.lang, s_lang) != 0) {
        pc_warn("savestate: language differs (state='%s', active='%s')", hdr.lang, s_lang);
    }

    const uint8_t *p = payload;
    if (s_game_data_ptr && s_game_data_size > 0) {
        memcpy(s_game_data_ptr, p, s_game_data_size);
        p += s_game_data_size;
    }
    memcpy((void *)(uintptr_t)PC_EWRAM_BASE, p, PC_EWRAM_SIZE); p += PC_EWRAM_SIZE;
    memcpy((void *)(uintptr_t)PC_IWRAM_BASE, p, PC_IWRAM_SIZE); p += PC_IWRAM_SIZE;
    memcpy((void *)(uintptr_t)PC_IO_BASE,    p, PC_IO_SIZE);    p += PC_IO_SIZE;
    memcpy((void *)(uintptr_t)PC_PLTT_BASE,  p, PC_PLTT_SIZE);  p += PC_PLTT_SIZE;
    memcpy((void *)(uintptr_t)PC_VRAM_BASE,  p, PC_VRAM_SIZE);  p += PC_VRAM_SIZE;
    memcpy((void *)(uintptr_t)PC_OAM_BASE,   p, PC_OAM_SIZE);   p += PC_OAM_SIZE;
    pc_flash_load_state(p, PFR_STATE_FLASH_SIZE);               p += PFR_STATE_FLASH_SIZE;

    PfrHalState hal;
    memcpy(&hal, p, sizeof hal);
    pc_dma_load_state(hal.dma);
    pc_timers_load_state(hal.timers);
    pc_gpu_load_state(&hal.gpu);
    pc_irq_load_state(&hal.irq);
    pc_audio_load_state(&hal.audio);
    pc_audio_clear_queue();

    free(payload);

    pc_log("savestate: loaded %s (saved@frame=%llu, lang=%s, crc32=%08X)",
           path, (unsigned long long)hdr.frame_count, hdr.lang, (unsigned)hdr.payload_crc32);
    return true;
}

/* ---- interactive hotkeys ------------------------------------------------- */

int pc_savestate_active_slot(void) {
    return s_active_slot;
}

void pc_savestate_select_slot(int slot) {
    if (slot < PFR_STATE_MIN_SLOT) slot = PFR_STATE_MIN_SLOT;
    if (slot > PFR_STATE_MAX_SLOT) slot = PFR_STATE_MAX_SLOT;
    s_active_slot = slot;
    char msg[64];
    snprintf(msg, sizeof msg, "Slot %d selecionado", s_active_slot);
    pc_log("savestate: active slot -> %d", s_active_slot);
    pc_video_set_status(msg, STATUS_MS);
}

void pc_savestate_cycle_slot(int delta) {
    int count = PFR_STATE_MAX_SLOT - PFR_STATE_MIN_SLOT + 1;
    int offset = ((s_active_slot - PFR_STATE_MIN_SLOT) + delta) % count;
    if (offset < 0) offset += count;
    pc_savestate_select_slot(PFR_STATE_MIN_SLOT + offset);
}

void pc_savestate_request_save_slot(void) {
    s_req_save_slot = true;
}

void pc_savestate_request_load_slot(void) {
    s_req_load_slot = true;
}

void pc_savestate_request_screenshot(void) {
    s_req_screenshot = true;
}

/* ---- safe frame-boundary execution --------------------------------------- */

bool pc_savestate_has_pending_work(uint64_t frame) {
    if (s_load_on_boot_pending) {
        return true;
    }
    for (int i = 0; i < s_auto_save_count; i++) {
        if (!s_auto_saves[i].done && frame >= s_auto_saves[i].frame) {
            return true;
        }
    }
    return false;
}

void pc_savestate_on_frame_boundary(uint64_t frame, const uint32_t *argb) {
    /* 1. Startup PFR_LOAD_STATE (runs once on frame 1 after AgbMain init). */
    if (s_load_on_boot_pending) {
        s_load_on_boot_pending = false;
        char err[256] = "";
        if (!pc_savestate_load_file(s_load_on_boot_path, err, sizeof err)) {
            pc_fatal("savestate: failed to load PFR_LOAD_STATE='%s': %s", s_load_on_boot_path, err);
        }
        pc_video_set_status("Save State carregado!", STATUS_MS);
    }

    /* 2. Scheduled PFR_SAVE_STATE=FRAME:path.pfrstate entries. */
    for (int i = 0; i < s_auto_save_count; i++) {
        if (!s_auto_saves[i].done && frame >= s_auto_saves[i].frame) {
            s_auto_saves[i].done = true;
            char err[256] = "";
            if (!pc_savestate_save_file(s_auto_saves[i].path, argb, NULL, err, sizeof err)) {
                pc_warn("savestate: auto-save '%s' failed: %s", s_auto_saves[i].path, err);
            }
        }
    }

    /* 3. Interactive F5 save slot. */
    if (s_req_save_slot) {
        s_req_save_slot = false;
        char path[640], err[256] = "", msg[80];
        slot_path(s_active_slot, path, sizeof path);
        if (pc_savestate_save_file(path, argb, NULL, err, sizeof err)) {
            snprintf(msg, sizeof msg, "Slot %d salvo!", s_active_slot);
        } else {
            pc_warn("savestate: save slot %d failed: %s", s_active_slot, err);
            snprintf(msg, sizeof msg, "Erro ao salvar Slot %d!", s_active_slot);
        }
        pc_video_set_status(msg, STATUS_MS);
    }

    /* 4. Interactive F8 load slot. */
    if (s_req_load_slot) {
        s_req_load_slot = false;
        char path[640], err[256] = "", msg[80];
        slot_path(s_active_slot, path, sizeof path);
        FILE *probe = fopen(path, "rb");
        if (!probe) {
            pc_warn("savestate: slot %d is empty (%s)", s_active_slot, path);
            snprintf(msg, sizeof msg, "Slot %d vazio!", s_active_slot);
            pc_video_set_status(msg, STATUS_MS);
        } else {
            fclose(probe);
            if (pc_savestate_load_file(path, err, sizeof err)) {
                snprintf(msg, sizeof msg, "Slot %d carregado!", s_active_slot);
            } else {
                pc_warn("savestate: load slot %d failed: %s", s_active_slot, err);
                snprintf(msg, sizeof msg, "Slot %d invalido!", s_active_slot);
            }
            pc_video_set_status(msg, STATUS_MS);
        }
    }

    /* 5. Interactive F9 instant screenshot. */
    if (s_req_screenshot) {
        s_req_screenshot = false;
        time_t now = time(NULL);
        struct tm tm_buf;
#if defined(_WIN32)
        localtime_s(&tm_buf, &now);
#else
        localtime_r(&now, &tm_buf);
#endif
        char ts[32];
        strftime(ts, sizeof ts, "%Y%m%d_%H%M%S", &tm_buf);
        char path[256];
        snprintf(path, sizeof path, "screenshots/shot_%s_f%llu.bmp", ts, (unsigned long long)frame);
        if (pc_savestate_write_bmp24(path, argb)) {
            pc_log("screenshot: saved %s", path);
            pc_video_set_status("Screenshot salva!", STATUS_MS);
        } else {
            pc_warn("screenshot: failed to save %s", path);
            pc_video_set_status("Erro ao salvar screenshot!", STATUS_MS);
        }
    }
}
