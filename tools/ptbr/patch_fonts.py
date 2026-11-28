#!/usr/bin/env python3
"""Gate 4: Patch Latin font PNG sheets with PT-BR tilde glyphs (ã, õ, Ã, Õ)
at slots 0x40..0x43 and generate a visual proof PNG (font_glyph_proof.png).

Uses Nintendo's exact tilde pixel-art from ñ (0x29) / Ñ (0x14) composited
onto a (0xD5), o (0xE3), A (0xBB), O (0xC9) in all 4 Latin font sheets:
  - graphics/fonts/latin_normal.png (16x16 cells, 16 cols x 32 rows)
  - graphics/fonts/latin_male.png   (16x16 cells, 16 cols x 32 rows)
  - graphics/fonts/latin_female.png (16x16 cells, 16 cols x 32 rows)
  - graphics/fonts/latin_small.png  (8x16 cells,  32 cols x 16 rows)

Slot mapping (matches charmap.txt):
  0x40 = 'ã'   (width 6 normal, 5 small - already set in src/text.c)
  0x41 = 'õ'   (width 6 normal, 5 small)
  0x42 = 'Ã'   (width 6 normal, 5 small)
  0x43 = 'Õ'   (width 6 normal, 5 small)
"""
import argparse
import os
import re
import shutil
import sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FONTS_DIR = os.path.join(ROOT, "graphics", "fonts")
ORIG_DIR = os.path.join(os.path.dirname(__file__), "orig_fonts")

NEW_GLYPHS = [
    # (target_idx, base_idx, tilde_src_idx, tilde_rows_normal, tilde_rows_small, label)
    (0x40, 0xD5, 0x29, (3, 4), (3, 4), "ã"),
    (0x41, 0xE3, 0x29, (3, 4), (3, 4), "õ"),
    (0x42, 0xBB, 0x14, (0, 1), (1, 2), "Ã"),
    (0x43, 0xC9, 0x14, (0, 1), (1, 2), "Õ"),
]

FONT_SPECS = [
    ("latin_normal.png", 16, 16, 16, False, 6),
    ("latin_male.png",   16, 16, 16, False, 6),
    ("latin_female.png", 16, 16, 16, False, 6),
    ("latin_small.png",  32,  8, 16, True,  5),
]


def load_charmap(path):
    """Parse charmap.txt for single-character mappings (Latin section first)."""
    mapping = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("@", 1)[0].strip()
            if not line or "=" not in line:
                continue
            lhs, rhs = [x.strip() for x in line.split("=", 1)]
            if lhs.startswith("'") and lhs.endswith("'"):
                inner = lhs[1:-1]
                if inner == "\\'":
                    ch = "'"
                elif inner == "\\\\":
                    ch = "\\"
                elif len(inner) == 1:
                    ch = inner
                else:
                    continue
                parts = rhs.split()
                if len(parts) == 1 and re.fullmatch(r"[0-9A-Fa-f]{2}", parts[0]):
                    # Keep first mapping (Latin comes before Hiragana/Katakana)
                    if ch not in mapping:
                        mapping[ch] = int(parts[0], 16)
    return mapping


def load_widths(text_c_path):
    txt = open(text_c_path, encoding="utf-8").read()
    out = {}
    for name in ("sFontNormalLatinGlyphWidths", "sFontSmallLatinGlyphWidths"):
        m = re.search(name + r"\[\]\s*=\s*\{([^}]+)\}", txt)
        out[name] = [int(x) for x in re.findall(r"\d+", m.group(1))]
    return out


def cell_origin(idx, cols, gw, gh):
    return (idx % cols) * gw, (idx // cols) * gh


def patch_one_font(filename, cols, gw, gh, is_small, expected_w):
    src_path = os.path.join(FONTS_DIR, filename)
    os.makedirs(ORIG_DIR, exist_ok=True)
    backup_path = os.path.join(ORIG_DIR, filename)
    if not os.path.exists(backup_path):
        shutil.copy2(src_path, backup_path)

    im = Image.open(backup_path)
    assert im.mode == "P", f"{filename}: expected palette mode P, got {im.mode}"
    px = im.load()

    for target_idx, base_idx, tilde_idx, rows_n, rows_s, label in NEW_GLYPHS:
        tx, ty = cell_origin(target_idx, cols, gw, gh)
        bx, by = cell_origin(base_idx, cols, gw, gh)
        nx, ny = cell_origin(tilde_idx, cols, gw, gh)
        tilde_rows = rows_s if is_small else rows_n

        # 1. Copy base glyph cell verbatim (preserves box background & padding)
        for y in range(gh):
            for x in range(gw):
                px[tx + x, ty + y] = px[bx + x, by + y]

        # 2. Overlay tilde rows from ñ / Ñ (indices 1=fg, 2=shadow)
        for y in tilde_rows:
            for x in range(expected_w):
                val = px[nx + x, ny + y]
                if val in (1, 2):
                    px[tx + x, ty + y] = val

        # 3. Validate non-empty ink and zero overflow past expected_w
        ink = 0
        for y in range(gh):
            for x in range(gw):
                v = px[tx + x, ty + y]
                if v in (1, 2):
                    ink += 1
                    if x >= expected_w:
                        raise RuntimeError(
                            f"{filename} glyph {label} (0x{target_idx:02X}) has ink at x={x} >= width {expected_w}"
                        )
        if ink < 8:
            raise RuntimeError(f"{filename} glyph {label} (0x{target_idx:02X}) looks empty ({ink} ink px)")

    # Save preserving indexed palette exactly
    im.save(src_path, format="PNG")
    print(f"Patched {filename}: 0x40..0x43 (ã õ Ã Õ) verified OK")


def render_proof(out_path):
    charmap = load_charmap(os.path.join(ROOT, "charmap.txt"))
    widths = load_widths(os.path.join(ROOT, "src", "text.c"))
    im_norm = Image.open(os.path.join(FONTS_DIR, "latin_normal.png"))
    im_small = Image.open(os.path.join(FONTS_DIR, "latin_small.png"))

    # GBA dialog palette (paper white, dark gray ink, light gray shadow)
    pal_rgb = {
        0: (248, 248, 248),
        1: (48, 48, 56),
        2: (192, 192, 200),
        3: (248, 248, 248),
    }

    lines = [
        ("normal", "Atenção: ação, coração, órgão, PÕE, MÃE"),
        ("normal", "pêssego, árvore, último, à, ç, Ç, º, ª"),
        ("normal", "Á É Í Ó Ú Â Ê Ô À Ã Õ Ç / á é í ó ú â ê ô à ã õ ç"),
        ("normal", "POKéMON: Poção, Investida, Arranhão, Lança-Chamas!"),
        ("small",  "Pequena: Atenção, ação, coração, órgão, PÕE, MÃE, ç Ç º ª"),
        ("small",  "Á É Í Ó Ú Â Ê Ô À Ã Õ Ç / á é í ó ú â ê ô à ã õ ç"),
    ]

    canvas_w = 340
    canvas_h = 20 + len(lines) * 22 + 78
    img = Image.new("RGB", (canvas_w, canvas_h), (248, 248, 248))
    out_px = img.load()

    def blit_glyph(font_im, cols, gw, gh, idx, dx, dy, scale=1):
        src_px = font_im.load()
        ox, oy = cell_origin(idx, cols, gw, gh)
        for y in range(gh):
            for x in range(gw):
                v = src_px[ox + x, oy + y]
                if v in (1, 2):
                    col = pal_rgb[v]
                    for sy in range(scale):
                        for sx in range(scale):
                            px_x = dx + x * scale + sx
                            px_y = dy + y * scale + sy
                            if 0 <= px_x < canvas_w and 0 <= px_y < canvas_h:
                                out_px[px_x, px_y] = col

    y_cur = 10
    for kind, text in lines:
        x_cur = 10
        if kind == "normal":
            f_im, cols, gw, gh = im_norm, 16, 16, 16
            wtab = widths["sFontNormalLatinGlyphWidths"]
        else:
            f_im, cols, gw, gh = im_small, 32, 8, 16
            wtab = widths["sFontSmallLatinGlyphWidths"]
        for ch in text:
            if ch not in charmap:
                raise RuntimeError(f"Character {ch!r} missing from charmap.txt!")
            idx = charmap[ch]
            blit_glyph(f_im, cols, gw, gh, idx, x_cur, y_cur, scale=1)
            x_cur += wtab[idx]
        y_cur += 22

    # Draw 3x zoomed closeup strip of key diacritics at bottom
    y_cur += 6
    closeup = ["ã", "õ", "Ã", "Õ", "ñ", "Ñ", "á", "Á", "ç", "Ç", "ê", "Ô"]
    x_cur = 10
    for ch in closeup:
        idx = charmap[ch]
        # subtle grid box
        for yy in range(y_cur, y_cur + 48):
            for xx in range(x_cur, x_cur + 24):
                if yy in (y_cur, y_cur + 47) or xx in (x_cur, x_cur + 23):
                    out_px[xx, yy] = (210, 225, 240)
        blit_glyph(im_norm, 16, 16, 16, idx, x_cur + 3, y_cur + 3, scale=3)
        x_cur += 27

    # Scale whole proof 2x nearest-neighbor for crisp human/vision inspection
    big = img.resize((canvas_w * 2, canvas_h * 2), Image.NEAREST)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    big.save(out_path, format="PNG")
    print(f"Wrote font glyph proof: {out_path} ({big.size[0]}x{big.size[1]})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--patch", action="store_true", help="Patch the 4 Latin font PNG sheets")
    ap.add_argument("--proof", default="", help="Render visual proof PNG to this path")
    a = ap.parse_args()
    if a.patch:
        for spec in FONT_SPECS:
            patch_one_font(*spec)
    if a.proof:
        render_proof(a.proof)
    if not a.patch and not a.proof:
        for spec in FONT_SPECS:
            patch_one_font(*spec)
    return 0


if __name__ == "__main__":
    sys.exit(main())
