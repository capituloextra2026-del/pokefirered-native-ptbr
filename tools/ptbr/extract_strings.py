#!/usr/bin/env python3
"""Extract every compiled FireRed Rev 1 string from build-pc/pp/ into structured
catalogs under tools/ptbr/en_catalog/ for PT-BR translation and auditing.

Reads:
  - build-pc/pp/src__*.c  -> C string arrays (c:<rel>:<sym>)
  - build-pc/pp/data__*.s -> ASM labeled .byte string blocks (s:<label>)

Uses gba_text.Charmap so every byte, placeholder, and control code round-trips
losslessly.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gba_text

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PP_DIR = os.path.join(ROOT, "build-pc", "pp")
OUT_DIR = os.path.join(os.path.dirname(__file__), "en_catalog")

# Matches u8 arrays even when multiple definitions share one line (e.g. src/data/items.h)
# Anchored directly on literal 'u8' for fast linear scan over large preprocessed files.
C_DEF = re.compile(
    rb"\bu8\s+(\w+)\s*\[\s*\]\s*=\s*\{([^}]{1,20000})\}\s*;"
)
LABEL = re.compile(rb"^([A-Za-z_]\w*)::?\s*(?:;\s*\.global\s+\w+\s*)?$")
BYTES = re.compile(rb"^\s*\.byte\s+(.*)$")


def parse_byte_list(raw: bytes):
    vals = []
    for tok in raw.replace(b"\r", b" ").replace(b"\n", b" ").split(b","):
        t = tok.strip()
        if not t:
            continue
        vals.append(int(t, 0) & 0xFF)
    return bytes(vals)


def extract_c_file(path: str, rel: str, cm: gba_text.Charmap):
    raw = open(path, "rb").read()
    is_battle = "battle_message" in rel
    out = []
    seen = set()
    for m in C_DEF.finditer(raw):
        sym = m.group(1).decode("ascii")
        if sym in seen:
            continue
        try:
            vals = parse_byte_list(m.group(2))
        except ValueError:
            continue
        if not vals or vals[-1] != 0xFF:
            continue
        first_ff = vals.index(0xFF)
        # Must be a single string (possibly followed by 0xFF padding)
        if not all(b == 0xFF for b in vals[first_ff:]):
            continue
        en_bytes = vals[:first_ff + 1]
        # Skip non-text graphics/data blobs that happen to end with 0xFF
        decoded = cm.decode(en_bytes, is_battle=is_battle)
        raw_cnt = decoded.count("{RAW ")
        if raw_cnt > 4 and raw_cnt * 4 > len(en_bytes):
            continue
        uses_sizeof = bool(re.search(rb"\bsizeof\s*\(\s*" + re.escape(m.group(1)) + rb"\s*\)", raw))
        seen.add(sym)
        out.append({
            "key": f"c:{rel}:{sym}",
            "sym": sym,
            "file": rel,
            "en_len": len(en_bytes),
            "uses_sizeof": uses_sizeof,
            "en": decoded,
            "en_hex": en_bytes.hex(),
        })
    return out


def extract_s_file(path: str, rel: str, cm: gba_text.Charmap):
    raw = open(path, "rb").read()
    lines = raw.split(b"\n")
    out = []
    seen = set()
    label = None
    buf = bytearray()
    for line in lines:
        line_s = line.rstrip(b"\r")
        lm = LABEL.match(line_s)
        if lm:
            label = lm.group(1).decode("ascii")
            buf = bytearray()
            continue
        if label is None:
            continue
        bm = BYTES.match(line_s)
        if not bm:
            label = None
            buf = bytearray()
            continue
        vals = [v.strip() for v in bm.group(1).split(b",") if v.strip()]
        try:
            bvals = [int(v, 0) & 0xFF for v in vals]
        except ValueError:
            label = None
            buf = bytearray()
            continue
        buf.extend(bvals)
        if 0xFF in bvals:
            first_ff = buf.index(0xFF)
            if all(b == 0xFF for b in buf[first_ff:]) and label not in seen:
                en_bytes = bytes(buf[:first_ff + 1])
                decoded = cm.decode(en_bytes, is_battle=False)
                raw_cnt = decoded.count("{RAW ")
                if not (raw_cnt > 4 and raw_cnt * 4 > len(en_bytes)):
                    seen.add(label)
                    out.append({
                        "key": f"s:{label}",
                        "sym": label,
                        "file": rel,
                        "en_len": len(en_bytes),
                        "uses_sizeof": False,
                        "en": decoded,
                        "en_hex": en_bytes.hex(),
                    })
            label = None
            buf = bytearray()
    return out


def main():
    cm = gba_text.Charmap()
    os.makedirs(OUT_DIR, exist_ok=True)
    all_c = []
    by_c_file = {}
    for p in sorted(glob.glob(os.path.join(PP_DIR, "src__*.c"))):
        base = os.path.basename(p)
        rel = base.replace("__", "/")
        items = extract_c_file(p, rel, cm)
        if items:
            by_c_file[rel] = items
            all_c.extend(items)

    all_s = []
    by_s_file = {}
    for p in sorted(glob.glob(os.path.join(PP_DIR, "data__*.s"))):
        base = os.path.basename(p)
        rel = base.replace("__", "/")
        items = extract_s_file(p, rel, cm)
        if items:
            by_s_file[rel] = items
            all_s.extend(items)

    # Verify lossless round-trip on every extracted string!
    rt_fail = 0
    for item in all_c + all_s:
        enc = cm.encode(item["en"])
        if enc.hex() != item["en_hex"]:
            rt_fail += 1
            if rt_fail <= 10:
                print(f"ROUNDTRIP MISMATCH {item['key']}: {item['en']!r}")
    print(f"Extracted C strings: {len(all_c)} across {len(by_c_file)} files")
    for k, v in sorted(by_c_file.items(), key=lambda x: -len(x[1]))[:20]:
        print(f"  {len(v):4d}  {k}")
    print(f"Extracted ASM strings: {len(all_s)} across {len(by_s_file)} files")
    for k, v in sorted(by_s_file.items(), key=lambda x: -len(x[1])):
        print(f"  {len(v):4d}  {k}")
    print(f"Round-trip mismatches: {rt_fail}")

    with open(os.path.join(OUT_DIR, "all_c_strings.json"), "w", encoding="utf-8") as f:
        json.dump(all_c, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT_DIR, "all_s_strings.json"), "w", encoding="utf-8") as f:
        json.dump(all_s, f, ensure_ascii=False, indent=2)
    return 1 if rt_fail else 0


if __name__ == "__main__":
    sys.exit(main())
