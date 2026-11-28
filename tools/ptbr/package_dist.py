#!/usr/bin/env python3
"""Gate 8: Package the portable standalone Windows release under:
    dist/Pokemon-FireRed-PTBR-PC/
      - pokefirered.exe  (native x64 PE, SDL2 + PT-BR/EN statically embedded, zero external DLLs)
      - config.ini       (commented in PT-BR, language = pt-br default)
      - LEIA-ME.txt      (complete PT-BR guide: controls, language switch, save format, cross-platform build)

Never copies saves (.sav), ROMs (.gba), logs, or temp files.
"""
import argparse
import datetime
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORKSPACE = os.path.abspath(os.path.join(ROOT, ".."))
DEFAULT_BUILD = os.path.join(ROOT, "build-pc")
DEFAULT_DIST = os.path.join(WORKSPACE, "dist", "Pokemon-FireRed-PTBR-PC")

DEFAULT_CONFIG_INI = """\
; Pokemon FireRed (PC Nativo - Rev 1) - configuracao
; Nomes de teclas seguem o padrao SDL: X, Z, Return, Backspace, Left Shift, Space, Up...
; Varias teclas para o mesmo botao: separe por virgula (ex.: A = X, Space).

[game]
language = pt-br   ; pt-br (padrao embutido) | en (ingles original) | fr (ROM francesa opcional)
rom =              ; arquivo ROM opcional (nao e necessario para jogar)
rom_dir =          ; pasta opcional para buscar ROMs

[video]
scale = 3          ; tamanho da janela: 240x160 multiplicado por este valor
fullscreen = 0     ; 1 = iniciar em tela cheia (F11 ou Alt+Enter alterna)

[audio]
mute = 0           ; 1 = sem som
volume = 100       ; 0..100

[keys]
A = X
B = Z
Start = Return
Select = Backspace
Up = Up
Down = Down
Left = Left
Right = Right
L = A
R = S
"""

LEIA_ME_TXT = """\
========================================================================
  POKÉMON FIRERED (REV 1) — VERSÃO NATIVA PARA PC (PT-BR / EN)
========================================================================

Este pacote contém `pokefirered.exe`, um executável NATIVO de Windows
x64 compilado diretamente em C11 + SDL2 a partir do código-fonte
portável (`pret/pokefirered` + `Pokemon-PC/pokefirered-pc`, REVISION=1).

- ZERO emulador GBA
- ZERO exigência de BIOS (`gba_bios.bin`)
- ZERO DLLs externas (SDL2 e dados PT-BR/EN embutidos no `.exe`)
- 100% fiel ao Pokémon FireRed USA/Europe Rev 1 (BPRE v1.1)
- Tradução completa em Português do Brasil (padrão oficial anime/TCG BR)
  com acentuação completa (ã, õ, Ã, Õ, ç, Ç, á, é, í, ó, ú, â, ê, ô, à)

------------------------------------------------------------------------
1. COMO JOGAR
------------------------------------------------------------------------
Basta dar duplo clique em `pokefirered.exe`.

Controles padrão no teclado (também aceita controles/gamepads via SDL2):
  Botão A       -> X
  Botão B       -> Z
  START         -> Enter (Return)
  SELECT        -> Backspace
  Direcionais   -> Setas do teclado
  L / R         -> A / S (abrem o sistema de Ajuda do jogo)
  Tela Cheia    -> F11 ou Alt + Enter

Todas as teclas, escala da janela, tela cheia, volume e idioma podem ser
ajustados no arquivo `config.ini` ao lado do executável.

------------------------------------------------------------------------
2. TROCAR IDIOMA (PT-BR <-> INGLÊS)
------------------------------------------------------------------------
- Em `config.ini`, altere `[game] language = pt-br` ou `language = en`.
- Ou execute via linha de comando:
    pokefirered.exe --lang pt-br
    pokefirered.exe --lang en
- Ou defina a variável de ambiente `PFR_LANG=pt-br` / `PFR_LANG=en`.

------------------------------------------------------------------------
3. SAVE DO JOGO (`firered.sav`)
------------------------------------------------------------------------
Ao salvar dentro do menu do jogo (START -> SALVAR), o arquivo
`firered.sav` (exatamente 128 KiB / 131.072 bytes, formato Flash 1M
idêntico ao cartucho GBA original) é salvo automaticamente na pasta
atual. Você pode inclusive fazer backup ou usar esse `.sav` em hardware
real/flashcart GBA.

------------------------------------------------------------------------
4. PORTABILIDADE E RECOMPILAÇÃO (WINDOWS / LINUX / macOS)
------------------------------------------------------------------------
O código-fonte portável está em `native-firered/` usando CMake + Ninja +
Clang + SDL2:
  1. Compilar ferramentas:
       cmake -S src/platform_pc/tools -B build-tools -G Ninja
       cmake --build build-tools
  2. Gerar assets:
       python src/platform_pc/scripts/gen_assets.py
  3. Compilar executável nativo (Rev 1 + PT-BR/EN):
       cmake -B build-pc -G Ninja -DCMAKE_C_COMPILER=clang -DPFR_REVISION=1
       cmake --build build-pc
  4. Rodar toda a auditoria + build + suíte automatizada E2E em 1 comando:
       python native-firered/tools/ptbr/run_all.py

Gerado em: {build_date} | Commit base: {commit}
"""


def find_strip():
    for cand in ("llvm-strip", "strip", r"C:\msys64\mingw64\bin\llvm-strip.exe", r"C:\msys64\mingw64\bin\strip.exe"):
        p = shutil.which(cand) if not os.path.isabs(cand) else (cand if os.path.exists(cand) else None)
        if p:
            return p
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-dir", default=DEFAULT_BUILD)
    ap.add_argument("--dist-dir", default=DEFAULT_DIST)
    a = ap.parse_args()

    src_exe = os.path.join(os.path.abspath(a.build_dir), "pokefirered.exe")
    if not os.path.exists(src_exe):
        sys.exit(f"Built executable not found: {src_exe}")

    dist_dir = os.path.abspath(a.dist_dir)
    os.makedirs(dist_dir, exist_ok=True)
    # Clean any stale test artifacts from dist_dir (never ship .sav/.log/.bmp)
    for fn in os.listdir(dist_dir):
        if fn.lower().endswith((".sav", ".bin", ".log", ".bmp", ".wav", ".tmp")):
            os.remove(os.path.join(dist_dir, fn))

    dst_exe = os.path.join(dist_dir, "pokefirered.exe")
    strip_exe = find_strip()
    if strip_exe:
        subprocess.run([strip_exe, "--strip-debug", "-o", dst_exe, src_exe], check=True)
    else:
        shutil.copy2(src_exe, dst_exe)

    with open(os.path.join(dist_dir, "config.ini"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(DEFAULT_CONFIG_INI)

    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip() or "unknown"

    with open(os.path.join(dist_dir, "LEIA-ME.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(LEIA_ME_TXT.format(build_date=datetime.date.today().isoformat(), commit=commit))

    # Verify zero forbidden files in dist_dir
    for fn in os.listdir(dist_dir):
        if fn.lower().endswith((".gba", ".sav", ".log", ".bmp", ".wav")):
            sys.exit(f"Refusing to leave forbidden file in dist: {fn}")

    sz_mb = os.path.getsize(dst_exe) / (1024 * 1024)
    print(f"Packaged standalone release -> {dist_dir}")
    print(f"  pokefirered.exe: {sz_mb:.2f} MiB (stripped={bool(strip_exe)})")
    print(f"  config.ini + LEIA-ME.txt ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
