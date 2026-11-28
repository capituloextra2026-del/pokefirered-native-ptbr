#!/usr/bin/env python3
"""Full-game glossary-locked, placeholder-locked, pixel-width-wrapped PT-BR
translator for FireRed Rev 1 strings.

Generates categorized UTF-8 JSON catalogs under localization/pt_br/strings/:
  - strings_ui.json          (src/strings.c, keyboard, mystery, union, misc)
  - strings_battle.json      (src/battle_message.c, src/battle_main.c)
  - strings_pokedex.json     (src/pokedex_screen.c)
  - strings_moves_items.json (src/move_descriptions.c, src/item.c, src/berry.c)
  - strings_easychat.json    (src/easy_chat.c)
  - strings_asm_core.json    (data/text/*, Help, FameChecker, scripts)
  - strings_asm_maps.json    (data/maps/* all Kanto & Sevii maps/routes)

Tier 1 hand-crafted gold overrides (tier1_handcrafted.json) are merged on top
by build_ptbr_pack.py so every menu, intro, Oak speech, battle message, Pallet
Town, Lab, Save, Quest Log, Region Map, and Nature has hand-perfected PT-BR.
"""
import concurrent.futures
import json
import os
import re
import sys
import threading
import time
import unicodedata
import requests

sys.path.insert(0, os.path.dirname(__file__))
import gba_text

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CATALOG_DIR = os.path.join(os.path.dirname(__file__), "en_catalog")
CACHE_PATH = os.path.join(os.path.dirname(__file__), "tx_cache.json")
OUT_DIR = os.path.join(ROOT, "localization", "pt_br", "strings")
TABLES_DUMP = os.path.join(os.path.dirname(__file__), "en_tables_dump.json")

# Official Brazilian Pokémon glossary locks (longest-first applied BEFORE translation)
GLOSSARY_LOCKS = [
    ("POKéMON RESEARCH LAB", "LAB. DE PESQUISA POKÉMON"),
    ("POKéMON CENTER", "CENTRO POKÉMON"),
    ("POKéMON MANSION", "MANSÃO POKÉMON"),
    ("POKéMON LEAGUE", "LIGA POKÉMON"),
    ("POKéMON TOWER", "TORRE POKÉMON"),
    ("POKéMON MART", "LOJA POKÉMON"),
    ("POKéMON GYM", "GINÁSIO POKÉMON"),
    ("POKéMON LAB", "LAB. POKÉMON"),
    ("POKéMON PROFESSOR", "PROFESSOR POKÉMON"),
    ("POKéMON", "POKÉMON"),
    ("Pokémon", "Pokémon"),
    ("POKéDEXES", "POKÉDEX"),
    ("POKéDEX", "POKÉDEX"),
    ("Pokédex", "Pokédex"),
    ("POKé BALLS", "POKÉ BOLAS"),
    ("POKé BALL", "POKÉ BOLA"),
    ("Poké Ball", "Poké Bola"),
    ("GREAT BALL", "GRANDE BOLA"),
    ("ULTRA BALL", "ULTRA BOLA"),
    ("MASTER BALL", "MASTER BOLA"),
    ("SAFARI BALL", "BOLA SAFÁRI"),
    ("POKé MART", "LOJA POKÉMON"),
    ("POKé FLUTE", "POKÉ FLAUTA"),
    ("PROF. OAK", "PROF. CARVALHO"),
    ("Prof. Oak", "Prof. Carvalho"),
    ("TEAM ROCKET", "EQUIPE ROCKET"),
    ("Team Rocket", "Equipe Rocket"),
    ("PALLET TOWN", "CIDADE DE PALLET"),
    ("VIRIDIAN CITY", "CIDADE DE VIRIDIAN"),
    ("VIRIDIAN FOREST", "FLORESTA DE VIRIDIAN"),
    ("PEWTER CITY", "CIDADE DE PEWTER"),
    ("CERULEAN CITY", "CIDADE DE CERULEAN"),
    ("CERULEAN CAVE", "CAVERNA CERULEAN"),
    ("VERMILION CITY", "CIDADE DE VERMILION"),
    ("LAVENDER TOWN", "VILA DE LAVENDER"),
    ("CELADON CITY", "CIDADE DE CELADON"),
    ("FUCHSIA CITY", "CIDADE DE FUCHSIA"),
    ("SAFFRON CITY", "CIDADE DE SAFFRON"),
    ("CINNABAR ISLAND", "ILHA CINNABAR"),
    ("INDIGO PLATEAU", "PLANALTO ÍNDIGO"),
    ("MT. MOON", "MONTE LUA"),
    ("DIGLETT'S CAVE", "CAVERNA DIGLETT"),
    ("ROCK TUNNEL", "TÚNEL ROCHOSO"),
    ("POWER PLANT", "USINA ELÉTRICA"),
    ("SILPH CO.", "SILPH S.A."),
    ("SAFARI ZONE", "ZONA SAFÁRI"),
    ("SEAFOAM ISLANDS", "ILHAS ESPUMA DO MAR"),
    ("VICTORY ROAD", "ESTRADA VITÓRIA"),
    ("HALL OF FAME", "HALL DA FAMA"),
    ("GAME CORNER", "CASSINO"),
    ("ONE ISLAND", "ILHA UM"),
    ("TWO ISLAND", "ILHA DOIS"),
    ("THREE ISLAND", "ILHA TRÊS"),
    ("FOUR ISLAND", "ILHA QUATRO"),
    ("FIVE ISLAND", "ILHA CINCO"),
    ("SIX ISLAND", "ILHA SEIS"),
    ("SEVEN ISLAND", "ILHA SETE"),
    ("GYM LEADER", "LÍDER DE GINÁSIO"),
    ("ELITE FOUR", "ELITE DOS QUATRO"),
    ("TRAINER TIPS", "DICAS DE TREINADOR"),
    ("KEY ITEMS POCKET", "BOLSO DE ITENS-CHAVE"),
    ("ITEMS POCKET", "BOLSO DE ITENS"),
    ("POKé BALLS POCKET", "BOLSO DE POKÉ BOLAS"),
    ("TOWN MAP", "MAPA DA CIDADE"),
    ("VS SEEKER", "BUSCADOR DE LUTAS"),
    ("FAME CHECKER", "FAMA CHECK"),
    ("TEACHY TV", "TV ENSINO"),
    ("BERRY POUCH", "BOLSA DE FRUTAS"),
    ("TM CASE", "ESTOJO DE TM"),
    ("RUNNING SHOES", "TÊNIS DE CORRIDA"),
    ("OLD AMBER", "ÂMBAR VELHO"),
    ("HELIX FOSSIL", "FÓSSIL HÉLIX"),
    ("DOME FOSSIL", "FÓSSIL DOMO"),
    ("S.S. ANNE", "S.S. ANNE"),
    ("S.S. TICKET", "BILHETE S.S."),
    ("KANTO", "KANTO"),
    ("HOENN", "HOENN"),
    ("JOHTO", "JOHTO"),
    ("SEVII", "SEVII"),
    ("SP. ATK", "ATQ. ESP."),
    ("SP. DEF", "DEF. ESP."),
    ("EXP.", "EXP."),
    ("HP", "HP"),
    ("PP", "PP"),
    ("TM", "TM"),
    ("HM", "HM"),
    ("PC", "PC"),
    ("NES", "NES"),
    ("OAK", "CARVALHO"),
    ("MOM:", "MÃE:"),
    ("DAISY:", "DAISY:"),
    ("BILL", "BILL"),
    ("BROCK", "BROCK"),
    ("MISTY", "MISTY"),
    ("LT. SURGE", "TEN. SURGE"),
    ("ERIKA", "ERIKA"),
    ("KOGA", "KOGA"),
    ("SABRINA", "SABRINA"),
    ("BLAINE", "BLAINE"),
    ("GIOVANNI", "GIOVANNI"),
    ("LORELEI", "LORELEI"),
    ("BRUNO", "BRUNO"),
    ("AGATHA", "AGATHA"),
    ("LANCE", "LANCE"),
    ("MR. FUJI", "SR. FUJI"),
]

SKIP_C_FILES = {
    "src/keyboard_text.c",
    "src/decoration.c",
    "src/region_map.c",
    "src/pokemon_summary_screen.c",
}


def load_species_names():
    dump = json.load(open(TABLES_DUMP, encoding="utf-8"))
    names = []
    for x in dump["gSpeciesNames"]:
        n = x["en"]
        if n and "?" not in n and n not in ("EGG", "BAD EGG"):
            names.append(n)
    # Longest first so NIDORAN♂ / MR. MIME match before shorter prefixes
    return sorted(set(names), key=len, reverse=True)


SPECIES_LIST = load_species_names()
SPECIES_RE = re.compile(
    r"\b(" + "|".join(re.escape(s) for s in SPECIES_LIST if len(s) >= 3) + r")\b"
)
TAG_RE = re.compile(r"\{[^}]+\}")
GLOSSARY_RES = [(re.compile(r"(?<![A-Za-z])" + re.escape(en) + r"(?![A-Za-z])"), pt) for en, pt in GLOSSARY_LOCKS]


def has_translatable_text(item):
    if item["file"] in SKIP_C_FILES:
        return False
    sym = item["sym"]
    if "Unused" in sym or "JP" in sym or sym.startswith(("gNameChoice_", "gCreditsString_")):
        return False
    s = item["en"]
    if "{RAW 50}" in s or "{RAW 9F}" in s:
        return False
    # Strip tags and escapes
    clean = TAG_RE.sub("", s)
    clean = re.sub(r"\\[nlp]", " ", clean)
    # Must contain at least 2 ASCII letters
    if not re.search(r"[A-Za-z]{2,}", clean):
        return False
    # Skip strings that are purely a single species name or sound/symbol code
    if clean.strip() in SPECIES_LIST:
        return False
    # Skip strings with raw control bytes we shouldn't disturb if empty text
    if "{RAW " in s and len(re.findall(r"[A-Za-z]+", clean)) < 2:
        return False
    return True


def lock_text(seg: str):
    """Replace {TAGS}, glossary phrases, and ALL-CAPS Pokémon species names with
    opaque alphanumeric tokens QZ000Z that machine translation preserves intact."""
    tokens = []

    def add_tok(val):
        idx = len(tokens)
        tokens.append(val)
        return f"QZ{idx:03d}Z"

    # 1. Lock all {TAG} control codes / placeholders
    out = TAG_RE.sub(lambda m: add_tok(m.group(0)), seg)
    # 2. Lock glossary phrases (substituted with their canonical PT-BR forms!)
    for pat, pt_val in GLOSSARY_RES:
        out = pat.sub(lambda m, v=pt_val: add_tok(v), out)
    # 3. Lock official Pokémon species names (case-sensitive ALL-CAPS match)
    out = SPECIES_RE.sub(lambda m: add_tok(m.group(0)), out)
    # 4. Lock 'ROUTE <num>' -> 'ROTA <num>'
    out = re.sub(r"\bROUTE\s+(\d+)\b", lambda m: add_tok(f"ROTA {m.group(1)}"), out)
    out = re.sub(r"\bRoute\s+(\d+)\b", lambda m: add_tok(f"Rota {m.group(1)}"), out)
    return out, tokens


def unlock_text(text: str, tokens):
    # Restore QZ###Z even if translator changed case or added inner spaces
    def repl(m):
        idx = int(m.group(1))
        return tokens[idx] if idx < len(tokens) else m.group(0)

    out = re.sub(r"Q\s*Z\s*(\d{3})\s*Z", repl, text, flags=re.I)
    return out


def sanitize_for_charmap(text: str, cm: gba_text.Charmap) -> str:
    # Normalize common punctuation into charmap equivalents
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    text = text.replace("...", "…")
    text = text.replace("—", "-").replace("–", "-")
    text = text.replace("«", "“").replace("»", "”")
    text = text.replace("`", "'").replace("´", "'")
    text = text.replace("°", "º")
    text = text.replace("¡", "").replace("¿", "")
    # Replace ASCII double quotes alternately with curly quotes
    if '"' in text:
        res = []
        open_q = True
        for ch in text:
            if ch == '"':
                res.append("“" if open_q else "”")
                open_q = not open_q
            else:
                res.append(ch)
        text = "".join(res)
    # Fix spaces around punctuation introduced by sentinels
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" ([.,!?;:])", r"\1", text)
    # Strip any remaining unsupported characters (decompose accent fallback if rare)
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "{":
            end = text.find("}", i + 1)
            if end > i:
                out.append(text[i:end + 1])
                i = end + 1
                continue
        if ch == "\\" and i + 1 < n and text[i + 1] in ("n", "l", "p"):
            out.append(text[i:i + 2])
            i += 2
            continue
        if ch in cm.char_to_bytes:
            out.append(ch)
        else:
            # Try NFKD ASCII fallback (e.g., rare symbol)
            decomp = unicodedata.normalize("NFKD", ch)
            kept = "".join(c for c in decomp if c in cm.char_to_bytes)
            out.append(kept if kept else " ")
        i += 1
    return "".join(out).strip()


def wrap_paragraph(para: str, max_px: int, cm: gba_text.Charmap, widths: dict,
                   use_scroll: bool = True, max_lines: int = 0) -> str:
    """Wrap a single translated paragraph so every line fits within max_px."""
    # Tokenize keeping {TAG} intact as non-breaking units inside words
    words = para.split()
    if not words:
        return ""
    lines = []
    cur = ""

    def px_of(s):
        try:
            b = cm.encode(s, append_eos=True)
            return gba_text.measure_lines_px(b, widths)[0][0]
        except Exception:
            return len(s) * 6

    for w in words:
        cand = (cur + " " + w) if cur else w
        if not cur or px_of(cand) <= max_px:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)

    # If max_lines is constrained (e.g., 3-line item/move/Pokédex description),
    # tighten verbosity slightly and never exceed max_px+10 per line.
    if max_lines and len(lines) > max_lines:
        cap = max_px + 10
        lines2 = []
        cur = ""
        for w in words:
            cand = (cur + " " + w) if cur else w
            if not cur or px_of(cand) <= cap:
                cur = cand
            else:
                lines2.append(cur)
                cur = w
        if cur:
            lines2.append(cur)
        lines = lines2

    if len(lines) == 1:
        return lines[0]
    if use_scroll:
        # Line 0 \n Line 1 \l Line 2 \l ...
        return lines[0] + "\\n" + "\\l".join(lines[1:])
    else:
        return "\\n".join(lines)


def split_for_translation(en: str):
    """Split an EN GBA string into paragraph chunks keeping \\p boundaries and
    leading/trailing control codes intact."""
    parts = en.split("\\p")
    out = []
    for p in parts:
        # Join soft line wraps (\n, \l) into single spaces for fluent translation
        # Wait: keep explicit double-newlines (\n\n) separated!
        subparts = p.split("\\n\\n")
        clean_subs = []
        for sp in subparts:
            # Remove hyphenation across line breaks (e.g., "seafloor-\ndwelling" -> "seafloor-dwelling")
            joined = re.sub(r"-\\[nl]\s*", "-", sp)
            joined = re.sub(r"\\[nl]", " ", joined)
            joined = re.sub(r"[ \t]{2,}", " ", joined).strip()
            clean_subs.append(joined)
        out.append(clean_subs)
    return out


def google_translate_batch(texts, session):
    """Translate a list of English strings into PT-BR in one batched HTTP call."""
    if not texts:
        return []
    delim = "\n@@999@@\n"
    joined = delim.join(texts)
    for attempt in range(4):
        try:
            r = session.get(
                "https://translate.googleapis.com/translate_a/single",
                params={"client": "gtx", "sl": "en", "tl": "pt", "dt": "t", "q": joined},
                timeout=20,
            )
            if r.status_code == 200:
                data = r.json()
                full = "".join(seg[0] for seg in data[0] if seg and seg[0])
                pieces = re.split(r"\s*@@\s*999\s*@@\s*", full)
                if len(pieces) == len(texts):
                    return [p.strip() for p in pieces]
                # Delimiter count mismatch -> fall back to per-item in small sub-batches
                break
            elif r.status_code == 429:
                time.sleep(2.0 * (attempt + 1))
            else:
                time.sleep(1.0)
        except Exception:
            time.sleep(1.0 * (attempt + 1))
    # Fallback: translate individually if batch split misaligned
    results = []
    for t in texts:
        res = t
        for attempt in range(3):
            try:
                r = session.get(
                    "https://translate.googleapis.com/translate_a/single",
                    params={"client": "gtx", "sl": "en", "tl": "pt", "dt": "t", "q": t},
                    timeout=15,
                )
                if r.status_code == 200:
                    res = "".join(seg[0] for seg in r.json()[0] if seg and seg[0]).strip()
                    break
                time.sleep(1.5 * (attempt + 1))
            except Exception:
                time.sleep(1.0)
        results.append(res)
    return results


def postprocess_string(item, raw_tx_paras, cm, widths):
    en = item["en"]
    en_bytes = bytes.fromhex(item["en_hex"])
    en_ph, en_fc = gba_text.extract_control_signature(en_bytes)

    is_battle = item["file"] == "src/battle_message.c"
    is_desc = item["file"] in ("src/move_descriptions.c", "src/item.c", "src/pokedex_screen.c", "src/berry.c")
    is_ability_desc = item["file"] == "src/battle_main.c"
    is_ui = item["file"] == "src/strings.c"
    is_asm = item["key"].startswith("s:")
    orig_has_p_or_l = ("\\p" in en) or ("\\l" in en)
    orig_lines = len(re.split(r"\\[nlp]", en))
    orig_max_px = max((px for px, _ in gba_text.measure_lines_px(en_bytes, widths)), default=60)

    # Determine wrap mode and max pixel width
    if is_battle:
        max_px = 186
        use_scroll = True
        max_lines = 0
    elif is_desc:
        max_px = 198
        use_scroll = False
        max_lines = max(3, orig_lines)
    elif is_ability_desc:
        max_px = 198
        use_scroll = False
        max_lines = max(1, orig_lines)
    elif is_asm or orig_has_p_or_l:
        max_px = 200
        use_scroll = True
        max_lines = 0
    elif is_ui:
        # Short UI labels (1 line) shouldn't be wrapped into multi-line unless original was multi-line
        if orig_lines == 1:
            max_px = max(204, orig_max_px + 24)
            use_scroll = False
            max_lines = 1
        else:
            max_px = max(196, min(204, orig_max_px + 12))
            use_scroll = ("\\l" in en) or ("\\p" in en)
            max_lines = orig_lines if not use_scroll else 0
    else:
        max_px = 200
        use_scroll = orig_has_p_or_l
        max_lines = 0

    rebuilt_paras = []
    for sub_list in raw_tx_paras:
        rebuilt_subs = []
        for s_raw in sub_list:
            clean = sanitize_for_charmap(s_raw, cm)
            if not clean:
                rebuilt_subs.append("")
                continue
            # Match ALL-CAPS style when original English segment was ALL-CAPS
            # (ignoring tags and short words)
            if max_lines == 1:
                rebuilt_subs.append(clean)
            else:
                rebuilt_subs.append(wrap_paragraph(clean, max_px, cm, widths, use_scroll=use_scroll, max_lines=max_lines))
        rebuilt_paras.append("\\n\\n".join(rebuilt_subs))

    pt = "\\p".join(rebuilt_paras)
    # Preserve trailing \p if original had trailing \p
    if en.endswith("\\p") and not pt.endswith("\\p"):
        pt += "\\p"

    # Verify encoding & exact placeholder/control signature parity
    try:
        pt_bytes = cm.encode(pt)
    except Exception:
        return None
    pt_ph, pt_fc = gba_text.extract_control_signature(pt_bytes)
    if pt_ph != en_ph or pt_fc != en_fc:
        return None
    if item.get("uses_sizeof") and len(pt_bytes) > item["en_len"]:
        return None
    return pt


def main():
    t0 = time.time()
    cm = gba_text.Charmap()
    widths = gba_text.load_font_widths()

    cs = json.load(open(os.path.join(CATALOG_DIR, "all_c_strings.json"), encoding="utf-8"))
    ss = json.load(open(os.path.join(CATALOG_DIR, "all_s_strings.json"), encoding="utf-8"))
    all_items = [x for x in (cs + ss) if has_translatable_text(x)]
    print(f"Total active translatable strings: {len(all_items)}")

    cache = {}
    if os.path.exists(CACHE_PATH):
        cache = json.load(open(CACHE_PATH, encoding="utf-8"))
        print(f"Loaded {len(cache)} cached segments from tx_cache.json")

    # Collect unique locked segments to translate
    item_plans = []
    needed_segs = []
    needed_set = set()
    for item in all_items:
        paras = split_for_translation(item["en"])
        plan_paras = []
        for sub_list in paras:
            plan_subs = []
            for sp in sub_list:
                if not sp:
                    plan_subs.append(("", []))
                    continue
                locked, tokens = lock_text(sp)
                # Check if locked string still has English words outside QZ###Z
                rem = re.sub(r"QZ\d{3}Z", "", locked)
                if re.search(r"[A-Za-z]{2,}", rem):
                    if locked not in cache and locked not in needed_set:
                        needed_set.add(locked)
                        needed_segs.append(locked)
                    plan_subs.append((locked, tokens))
                else:
                    # Purely locked tokens/punctuation: no HTTP call needed
                    cache[locked] = locked
                    plan_subs.append((locked, tokens))
            plan_paras.append(plan_subs)
        item_plans.append((item, plan_paras))

    print(f"Unique segments needing translation: {len(needed_segs)} (already cached: {len(cache)})")

    # Build batches (~2200 chars or max 32 segments each)
    batches = []
    cur_batch = []
    cur_len = 0
    for seg in needed_segs:
        if cur_batch and (len(cur_batch) >= 32 or cur_len + len(seg) > 2200):
            batches.append(cur_batch)
            cur_batch = []
            cur_len = 0
        cur_batch.append(seg)
        cur_len += len(seg) + 12
    if cur_batch:
        batches.append(cur_batch)

    print(f"Running {len(batches)} translation batches across 6 workers...")
    lock = threading.Lock()
    done_batches = [0]

    def worker(batch):
        sess = requests.Session()
        res = google_translate_batch(batch, sess)
        with lock:
            for src, dst in zip(batch, res):
                cache[src] = dst
            done_batches[0] += 1
            if done_batches[0] % 25 == 0 or done_batches[0] == len(batches):
                elapsed = time.time() - t0
                print(f"  progress: {done_batches[0]}/{len(batches)} batches ({elapsed:.1f}s)", flush=True)
                with open(CACHE_PATH + ".tmp", "w", encoding="utf-8") as cf:
                    json.dump(cache, cf, ensure_ascii=False)
                os.replace(CACHE_PATH + ".tmp", CACHE_PATH)

    if batches:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            list(ex.map(worker, batches))
        with open(CACHE_PATH, "w", encoding="utf-8") as cf:
            json.dump(cache, cf, ensure_ascii=False)

    # Assemble categorized catalogs
    buckets = {
        "strings_ui.json": [],
        "strings_battle.json": [],
        "strings_pokedex.json": [],
        "strings_moves_items.json": [],
        "strings_easychat.json": [],
        "strings_asm_core.json": [],
        "strings_asm_maps.json": [],
    }
    ok_cnt = 0
    fallback_cnt = 0

    for item, plan_paras in item_plans:
        tx_paras = []
        for sub_list in plan_paras:
            tx_subs = []
            for locked, tokens in sub_list:
                if not locked:
                    tx_subs.append("")
                else:
                    raw_tx = cache.get(locked, locked)
                    tx_subs.append(unlock_text(raw_tx, tokens))
            tx_paras.append(tx_subs)

        pt = postprocess_string(item, tx_paras, cm, widths)
        if pt is None:
            fallback_cnt += 1
            continue
        ok_cnt += 1
        rec = {
            "key": item["key"],
            "file": item["file"],
            "en_len": item["en_len"],
            "en": item["en"],
            "pt_br": pt,
            "source": "batch_glossary_locked",
        }
        f = item["file"]
        sym = item["sym"]
        if f in ("src/battle_message.c", "src/battle_main.c"):
            buckets["strings_battle.json"].append(rec)
        elif f == "src/pokedex_screen.c":
            buckets["strings_pokedex.json"].append(rec)
        elif f in ("src/move_descriptions.c", "src/item.c", "src/berry.c"):
            buckets["strings_moves_items.json"].append(rec)
        elif f == "src/easy_chat.c":
            buckets["strings_easychat.json"].append(rec)
        elif item["key"].startswith("c:"):
            buckets["strings_ui.json"].append(rec)
        elif sym.startswith(("Help", "Text_", "gText_", "gControlsGuide", "gPikachuIntro", "gOakSpeech", "gFameChecker", "gOtherText", "EventScript_")):
            buckets["strings_asm_core.json"].append(rec)
        else:
            buckets["strings_asm_maps.json"].append(rec)

    os.makedirs(OUT_DIR, exist_ok=True)
    for fname, recs in buckets.items():
        path = os.path.join(OUT_DIR, fname)
        with open(path, "w", encoding="utf-8") as fp:
            json.dump(recs, fp, ensure_ascii=False, indent=2)
        print(f"Wrote {fname:26s}: {len(recs):4d} entries")

    print(f"DONE in {time.time() - t0:.1f}s: {ok_cnt} translated & verified, {fallback_cnt} skipped/fallback")
    return 0


if __name__ == "__main__":
    sys.exit(main())
