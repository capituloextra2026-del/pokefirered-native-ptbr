# Pokémon FireRed (Rev 1) — Port PC Nativo (C11/SDL2) + Tradução PT-BR

Port nativo de **Pokémon FireRed Version (Rev 1 / `BPRE` v1.1)** compilado diretamente para Windows x64 (`pokefirered.exe`) a partir da descompilação em C (`pret/pokefirered` + camada PC `Pokemon-PC/pokefirered-pc`), **sem emulador e sem exigir `gba_bios.bin`**, com **tradução completa para Português do Brasil (PT-BR)**, fontes bitmap acentuadas (`ã, õ, Ã, Õ, ç, Ç, á, é, í, ó, ú, â, ê, ô, à`) e **suíte de testes automatizados ponta a ponta (E2E)**.

> **Aviso Legal:** Projeto de engenharia reversa / localização de fãs sem fins lucrativos. **Nenhuma ROM comercial (`.gba`) ou BIOS é distribuída neste repositório.**

---

## Destaques

- **100% Nativo (`pokefirered.exe`, 17,4 MiB stripped):** Zero emulador, zero DLLs externas (somente DLLs padrão do Windows; SDL2 linkado estaticamente).
- **Portável (C11 + CMake + Ninja + SDL2):** Compila para Windows x64 e estruturado para Linux/macOS e futuros alvos.
- **Fidelidade Vanilla Rev 1 (`REVISION=1`):** Gameplay, fórmulas, encontros e save `firered.sav` (128 KiB Flash) 100% compatíveis com o cartucho original.
- **Bilíngue Nativo (`pt-br` padrão + `en` preservado):**
  - **8.288 / 8.445 strings ativas traduzidas (98,14%)** + **1.400 entradas** em 7 tabelas fixas (golpes, itens, habilidades, tipos, classes de treinador, categorias da Pokédex e treinadores) no padrão oficial brasileiro (anime/TCG BR).
  - Troca instantânea entre PT-BR e EN via `config.ini`, `--lang pt-br|en` ou `PFR_LANG=pt-br|en`.
- **Glifos PT-BR Nativos:** `ã` (`0x40`), `õ` (`0x41`), `Ã` (`0x42`), `Õ` (`0x43`) desenhados pixel-a-pixel com sombra 2bpp GBA nas fontes Latin (`graphics/fonts/latin_*.png`).
- **QA Automatizado E2E (`tools/ptbr/run_all.py`):** Valida auditoria estática PT-BR (**0 erros / 0 avisos de largura**), HAL (`60/60`), áudio WAV 48 kHz, gameplay completo até Pallet/Laboratório/Batalha, ciclo real de **SALVAR → fechar processo → reabrir `.exe` → CONTINUAR** validando `firered.sav` + RAM (`PFR_PEEK`), regressão EN, janela SDL2 real e pacote isolado `dist/`.

### Prova Visual — Fontes PT-BR e 20 Telas da Suíte E2E

![Prova de Glifos PT-BR](docs/font_glyph_proof.png)

![Folha de Contato E2E (20 Telas)](docs/contact_sheet.png)

---

## Como Jogar (Download Rápido)

Baixe o pacote pronto na aba **Releases** (`Pokemon-FireRed-PTBR-PC-v1.0.0.zip`), extraia em qualquer pasta e execute **`pokefirered.exe`**.

| Botão GBA | Teclado Padrão (`config.ini`) |
|---|---|
| A / B | `X` / `Z` |
| Start / Select | `Enter` / `Backspace` |
| Direcional | Setas |
| L / R | `A` / `S` |
| Tela Cheia | `F11` ou `Alt+Enter` |

*(Suporte automático a controles/gamepads SDL2; idioma, escala, volume e teclas configuráveis em `config.ini`.)*

---

## Como Compilar do Zero (Windows 11 — MSYS2 MINGW64)

Pré-requisitos no MSYS2 (`C:\msys64\mingw64\bin`): `mingw-w64-x86_64-clang`, `lld`, `binutils`, `cmake`, `ninja`, `make`, `libpng` + Python 3.12 (`Pillow`).

```powershell
# 1. Compilar ferramentas da decomp (preproc, gbagfx, mapjson...)
cmake -S src/platform_pc/tools -B build-tools -G Ninja -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
cmake --build build-tools

# 2. Gerar assets gráficos/mapas/áudio
python src/platform_pc/scripts/gen_assets.py -j 16

# 3. Gerar pacote PT-BR + compilar pokefirered.exe (Rev 1)
python tools/ptbr/build_ptbr_pack.py
cmake -B build-pc -G Ninja -DCMAKE_C_COMPILER=clang -DPFR_REVISION=1
cmake --build build-pc

# 4. Rodar esteira completa (Auditoria PT-BR + Build + E2E + Save/Reload + dist/)
python tools/ptbr/run_all.py
```

---

## Documentação e Governança

- [Protocolo Mestre de Gates e QA](docs/PROTOCOL.md)
- [Memória Persistente do Projeto](docs/MEMORY.md)
- [Último Relatório E2E (`report.md`)](docs/QA_REPORT.md)
- [Guia Técnico do Port PC Original](README_PC.md)
