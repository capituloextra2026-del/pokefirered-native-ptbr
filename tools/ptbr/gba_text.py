#!/usr/bin/env python3
"""GBA Gen 3 (pokefirered) text codec, control-code analyzer, and pixel-width measurer.

Parses charmap.txt + src/text.c width tables directly from the repository so
encoding, decoding, placeholder validation, and pixel-width simulation match
the compiled engine byte-for-byte.
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHARMAP_PATH = os.path.join(ROOT, "charmap.txt")
TEXT_C_PATH = os.path.join(ROOT, "src", "text.c")

# Number of argument bytes after 0xFC <cmd>
FC_ARGS = {
    0x00: 0, 0x01: 1, 0x02: 1, 0x03: 1, 0x04: 3, 0x05: 1, 0x06: 1, 0x07: 0,
    0x08: 1, 0x09: 0, 0x0A: 0, 0x0B: 2, 0x0C: 1, 0x0D: 1, 0x0E: 1, 0x0F: 0,
    0x10: 2, 0x11: 1, 0x12: 1, 0x13: 1, 0x14: 1, 0x15: 0, 0x16: 0, 0x17: 0,
    0x18: 0,
}

# Approximate maximum pixel widths of dynamic placeholders for worst-case box checking
PLACEHOLDER_EST_PX = {
    0x01: 42,  # PLAYER (7 chars * 6)
    0x02: 54,  # STR_VAR_1
    0x03: 54,  # STR_VAR_2
    0x04: 54,  # STR_VAR_3
    0x05: 12,  # KUN
    0x06: 42,  # RIVAL
}

KEYPAD_ICON_WIDTHS = {
    0x00: 8, 0x01: 8, 0x02: 16, 0x03: 16, 0x04: 24, 0x05: 24,
    0x06: 8, 0x07: 8, 0x08: 8, 0x09: 8, 0x0A: 8, 0x0B: 8, 0x0C: 8,
}


class Charmap:
    def __init__(self, path=CHARMAP_PATH, include_ptbr_tildes=True):
        self.char_to_bytes = {}
        self.byte_to_char = {}
        self.macro_to_bytes = {}
        self.bytes_to_macro = {}
        self.fc_consts = {}   # name -> bytes (colors, sounds, etc.)

        in_latin = True
        with open(path, encoding="utf-8") as f:
            for raw in f:
                line = raw.split("@", 1)[0].strip()
                if "@ Hiragana" in raw:
                    in_latin = False
                if not line or "=" not in line:
                    continue
                lhs, rhs = [x.strip() for x in line.split("=", 1)]
                parts = rhs.split()
                if not parts or not all(re.fullmatch(r"[0-9A-Fa-f]{2}", p) for p in parts):
                    continue
                bseq = bytes(int(p, 16) for p in parts)

                if lhs.startswith("'") and lhs.endswith("'"):
                    inner = lhs[1:-1]
                    if inner == "\\'":
                        ch = "'"
                    elif inner == "\\\\":
                        ch = "\\"
                    elif inner == "\\n":
                        ch = "\n"
                    elif inner == "\\l":
                        ch = "\x0b"  # internal marker handled specially
                    elif inner == "\\p":
                        ch = "\x0c"
                    elif len(inner) == 1:
                        ch = inner
                    else:
                        continue
                    if ch not in self.char_to_bytes:
                        self.char_to_bytes[ch] = bseq
                    if in_latin and len(bseq) == 1 and bseq[0] not in self.byte_to_char:
                        if ch not in ("\n", "\x0b", "\x0c", "$"):
                            self.byte_to_char[bseq[0]] = ch
                else:
                    self.macro_to_bytes[lhs] = bseq
                    # Do not let SE_*/MUS_* sound IDs shadow keypad icons (0xF8 xx) or extra symbols (0xF9 xx)
                    if not lhs.startswith(("SE_", "MUS_")):
                        if bseq not in self.bytes_to_macro:
                            self.bytes_to_macro[bseq] = lhs
                    self.fc_consts[lhs] = bseq

        # Ensure PT-BR tilde characters are always recognized when building/auditing PT-BR
        if include_ptbr_tildes:
            for ch, b in (("ã", 0x40), ("õ", 0x41), ("Ã", 0x42), ("Õ", 0x43)):
                self.char_to_bytes[ch] = bytes([b])
                self.byte_to_char[b] = ch

        # Prefer ASCII apostrophe on decode for readability
        self.byte_to_char[0xB4] = "'"
        # Standard Poké/special tokens
        self.special_single = {
            0x2C: "{SUPER_ER}",
            0x34: "{LV}",
            0x53: "{PK}",
            0x54: "{MN}",
            0x79: "{UP_ARROW}",
            0x7A: "{DOWN_ARROW}",
            0x7B: "{LEFT_ARROW}",
            0x7C: "{RIGHT_ARROW}",
            0x84: "{SUPER_E}",
            0xA0: "{SUPER_RE}",
        }
        self.macro_to_bytes["MN"] = bytes([0x54])
        self.macro_to_bytes["PK"] = bytes([0x53])
        self.macro_to_bytes["PKMN"] = bytes([0x53, 0x54])

    def decode(self, data: bytes, is_battle: bool = False) -> str:
        """Decode 0xFF-terminated GBA bytes into readable UTF-8 with escapes & {TAG}."""
        out = []
        i = 0
        n = len(data)
        while i < n:
            b = data[i]
            if b == 0xFF:
                break
            elif b == 0xFE:
                out.append("\\n")
                i += 1
            elif b == 0xFA:
                out.append("\\l")
                i += 1
            elif b == 0xFB:
                out.append("\\p")
                i += 1
            elif b == 0xFC and i + 1 < n:
                cmd = data[i + 1]
                argc = FC_ARGS.get(cmd, 0)
                chunk = data[i:i + 2 + argc]
                # Check direct macro match (like FONT_SMALL, NAME_END, RESET_FONT)
                if chunk in self.bytes_to_macro:
                    out.append("{" + self.bytes_to_macro[chunk] + "}")
                else:
                    hexargs = " ".join(f"{x:02X}" for x in chunk)
                    out.append(f"{{RAW {hexargs}}}")
                i += 2 + argc
            elif b == 0xFD and i + 1 < n:
                arg = data[i + 1]
                chunk = bytes([0xFD, arg])
                tag = None
                if is_battle:
                    for k, v in self.macro_to_bytes.items():
                        if v == chunk and k.startswith("B_"):
                            tag = k
                            break
                if tag is None:
                    for k, v in self.macro_to_bytes.items():
                        if v == chunk and not k.startswith("B_"):
                            tag = k
                            break
                if tag is None:
                    tag = self.bytes_to_macro.get(chunk)
                if tag:
                    out.append("{" + tag + "}")
                else:
                    out.append(f"{{RAW FD {arg:02X}}}")
                i += 2
            elif b in (0xF8, 0xF9) and i + 1 < n:
                chunk = data[i:i + 2]
                tag = self.bytes_to_macro.get(chunk)
                if tag:
                    out.append("{" + tag + "}")
                else:
                    out.append(f"{{RAW {b:02X} {data[i + 1]:02X}}}")
                i += 2
            elif b == 0xF7 and i + 1 < n:
                out.append(f"{{DYNAMIC 0x{data[i + 1]:02X}}}")
                i += 2
            elif b == 0x53 and i + 1 < n and data[i + 1] == 0x54:
                out.append("{PKMN}")
                i += 2
            elif b == 0x55 and data[i:i + 5] == bytes([0x55, 0x56, 0x57, 0x58, 0x59]):
                out.append("{POKEBLOCK}")
                i += 5
            elif b in self.special_single:
                out.append(self.special_single[b])
                i += 1
            elif b in self.byte_to_char:
                out.append(self.byte_to_char[b])
                i += 1
            else:
                out.append(f"{{RAW {b:02X}}}")
                i += 1
        return "".join(out)

    def encode(self, text: str, append_eos: bool = True) -> bytes:
        """Encode UTF-8 text with \\n \\l \\p and {TAG} into GBA bytes."""
        out = bytearray()
        i = 0
        n = len(text)
        while i < n:
            ch = text[i]
            if ch == "\\" and i + 1 < n:
                nxt = text[i + 1]
                if nxt == "n":
                    out.append(0xFE)
                    i += 2
                    continue
                elif nxt == "l":
                    out.append(0xFA)
                    i += 2
                    continue
                elif nxt == "p":
                    out.append(0xFB)
                    i += 2
                    continue
                elif nxt == "\"":
                    # Not a GBA char unless curly quote
                    raise ValueError(f"Unexpected escaped quote in: {text!r}")
                elif nxt == "\\":
                    raise ValueError(f"Unexpected double backslash in: {text!r}")
            elif ch == "\n":
                out.append(0xFE)
                i += 1
                continue
            elif ch == "{":
                end = text.find("}", i + 1)
                if end < 0:
                    raise ValueError(f"Unclosed '{{' in: {text!r}")
                body = text[i + 1:end].strip()
                if body.startswith("RAW "):
                    for tok in body[4:].split():
                        out.append(int(tok, 16))
                elif body in self.macro_to_bytes:
                    out.extend(self.macro_to_bytes[body])
                else:
                    # Multi-token control code like "COLOR RED" or "PAUSE 20" or "PLAY_SE SE_SAVE"
                    parts = body.split()
                    if parts[0] in self.macro_to_bytes:
                        out.extend(self.macro_to_bytes[parts[0]])
                        for arg in parts[1:]:
                            if arg in self.fc_consts:
                                out.extend(self.fc_consts[arg])
                            elif re.fullmatch(r"0x[0-9A-Fa-f]+", arg):
                                out.append(int(arg, 16))
                            elif arg.isdigit():
                                out.append(int(arg, 10))
                            else:
                                raise ValueError(f"Unknown control code arg {arg!r} in {{{body}}}")
                    else:
                        raise ValueError(f"Unknown tag {{{body}}} in: {text!r}")
                i = end + 1
                continue

            # Regular character
            if ch == "$":
                out.append(0xFF)
                append_eos = False
                i += 1
                continue
            if ch in self.char_to_bytes:
                out.extend(self.char_to_bytes[ch])
                i += 1
                continue
            raise ValueError(f"Character {ch!r} (U+{ord(ch):04X}) not in charmap! Text: {text!r}")

        if append_eos:
            out.append(0xFF)
        return bytes(out)


def load_font_widths(text_c_path=TEXT_C_PATH):
    txt = open(text_c_path, encoding="utf-8").read()
    out = {}
    for key, sym in (("normal", "sFontNormalLatinGlyphWidths"),
                     ("small", "sFontSmallLatinGlyphWidths")):
        m = re.search(sym + r"\[\]\s*=\s*\{([^}]+)\}", txt)
        out[key] = [int(x) for x in re.findall(r"\d+", m.group(1))]
    return out


def extract_control_signature(data: bytes):
    """Return multiset/sorted lists of dynamic placeholders and key FC commands (sound/pause/color/font)."""
    placeholders = []
    fc_cmds = []
    i = 0
    n = len(data)
    while i < n:
        b = data[i]
        if b == 0xFF:
            break
        if b == 0xFD and i + 1 < n:
            placeholders.append((0xFD, data[i + 1]))
            i += 2
        elif b == 0xF7 and i + 1 < n:
            placeholders.append((0xF7, data[i + 1]))
            i += 2
        elif b == 0xFC and i + 1 < n:
            cmd = data[i + 1]
            argc = FC_ARGS.get(cmd, 0)
            # Track sound/music/pause/wait commands that affect script timing
            if cmd in (0x08, 0x09, 0x0A, 0x0B, 0x10, 0x17, 0x18):
                fc_cmds.append(data[i:i + 2 + argc])
            i += 2 + argc
        elif b in (0xF8, 0xF9) and i + 1 < n:
            i += 2
        else:
            i += 1
    return sorted(placeholders), fc_cmds


def measure_lines_px(data: bytes, widths: dict, default_font: str = "normal"):
    """Measure rendered pixel width of each line in GBA-encoded bytes.
    Returns list of (line_px, has_placeholder).
    """
    cur_font = default_font
    wtab = widths[cur_font]
    lines = []
    cur_px = 0
    has_ph = False
    i = 0
    n = len(data)
    while i < n:
        b = data[i]
        if b == 0xFF:
            break
        if b in (0xFE, 0xFA, 0xFB):
            lines.append((cur_px, has_ph))
            cur_px = 0
            has_ph = False
            i += 1
        elif b == 0xFC and i + 1 < n:
            cmd = data[i + 1]
            argc = FC_ARGS.get(cmd, 0)
            if cmd == 0x06 and i + 2 < n:
                fid = data[i + 2]
                cur_font = "small" if fid == 0 else "normal"
                wtab = widths[cur_font]
            elif cmd == 0x07:
                cur_font = default_font
                wtab = widths[cur_font]
            elif cmd == 0x12 and i + 2 < n:  # SKIP to X px
                cur_px = max(cur_px, data[i + 2])
            elif cmd == 0x13 and i + 2 < n:  # CLEAR_TO X px
                cur_px = max(cur_px, data[i + 2])
            i += 2 + argc
        elif b == 0xFD and i + 1 < n:
            has_ph = True
            cur_px += PLACEHOLDER_EST_PX.get(data[i + 1], 36)
            i += 2
        elif b == 0xF8 and i + 1 < n:
            cur_px += KEYPAD_ICON_WIDTHS.get(data[i + 1], 8)
            i += 2
        elif b == 0xF9 and i + 1 < n:
            cur_px += 8
            i += 2
        elif b == 0xF7 and i + 1 < n:
            has_ph = True
            cur_px += 42
            i += 2
        else:
            cur_px += wtab[b] if b < len(wtab) else 6
            i += 1
    lines.append((cur_px, has_ph))
    return lines
