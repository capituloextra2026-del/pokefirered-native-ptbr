/*
 * savestate_pc.h - deterministic native Save State engine for pokefirered PC.
 *
 * Captures and restores the full machine state ONLY at the safe top-level
 * frame boundary (end of pc_wait_vblank() in AgbMain's main loop), never
 * mid-function or inside an IRQ handler.
 *
 * File format: PFRSTATE v1 (176-byte fixed little-endian header + payload):
 *   1. GAME_DATA_BEGIN..GAME_DATA_END (all writable game globals/statics)
 *   2. GBA RAMs: EWRAM (1 MiB, incl. gHeap), IWRAM (32 KiB), IO (1 KiB),
 *      PLTT (1 KiB), VRAM (96 KiB), OAM (1 KiB)
 *   3. Cartridge Flash 128 KiB (in-memory image from flash_pc.c)
 *   4. HAL shadow state (DMA[4], Timers[4], GPU affine, IRQ scanline, Audio PSG)
 *   5. Embedded 240x160 24-bit BMP thumbnail (115,254 bytes)
 * All payload bytes are protected by an IEEE 802.3 CRC-32 checksum.
 *
 * Environment hooks:
 *   PFR_SAVE_STATE=FRAME:path.pfrstate[,...]   auto-save at FRAME
 *   PFR_LOAD_STATE=path.pfrstate               auto-load at startup (frame 1)
 *   PFR_STATES_DIR=dir                         directory for F5/F8 slots (default "states")
 */
#ifndef PFR_SAVESTATE_PC_H
#define PFR_SAVESTATE_PC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "pc_hal.h"

#ifdef __cplusplus
extern "C" {
#endif

#define PFR_STATE_MAGIC       "PFRSTATE"
#define PFR_STATE_MAGIC_LEN   8
#define PFR_STATE_VERSION     1u
#define PFR_STATE_FLAG_THUMB  (1u << 0)
#define PFR_STATE_MIN_SLOT    1
#define PFR_STATE_MAX_SLOT    9
#define PFR_STATE_FLASH_SIZE  0x20000u
#define PFR_STATE_BMP24_SIZE  (54u + 240u * 160u * 3u)

typedef struct {
    char     magic[8];          /* 0x00: "PFRSTATE" */
    uint32_t version;           /* 0x08: 1 */
    uint32_t header_size;       /* 0x0C: 176 */
    uint32_t flags;             /* 0x10: bit 0 = embedded 24-bit BMP thumbnail */
    uint32_t payload_crc32;     /* 0x14: IEEE 802.3 CRC-32 of payload */
    uint32_t payload_size;      /* 0x18: total bytes following header */
    uint32_t reserved0;         /* 0x1C: 0 */
    uint64_t timestamp_unix;    /* 0x20: UTC Unix epoch seconds */
    uint64_t frame_count;       /* 0x28: pc_frame_count() at save time */
    uint64_t game_data_base;    /* 0x30: (uintptr_t)GAME_DATA_BEGIN */
    uint64_t code_anchor;       /* 0x38: (uintptr_t)&AgbMain (build fingerprint) */
    uint32_t game_data_size;    /* 0x40: GAME_DATA_END - GAME_DATA_BEGIN */
    uint32_t ewram_size;        /* 0x44: PC_EWRAM_SIZE */
    uint32_t iwram_size;        /* 0x48: PC_IWRAM_SIZE */
    uint32_t io_size;           /* 0x4C: PC_IO_SIZE */
    uint32_t pltt_size;         /* 0x50: PC_PLTT_SIZE */
    uint32_t vram_size;         /* 0x54: PC_VRAM_SIZE */
    uint32_t oam_size;          /* 0x58: PC_OAM_SIZE */
    uint32_t flash_size;        /* 0x5C: 128 KiB (0x20000) */
    uint32_t hal_state_size;    /* 0x60: sizeof(PfrHalState) */
    uint32_t thumb_size;        /* 0x64: BMP thumbnail size (115254) or 0 */
    char     lang[8];           /* 0x68: "pt-br", "en", "fr" */
    char     label[64];         /* 0x70: UTF-8 slot / location description */
} PfrStateHeader;

typedef struct {
    PcDmaChannelState dma[4];
    PcTimerState      timers[4];
    PcGpuState        gpu;
    PcIrqState        irq;
    PcAudioState      audio;
} PfrHalState;

typedef void (*PcSavestateLabelProvider)(char *buf, size_t cap);

/* Setup (called from main_pc.c / tests). */
void pc_savestate_init(void);
void pc_savestate_set_game_region(void *base, size_t size, uintptr_t code_anchor);
void pc_savestate_set_lang(const char *lang);
void pc_savestate_set_label_provider(PcSavestateLabelProvider fn);

/* Safe frame-boundary driver (invoked at end of pc_wait_vblank()). */
void pc_savestate_on_frame_boundary(uint64_t frame, const uint32_t *argb);
bool pc_savestate_has_pending_work(uint64_t frame);

/* Interactive hotkey API (called from video_pc.c SDL event loop). */
int  pc_savestate_active_slot(void);
void pc_savestate_select_slot(int slot);
void pc_savestate_cycle_slot(int delta);
void pc_savestate_request_save_slot(void);
void pc_savestate_request_load_slot(void);
void pc_savestate_request_screenshot(void);

/* Low-level file API (also used by HAL unit tests). */
uint32_t pc_savestate_crc32(const uint8_t *data, size_t len);
bool     pc_savestate_write_bmp24(const char *path, const uint32_t *argb);
bool     pc_savestate_save_file(const char *path, const uint32_t *argb, const char *label,
                                char *err, size_t err_cap);
bool     pc_savestate_load_file(const char *path, char *err, size_t err_cap);

#ifdef __cplusplus
}
#endif

#endif /* PFR_SAVESTATE_PC_H */
