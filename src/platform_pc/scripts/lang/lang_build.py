"""Build side of localized text overlays (French ROM + embedded PT-BR),
used by pp_c.py and pp_s.py.

Each map TSV lists:
    <key>  <offset_hex>  <target_length>  <en_length>

At build time each matched string gets enough 0xFF padding after its English
terminator to hold max(en_length, fr_length, ptbr_length), and a registry entry
    { address of the string, offset, length }
in the corresponding linker section (.rdata$pfrlang1 / .rdata$pfrptbr1 on
Windows, __DATA,__pfrlang / __DATA,__pfrptbr on macOS, pfr_lang / pfr_ptbr on
Linux). At run time src/platform_pc/lang_pc.c copies the chosen language's
bytes over the English buffers before AgbMain() runs.
"""
import re

# Fast literal-anchored regex matching `u8 sym[] = { ... };` (including
# multiple declarations on one line such as src/data/items.h).
C_DEF = re.compile(rb"\bu8\s+(\w+)\s*\[\s*\]\s*=\s*\{([^}]{1,24000})\}(\s*;)")
# "Name:" (local) or "Name: ; .global Name" (preproc's form of "Name::")
LABEL = re.compile(rb"^([A-Za-z_]\w*)::?\s*(?:;\s*\.global\s+\w+\s*)?$")
BYTES = re.compile(rb"^\s*\.byte\s+(.*)$")

_cache = {}


def load_map(path):
    """{key: (offset, target_length, en_length)}"""
    if not path:
        return {}
    if path in _cache:
        return _cache[path]
    m = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            key, off, fl, el = line.rstrip("\n").split("\t")[:4]
            m[key] = (int(off, 16), int(fl), int(el))
    _cache[path] = m
    return m


def _count_bytes(init):
    return len([v for v in init.split(b",") if v.strip()])


def _is_file_scope_c_decl(text, u8_pos):
    """Ensure the line starts at column 0 (file-scope, including ALIGNED(4) /
    __attribute__((aligned(4))) and semicolon-chained lines like src/data/items.h),
    rejecting indented function-local arrays."""
    line_start = text.rfind(b"\n", 0, u8_pos) + 1
    if line_start < len(text) and text[line_start] in (32, 9):  # ' ', '\t'
        return False
    return True


def patch_c(text, rel, map_path="", section="pfr_lang", ptbr_map_path="", ptbr_section="pfr_ptbr"):
    """text: preprocessed C (bytes). Returns the patched text."""
    m_fr = load_map(map_path)
    m_pt = load_map(ptbr_map_path)
    prefix = f"c:{rel}:"
    fr_entries = []
    pt_entries = []
    # Pre-check if this file has ANY entries in either map to skip giant graphics files in O(1)
    has_fr = any(k.startswith(prefix) for k in m_fr) if m_fr else False
    has_pt = any(k.startswith(prefix) for k in m_pt) if m_pt else False
    if not has_fr and not has_pt:
        return text

    def sub(mo):
        sym_b = mo.group(1)
        sym = sym_b.decode()
        key = prefix + sym
        ef = m_fr.get(key) if has_fr else None
        ep = m_pt.get(key) if has_pt else None
        if ef is None and ep is None:
            return mo.group(0)
        if not _is_file_scope_c_decl(text, mo.start()):
            return mo.group(0)
        init_raw = mo.group(2)
        n = _count_bytes(init_raw)
        valid_f = ef is not None and ef[2] == n
        valid_p = ep is not None and ep[2] == n
        if not valid_f and not valid_p:
            return mo.group(0)
        want_len = n
        if valid_f and ef[1] > want_len:
            want_len = ef[1]
        if valid_p and ep[1] > want_len:
            want_len = ep[1]
        pad = want_len - n
        uses_sizeof = False
        if pad > 0:
            uses_sizeof = bool(re.search(rb"\bsizeof\s*\(\s*" + re.escape(sym_b) + rb"\s*\)", text))
        if uses_sizeof:
            # Only apply entries that fit within existing English size
            if valid_f and ef[1] <= n:
                fr_entries.append((sym, ef[0], ef[1]))
            if valid_p and ep[1] <= n:
                pt_entries.append((sym, ep[0], ep[1]))
            return mo.group(0)
        if valid_f:
            fr_entries.append((sym, ef[0], ef[1]))
        if valid_p:
            pt_entries.append((sym, ep[0], ep[1]))
        if pad > 0:
            init_new = init_raw.rstrip() + b", " + b", ".join([b"0xFF"] * pad) + b" "
            return b"u8 " + sym_b + b"[] = {" + init_new + b"}" + mo.group(3)
        return mo.group(0)

    text = C_DEF.sub(sub, text)
    if fr_entries or pt_entries:
        out = [b"\n/* Localized text registries (scripts/lang/lang_build.py) */",
               b"struct PemLangText_ { const unsigned char *text; unsigned int frOffset, frLength; };"]
        if fr_entries:
            out.append(
                b'static const struct PemLangText_ sPemLangTexts_[] __attribute__((section("%s"), used, aligned(8))) = {'
                % section.encode()
            )
            for sym, off, fl in fr_entries:
                out.append(b"    { %s, 0x%06X, %d }," % (sym.encode(), off, fl))
            out.append(b"};")
        if pt_entries:
            out.append(
                b'static const struct PemLangText_ sPemPtbrTexts_[] __attribute__((section("%s"), used, aligned(8))) = {'
                % ptbr_section.encode()
            )
            for sym, off, pl in pt_entries:
                out.append(b"    { %s, 0x%06X, %d }," % (sym.encode(), off, pl))
            out.append(b"};")
        out.append(b"")
        text += b"\n".join(out)
    return text


def patch_s(text, map_path="", section_directive="", ptbr_map_path="", ptbr_section_directive=""):
    """text: preprocessed data .s (bytes). Pads labeled texts of either map and
    appends their registries."""
    m_fr = load_map(map_path)
    m_pt = load_map(ptbr_map_path)
    if not m_fr and not m_pt:
        return text
    lines = text.split(b"\n")
    out = []
    fr_entries = []
    pt_entries = []
    label, count = None, 0
    for line in lines:
        out.append(line)
        line_s = line.rstrip(b"\r")
        lm = LABEL.match(line_s)
        if lm:
            label, count = lm.group(1).decode(), 0
            continue
        if label is None:
            continue
        bm = BYTES.match(line_s)
        if not bm:
            label = None
            continue
        vals = [v.strip() for v in bm.group(1).split(b",") if v.strip()]
        count += len(vals)
        try:
            last = int(vals[-1], 0) & 0xFF if vals else None
        except ValueError:
            label = None
            continue
        if last == 0xFF or any(_is_ff(v) for v in vals):
            if not any(_is_ff(v) for v in vals[:-1]):
                key = "s:" + label
                ef = m_fr.get(key)
                ep = m_pt.get(key)
                valid_f = ef is not None and ef[2] == count
                valid_p = ep is not None and ep[2] == count
                if valid_f or valid_p:
                    want = count
                    if valid_f and ef[1] > want:
                        want = ef[1]
                    if valid_p and ep[1] > want:
                        want = ep[1]
                    if want > count:
                        out.append(b"\t.fill %d, 1, 0xFF" % (want - count))
                    if valid_f:
                        fr_entries.append((label, ef[0], ef[1]))
                    if valid_p:
                        pt_entries.append((label, ep[0], ep[1]))
            label = None
    if fr_entries and section_directive:
        out.append(section_directive.encode())
        out.append(b"\t.balign 8")
        for label, off, fl in fr_entries:
            out.append(b"\t.8byte %s" % label.encode())
            out.append(b"\t.4byte 0x%06X, %d" % (off, fl))
    if pt_entries and ptbr_section_directive:
        out.append(ptbr_section_directive.encode())
        out.append(b"\t.balign 8")
        for label, off, pl in pt_entries:
            out.append(b"\t.8byte %s" % label.encode())
            out.append(b"\t.4byte 0x%06X, %d" % (off, pl))
    return b"\n".join(out)


def _is_ff(v):
    try:
        return int(v, 0) & 0xFF == 0xFF
    except ValueError:
        return False
