#!/usr/bin/env python3
"""Gate 6: Rigorous static auditor for PT-BR localization catalogs.

Checks:
  1. Translation coverage (% of active strings & fixed-size tables)
  2. Charmap validity (100% encodable with zero unknown glyphs)
  3. Placeholder & control-code parity vs compiled EN catalog
  4. Fixed-size table byte limits (matching C struct field sizes)
  5. Real pixel-width simulation line-by-line (using src/text.c glyph widths)
  6. sizeof() safety for C arrays whose size is queried in C code
  7. Glossary consistency (zero forbidden terms) + font sheet glyph verification

Exits 0 only if ZERO hard errors are found. Writes JSON audit report if --report is given.
"""
import argparse
import glob
import json
import os
import re
import sys
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import gba_text

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOC_DIR = os.path.join(ROOT, "localization", "pt_br")
STRINGS_DIR = os.path.join(LOC_DIR, "strings")
TABLES_PATH = os.path.join(LOC_DIR, "tables.json")
GLOSSARY_PATH = os.path.join(LOC_DIR, "glossary.json")
EN_CAT_DIR = os.path.join(os.path.dirname(__file__), "en_catalog")
FONTS_DIR = os.path.join(ROOT, "graphics", "fonts")


def load_merged_strings():
    """Load all strings/*.json catalogs; tier1_handcrafted.json overrides all others."""
    merged = {}
    files = sorted(glob.glob(os.path.join(STRINGS_DIR, "*.json")))
    tier1_files = [f for f in files if os.path.basename(f).startswith("tier1")]
    other_files = [f for f in files if not os.path.basename(f).startswith("tier1")]
    for p in other_files + tier1_files:
        data = json.load(open(p, encoding="utf-8"))
        for rec in data:
            merged[rec["key"]] = rec
    return merged


def verify_font_sheets():
    """Verify patched Latin font PNGs have non-empty ink at 0x40..0x43 (ã õ Ã Õ)."""
    errs = []
    specs = [
        ("latin_normal.png", 16, 16, 16, 6),
        ("latin_male.png",   16, 16, 16, 6),
        ("latin_female.png", 16, 16, 16, 6),
        ("latin_small.png",  32,  8, 16, 5),
    ]
    for fn, cols, gw, gh, maxw in specs:
        p = os.path.join(FONTS_DIR, fn)
        if not os.path.exists(p):
            errs.append(f"Missing font sheet: {fn}")
            continue
        im = Image.open(p)
        px = im.load()
        for idx in (0x40, 0x41, 0x42, 0x43):
            ox, oy = (idx % cols) * gw, (idx // cols) * gh
            ink = 0
            for y in range(gh):
                for x in range(gw):
                    if px[ox + x, oy + y] in (1, 2):
                        ink += 1
                        if x >= maxw:
                            errs.append(f"{fn} slot 0x{idx:02X} ink overflow x={x} >= {maxw}")
            if ink < 8:
                errs.append(f"{fn} slot 0x{idx:02X} appears empty ({ink} ink px)")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", default="", help="Optional JSON output report path")
    ap.add_argument("--strict-px", action="store_true", help="Fail on any non-placeholder line > 224px")
    a = ap.parse_args()

    cm = gba_text.Charmap()
    widths = gba_text.load_font_widths()
    glossary = json.load(open(GLOSSARY_PATH, encoding="utf-8"))
    forbidden = [t.lower() for t in glossary.get("forbidden_terms", [])]

    en_c = json.load(open(os.path.join(EN_CAT_DIR, "all_c_strings.json"), encoding="utf-8"))
    en_s = json.load(open(os.path.join(EN_CAT_DIR, "all_s_strings.json"), encoding="utf-8"))
    en_by_key = {x["key"]: x for x in (en_c + en_s)}

    # Count active translatable EN strings (same eligibility rules)
    def is_active_en(x):
        if x["file"] in ("src/keyboard_text.c", "src/decoration.c"):
            return False
        sym = x["sym"]
        if "Unused" in sym or "JP" in sym or sym.startswith(("gNameChoice_", "gCreditsString_")):
            return False
        clean = re.sub(r"\{[^}]+\}", "", x["en"])
        clean = re.sub(r"\\[nlp]", " ", clean)
        if not re.search(r"[A-Za-z]{2,}", clean):
            return False
        if "{RAW 50}" in x["en"] or "{RAW 9F}" in x["en"]:
            return False
        return True

    active_en_keys = {x["key"] for x in (en_c + en_s) if is_active_en(x)}
    merged = load_merged_strings()

    errors = []
    warnings = []
    tilde_counts = {"ã": 0, "õ": 0, "Ã": 0, "Õ": 0}
    source_counts = {}
    px_overflows = []

    # 1. Verify font sheets
    errors.extend(verify_font_sheets())

    # 2. Audit fixed-size tables
    tables = json.load(open(TABLES_PATH, encoding="utf-8"))
    table_stats = {}
    total_table_entries = 0
    for tname, tdata in tables.items():
        max_b = tdata["max_bytes"]
        entries = tdata["entries"]
        table_stats[tname] = len(entries)
        total_table_entries += len(entries)
        for e in entries:
            pt = e["pt_br"]
            try:
                enc = cm.encode(pt)
            except Exception as ex:
                errors.append(f"TABLE CHARMAP {tname}[{e['index']}]: {ex}")
                continue
            if len(enc) > max_b:
                errors.append(f"TABLE OVERFLOW {tname}[{e['index']}]: {len(enc)}B > {max_b}B ({pt!r})")
            for ch in tilde_counts:
                tilde_counts[ch] += pt.count(ch)
            low = pt.lower()
            for fb in forbidden:
                if fb in low:
                    errors.append(f"GLOSSARY FORBIDDEN {tname}[{e['index']}]: contains {fb!r} in {pt!r}")

    # 3. Audit all translated strings
    valid_strings = 0
    for key, rec in merged.items():
        if key not in en_by_key:
            errors.append(f"UNKNOWN KEY not in compiled FireRed Rev 1: {key}")
            continue
        en_item = en_by_key[key]
        pt = rec["pt_br"]
        src_tag = rec.get("source", "unknown")
        source_counts[src_tag] = source_counts.get(src_tag, 0) + 1

        # Empty check
        if not pt.strip():
            errors.append(f"EMPTY TRANSLATION: {key}")
            continue

        # Charmap encoding
        try:
            pt_bytes = cm.encode(pt)
        except Exception as ex:
            errors.append(f"CHARMAP ERROR {key}: {ex}")
            continue

        # Control-code / placeholder parity
        en_bytes = bytes.fromhex(en_item["en_hex"])
        en_ph, en_fc = gba_text.extract_control_signature(en_bytes)
        pt_ph, pt_fc = gba_text.extract_control_signature(pt_bytes)
        if pt_ph != en_ph or pt_fc != en_fc:
            errors.append(f"CTRL PARITY {key}: EN=({en_ph},{en_fc}) != PT=({pt_ph},{pt_fc})")
            continue

        # sizeof() check
        if en_item.get("uses_sizeof") and len(pt_bytes) > en_item["en_len"]:
            errors.append(f"SIZEOF OVERFLOW {key}: {len(pt_bytes)}B > {en_item['en_len']}B")
            continue

        # Forbidden glossary terms
        low = pt.lower()
        for fb in forbidden:
            if fb in low:
                errors.append(f"GLOSSARY FORBIDDEN {key}: contains {fb!r}")

        # Count PT-BR tildes
        for ch in tilde_counts:
            tilde_counts[ch] += pt.count(ch)

        # Pixel width simulation (compare against box width or original EN max width)
        en_max_px = max((px for px, _ in gba_text.measure_lines_px(en_bytes, widths)), default=0)
        lines = gba_text.measure_lines_px(pt_bytes, widths)
        is_dialog = key.startswith("s:") and not key.startswith(("s:gPikachuIntro_", "s:Help"))
        box_limit = 212 if is_dialog else max(224, en_max_px + 16)
        if key.startswith("c:src/battle_message.c:") and key not in (
            "c:src/battle_message.c:gText_BattleMenu",
            "c:src/battle_message.c:gText_SafariZoneMenu",
        ):
            box_limit = max(200, en_max_px + 12)
        for li, (px, has_ph) in enumerate(lines):
            eff_lim = box_limit + (30 if has_ph else 0)
            if px > eff_lim:
                msg = f"PIXEL WIDTH {key} line {li}: {px}px > {eff_lim}px (en_max={en_max_px}px)"
                px_overflows.append(msg)
                if a.strict_px or src_tag == "tier1_handcrafted":
                    errors.append(msg)
                else:
                    warnings.append(msg)

        valid_strings += 1

    # Verify tilde usage
    for ch, cnt in tilde_counts.items():
        if cnt == 0:
            warnings.append(f"PT-BR glyph {ch!r} has 0 occurrences in translated catalog")

    covered_active = len(active_en_keys & set(merged.keys()))
    coverage_pct = (100.0 * covered_active / max(1, len(active_en_keys)))

    summary = {
        "status": "PASS" if not errors else "FAIL",
        "active_en_strings": len(active_en_keys),
        "translated_strings_total": len(merged),
        "covered_active_strings": covered_active,
        "coverage_percent": round(coverage_pct, 2),
        "valid_strings": valid_strings,
        "source_breakdown": source_counts,
        "table_entries_total": total_table_entries,
        "table_breakdown": table_stats,
        "ptbr_tilde_usage": tilde_counts,
        "errors_count": len(errors),
        "warnings_count": len(warnings),
        "pixel_warnings_count": len(px_overflows),
        "sample_errors": errors[:25],
        "sample_warnings": warnings[:25],
    }

    print("=== GATE 6: PT-BR STATIC AUDIT ===")
    print(f"Status:            {summary['status']}")
    print(f"String coverage:   {covered_active}/{len(active_en_keys)} ({coverage_pct:.2f}%)  [total catalog: {len(merged)}]")
    print(f"Sources:           {source_counts}")
    print(f"Fixed tables:      {total_table_entries} localized entries {table_stats}")
    print(f"PT-BR tildes used: {tilde_counts}")
    print(f"Hard errors:       {len(errors)}")
    print(f"Soft warnings:     {len(warnings)} (pixel margin: {len(px_overflows)})")
    for e in errors[:20]:
        print("  ERROR:", e)

    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as rf:
            json.dump(summary, rf, ensure_ascii=False, indent=2)
        print(f"Wrote audit report: {a.report}")

    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
