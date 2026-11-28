# Relatório QA Automatizado E2E — Pokémon FireRed Rev 1 (PT-BR + EN)

- **Data/Hora:** `20261128-020058`
- **Status Geral:** **APROVADO (PASS)**
- **Executável testado:** `C:\Users\Diogo\Desktop\native bro\native-firered\build-pc\pokefirered.exe`
- **Contact Sheet:** `C:\Users\Diogo\Desktop\native bro\test-artifacts\run-20261128-020020\contact_sheet.png`

| Cenário | Status | Resumo |
|---|---|---|
| `T0_rom_integrity` | **PASS** | SHA-1=dd5945db9b93... (16,777,216 bytes) |
| `T1_hal_autotest` | **PASS** | 60 checks, 0 failures |
| `T2_ptbr_boot_audio_intro` | **PASS** | rc=0, 8288 PT-BR strings, WAV RMS=2728.0, title held 95% |
| `T3_T4_ptbr_world_lab_battle` | **PASS** | Bedroom->1F->Pallet->Lab(4.3=True) + Wild Battle->Back OK |
| `T5_ptbr_menus_save_reload_ram` | **PASS** | Saved@['map=3.0', 'pos=6,8'] -> 128KiB Flash OK (1 valid bank) -> Cold Reload@['map=3.0', 'pos=6,8'] + RAM match=True |
| `T6_en_regression_and_bilingual_diff` | **PASS** | EN smoke/world/save 3/3 OK, pixel diff PT-BR vs EN: {'controls': 3.78, 'oak': 2.88} |
| `T7_real_sdl2_window` | **PASS** | Real SDL2 window 180 frames -> rc=0 in 3.85s |
| `T8_dist_isolated_clean_path` | **PASS** | Clean Windows PATH (no MSYS2): headless rc=0, window rc=0, PT-BR default OK |
