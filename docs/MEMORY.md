# Memória Persistente do Projeto — Pokémon FireRed Rev 1 Nativo (PC + PT-BR)

> **Última atualização:** 2026-11-28 02:06 (-03:00)  
> **Workspace:** `c:\Users\Diogo\Desktop\native bro`  
> **Status Geral:** **GATES 0 A 8 CONCLUÍDOS** — `pokefirered.exe` nativo Windows x64 (`REVISION=1`, bilíngue `pt-br` padrão + `en`), 98,14% de cobertura PT-BR (0 erros/0 avisos), 8/8 cenários E2E PASS + 4/4 `ctest` PASS + pacote standalone `dist/Pokemon-FireRed-PTBR-PC/` validado em `PATH` limpo.

---

## 1. Identidade da ROM Original (Verificada no Gate 0 e Gate 7/T0)

| Campo | Valor Verificado |
|---|---|
| Arquivo | [Pokemon - FireRed Version (USA, Europe) (Rev 1).gba](file:///c:/Users/Diogo/Desktop/native%20bro/Pokemon%20-%20FireRed%20Version%20(USA,%20Europe)%20(Rev%201).gba) *(intocado)* |
| Tamanho | `16.777.216` bytes (16 MiB) |
| Título no Header | `POKEMON FIRE` (`0xA0..0xAB`) |
| Código do Jogo | `BPRE` (`0xAC..0xAF`) |
| Fabricante | `01` (Nintendo) |
| Revisão | `1.1` (`Rev 1`, byte `0xBC = 0x01`) |
| SHA-1 | `dd5945db9b930750cb39d00c84da8571feebf417` |
| MD5 | `51901a6e40661b3914aa333c802e24e8` |
| Correspondência `pret/pokefirered` | Exata com `firered_rev1.sha1` (`pokefirered_rev1.gba`) |

---

## 2. Inventário do Ambiente (Windows 11)

| Componente | Versão / Caminho Instalado | Observação |
|---|---|---|
| SO | Microsoft Windows 11 Home 10.0.26300 (64-bit) | Alvo nativo PE x64 |
| MSYS2 (MINGW64) | `C:\msys64\mingw64\bin` (instalado via `winget MSYS2.MSYS2`) | Apenas para build; zero DLLs MSYS2 em runtime |
| Clang / LLD | `clang 23.1.6` / `lld 23.1.6` (`mingw-w64-x86_64-clang`, `lld`) | Compilador C11 + linker PE sem ASLR (`0x10000000`) |
| GNU Binutils | GNU `as 2.47`, `objdump` (`mingw-w64-x86_64-binutils`) | Montador dos scripts de eventos/batalha/áudio `.s` |
| CMake / Ninja / Make | `cmake 4.5.1`, `ninja 1.13.2`, `make 4.4.1` | Build nativo e portável multi-OS |
| libpng / SDL2 | `libpng 1.6.59` (build tools); `SDL2 2.30.9` (FetchContent estático) | SDL2 linkado estaticamente no `pokefirered.exe` |
| Python | `3.12.10` (`C:\Users\Diogo\AppData\Local\Programs\Python\Python312\python.exe`) | `Pillow 13.0.0`, `numpy`, `requests`, `PyYAML` |
| Git | `Git.MinGit` | Clone base `Pokemon-PC/pokefirered-pc` commit `edcef87` |

---

## 3. Decisões Fechadas pelo Usuário (`/grill-me`)

| # | Tópico | Decisão Aprovada |
|---|---|---|
| D1 | **Arquitetura Base** | Código-fonte C portável + SDL2 (`pret/pokefirered` + camada nativa `Pokemon-PC/pokefirered-pc`, configurado para `REVISION=1`). Gera `pokefirered.exe` nativo sem emulador/BIOS e mantém portabilidade para compilar em outros sistemas depois. |
| D2 | **Fidelidade & Recursos PC** | 100% fiel ao FireRed Rev 1 original (**vanilla**) + recursos nativos de PC (escala de janela/tela cheia, teclado e controle remapeáveis, controle de volume, `firered.sav` 128 KiB compatível com GBA e opção de idioma `pt-br` / `en`). |
| D3 | **Padrão de Tradução PT-BR** | **Padrão oficial brasileiro (anime/TCG BR)**: diálogos, menus, UI, Pokédex, itens, golpes, habilidades e locais em PT-BR com acentuação completa (`ã, õ, Ã, Õ, ç, á, é, í, ó, ú, â, ê, ô, à`), mantendo os nomes originais dos Pokémon (`Pikachu`, `Charmander`, etc.). |
| D4 | **Toolchain Windows** | Instalar toolchain nativa no Windows via Winget/MSYS2 (`CMake`, `Ninja`, `Clang/llvm-mingw`, GNU `binutils`). |
| D5 | **Cobertura de Testes** | **Suíte Completa E2E + Auditoria PT-BR**: exit codes/crash/hang, áudio WAV não-silencioso, screenshots em todos os marcos (boot → título → Prof. Carvalho → quarto → Pallet → Lab → batalha → menus → SALVAR → fechar → reabrir `.exe` → CONTINUAR validando save/RAM), linter PT-BR (largura em pixels, glifos, códigos de controle) e folha visual de screenshots, em PT-BR e EN. |
| D6 | **Automação (`/automation`)** | **Sob demanda via scripts locais** (`python native-firered/tools/ptbr/run_all.py` executa prova de fonte → auditoria PT-BR → pacote PT-BR → build → empacotamento `dist/` → suíte E2E → atualização de `docs/MEMORY.md`), sem cron recorrente. |

---

## 4. Decisões Arquiteturais e Referências Implementadas

- **Repositório base:** `native-firered/` (`Pokemon-PC/pokefirered-pc` branch `pc-port`, commit `edcef87`, baseado em `pret/pokefirered`). Zero alterações na lógica vanilla de gameplay; modificações restritas a `CMakeLists.txt`, `cmake/PfrGame.cmake`, `charmap.txt`, `graphics/fonts/latin_*.png`, `src/platform_pc/`, `localization/` e `tools/ptbr/`.
- **Build Rev 1 + PE Seguro:** `PFR_REVISION=1` propagado para `PFR_CPP_FLAGS` e `PFR_AS_DEFSYMS`. Executável linkado com `ImageBase = 0x10000000` e `DllCharacteristics = 0x8100` (ASLR/HEVA desabilitados para ponteiros 32-bit de script GBA) e **zero DLLs não-Windows** (somente `ADVAPI32`, `GDI32`, `IMM32`, `KERNEL32`, `msvcrt`, `ole32`, `OLEAUT32`, `SETUPAPI`, `SHELL32`, `USER32`, `VERSION`, `WINMM`).
- **Fontes PT-BR (`0x40..0x43`):** Adicionados `'ã' = 40`, `'õ' = 41`, `'Ã' = 42`, `'Õ' = 43` em `charmap.txt` e desenhados nos 4 arquivos `graphics/fonts/latin_{normal,male,female,small}.png` copiando o til exato da Nintendo de `ñ`/`Ñ` sobre `a/o/A/O` (`tools/ptbr/patch_fonts.py`, backups em `tools/ptbr/orig_fonts/`). As tabelas de largura em `src/text.c` já possuíam largura `6` (normal/male/female) e `5` (small) em `0x40..0x43`.
- **Motor Bilíngue Embutido (`pt-br` padrão + `en` preservado):**
  - Pré-processamento (`pp_c.py`, `pp_s.py`, `lang_build.py`) calcula tamanho máximo `max(len_EN, len_PTBR)` em cada símbolo C/ASM (incluindo `ALIGNED(4)` em escopo de arquivo) para zero buffer overflow.
  - `tools/ptbr/build_ptbr_pack.py` gera `src/platform_pc/lang/ptbr_bpre.tsv` e `ptbr_data_gen.c` (blob de 467.519 bytes + 7 tabelas fixas / 1.400 entradas embutidas na seção `.rdata$pfrptbr1` / `__DATA,__pfrptbr` / `pfr_ptbr`).
  - Seleção em runtime (`lang_pc.c` + `config_pc.c`): `--lang` > `PFR_LANG` > `config.ini` (padrão `pt-br`). Modo `en` não aplica patch, preservando 100% do texto inglês original.
- **Composição da Tradução PT-BR:**
  - **463** strings Tier 1 traduzidas e revisadas manualmente (`generate_tier1_strings.py`: 109 nomes de mapas, 25 naturezas, 78 descrições de habilidades em 1 linha, guia de controles, introdução Pikachu, discurso Prof. Carvalho, Pallet/Casa/Casa do Rival/Lab. Carvalho, menus principais/START/Mochila/Equipe/Resumo/Cartão/Opções/Salvar/Quest Log, UI e mensagens centrais de batalha, 8 insígnias de Kanto).
  - **7.825** strings Tier 2 traduzidas em lote com trava de glossário oficial BR, trava de placeholders (`{PLAYER}`, `{STR_VAR_*}`, `{DYNAMIC ...}`, etc.), trava de nomes oficiais de Pokémon e quebra automática por largura real em pixels (`translate_all_strings.py`).
  - **1.400** entradas traduzidas em 7 tabelas fixas (`gTypeNames`: 18, `gAbilityNames`: 78, `gTrainerClassNames`: 107, `gMoveNames`: 355, `gItems`: 375, `gPokedexEntries.categoryName`: 387, `gTrainers`: 80; `gSpeciesNames` mantido oficial em inglês).

---

## 5. Painel de Status dos Gates

| Gate | Descrição | Status | Evidência / Observação |
|---|---|---|---|
| Gate 0 | Auditoria ROM & Ambiente | **CONCLUÍDO** | ROM intocada, SHA-1 `dd5945db9b930750cb39d00c84da8571feebf417` (16.777.216 B); pastas `docs/`, `test-artifacts/`, `dist/` criadas |
| Gate 1 | Instalação Toolchain Windows | **CONCLUÍDO** | MSYS2 MINGW64: Clang 23.1.6, LLD 23.1.6, GNU `as` 2.47, CMake 4.5.1, Ninja 1.13.2, Make 4.4.1, libpng 1.6.59 |
| Gate 2 | Clone + `REVISION=1` + Build `.exe` EN | **CONCLUÍDO** | 51/51 build tools, 8.500 assets gerados, SDL2 2.30.9 estático, `pokefirered.exe` PE x64 sem ASLR e zero DLLs externas |
| Gate 3 | Smoke/E2E Baseline EN | **CONCLUÍDO** | `ctest` 4/4 (100%) PASS em 40,76s (`game_smoke`, `game_world`, `game_save`, `hal_autotest` 60/60); 22 BMPs arquivados em `test-artifacts/baseline-en/` |
| Gate 4 | Fontes Bitmap & Charmap PT-BR (`ã/õ/Ã/Õ`) | **CONCLUÍDO** | Slots `0x40..0x43` em `charmap.txt` e 4 fontes `latin_*.png`; prova visual verificada em `test-artifacts/font_glyph_proof.png` |
| Gate 5 | Motor Bilíngue + Tradução Completa PT-BR | **CONCLUÍDO** | 8.288/8.445 strings ativas (**98,14%**) + 1.400 entradas em 7 tabelas fixas; `pt-br` padrão + `en` íntegro |
| Gate 6 | Auditoria Estática PT-BR (`audit_ptbr.py`) | **CONCLUÍDO** | **PASS**: 0 hard errors, 0 soft warnings (0 pixel warnings); tildes usados: `ã=2358, õ=119, Ã=353, Õ=29` |
| Gate 7 | Suíte E2E Completa (PT-BR + EN + Save/Reload) | **CONCLUÍDO** | **8/8 PASS** em `test-artifacts/run-20261128-020020/` + `ctest` **4/4 PASS** (41,40s); WAV 48kHz RMS 2728; Save 128 KiB 14/14 checksums + `PFR_PEEK` RAM idêntico; folha visual 20 telas conferida |
| Gate 8 | Empacotamento `dist/` & Teste Isolado | **CONCLUÍDO** | `dist/Pokemon-FireRed-PTBR-PC/` (17,42 MiB stripped + `config.ini` + `LEIA-ME.txt`) validado em `PATH` puro do Windows (headless + janela SDL2 + save/reload + `--lang en`) |

---

## 6. Histórico de Execuções de Teste e Bugs (Log Vivo)

| Data/Hora | Versão/Commit | Modo | Exit Code | Testes Passados | Problemas Encontrados & Correções |
|---|---|---|---|---|---|
| 2026-11-28 01:28 | `edcef87` (Rev 1 EN) | Baseline `ctest` (EN) | `0` | **4/4 PASS** (40,76s) | Bug 1: espaço no caminho (`native bro`) quebrou `-iquote` no `CMakeLists.txt:92` → corrigido com aspas internas `"SHELL:-iquote \"...\""`. |
| 2026-11-28 01:46 | `edcef87` (Rev 1 + PT-BR) | Auditoria `audit_ptbr.py` | `0` | **PASS** (0 err / 0 warn) | Bugs 2–5: regex multi-decl em `src/data/items.h` (183→308 itens); argumento 2-byte `{DYNAMIC 0xNN}` e colisão `SE_SHOP`/`{A_BUTTON}` em `gba_text.py`; 187 avisos de pixel em descrições de itens/habilidades → resolvidos (0 avisos) com wrapping restrito + 78 descrições Tier 1 em 1 linha. |
| 2026-11-28 01:55 | `edcef87` (Rev 1 + PT-BR) | QA E2E (`run_all.py` dev) | `0` | **8/8 PASS** | Bugs 6–9: `lang_build.py` ignorava ~205 strings `ALIGNED(4)` (`[A]NEXT` ficou em EN; 8.083→8.288 aplicadas); `shutil.which("cmake")` no Windows; calibração de inputs QA em T2 (Controls Guide sem save), T4B (`RIGHT` x=12 para Lab `map=4.3`) e T5 (duplo `B` saindo do Resumo); polimento visual na folha (`EMBLEMAS`→`INSÍGNIAS`, margens Carvalho/Controles/Quest Log, `no Lv 5.`). |
| 2026-11-28 02:03 | `edcef87` (Rev 1 + PT-BR) | `ctest` oficial + `dist/` isolado | `0` | **4/4 ctest** (41,40s) + **`dist/` save/EN OK** | Validado `ctest` sem regressões e pacote `dist/` sob `PATH=C:\Windows\System32;C:\Windows` (headless, janela SDL2, `--lang en`, save 128 KiB + cold reload em `map=3.0 pos=6,8`). |
| 2026-11-28 02:06 | `edcef87` (Rev 1 + PT-BR) | `run_all.py` (PT-BR + EN + dist) | `0` | **8/8 PASS** | Run `run-20261128-020020`: PT-BR 98.14% (0 err/0 warn), `dist/` + janela SDL2 + Save/RAM OK. |
<!-- RUN_LOG_END -->

---

## 7. Backlog / Ideias Futuras (Pós-V1)

- Tradução de gráficos rasterizados de interface/tela título (ex.: `PRESS START`, aba `ITEMS` da Mochila, cabeçalhos `TRAINER CARD` / `BADGES`, etiquetas rasterizadas da tela Resumo `No/NAME/TYPE/OT/IDNo/ITEM/TRAINER MEMO` e sprites de ícones de tipo como `FIRE`).
- Revisão humana progressiva das 7.825 strings Tier 2 (diálogos secundários de mid/late-game e Ilhas Sevii, atualmente traduzidas em lote com glossário/placeholders travados e 0 erros na auditoria estática).
- Estender o roteiro E2E para percorrer também a escolha do inicial sobre a mesa + batalha contra o Rival dentro do Lab. Carvalho (atualmente a suíte valida chegada natural ao Lab `map=4.3` e combate completo via batalha selvagem `Charmander Lv5 vs Rattata Lv3`).
- Testar build nativo em Linux e macOS (o CMake + seção PT-BR `__DATA,__pfrptbr` / `pfr_ptbr` já está pronto no código, mas ainda não compilado fora do Windows) e validar gamepad físico USB/Bluetooth + remapeamento de teclas.
- Opção futura de fast-forward ou filtros CRT/pixel-art configuráveis no `config.ini`.
