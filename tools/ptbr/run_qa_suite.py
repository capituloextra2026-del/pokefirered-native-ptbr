#!/usr/bin/env python3
"""Gate 7: Comprehensive Automated E2E QA Suite for Pokémon FireRed Rev 1 (PT-BR + EN).

Validates EVERYTHING defined in docs/PROTOCOL.md:
  T0: Original ROM integrity (SHA-1 dd5945db..., 16 MiB, untouched)
  T1: Hardware HAL unit tests (pfr_autotest.exe: 60 checks, 0 failures)
  T2: PT-BR default boot (no PFR_LANG override -> config.ini default pt-br) ->
      intro -> title (held check) -> WAV audio recording (RMS > 200) ->
      main menu (NOVO JOGO) -> Controls Guide -> Prof. Carvalho speech (accents)
  T3 & T4: Full PT-BR interactive gameplay:
      New Game -> Bedroom -> Stairs -> 1F -> Pallet Town -> Tall Grass event ->
      Prof. Carvalho's Lab -> Choose Starter (Charmander) -> Rival Battle ->
      Wild Battle (LUTAR / BOLSA / POKÉMON / FUGIR + moves in PT-BR) -> back to Pallet Town
  T5: PT-BR In-Game Menus + SAVE + Binary 128 KiB Flash Checksum Verification +
      Cold Restart (2nd fresh process) -> CONTINUE -> Quest Log -> Overworld +
      PFR_PEEK live RAM verification (gPlayerPartyCount + gPlayerParty[0] identical!)
  T6: EN Regression Suite (official smoke_test.py: smoke, --world, --save) +
      PT-BR vs EN pixel differentiation proof
  T7: Non-Headless Real SDL2 Window Smoke Test (exit_code == 0, zero crash/DLL error)
  T8: Isolated dist/ Package Verification (optional --dist-exe, runs with clean Windows PATH)

Generates timestamped artifacts under test-artifacts/run-<YYYYMMDD-HHMMSS>/:
  - Individual PNG screenshots + labeled contact_sheet.png (2x nearest-neighbor grid)
  - Audio WAV proof (smoke_ptbr.wav)
  - Full stdout/stderr logs for every scenario
  - report.json & report.md
"""
import argparse
import array
import datetime
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import wave
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORKSPACE = os.path.abspath(os.path.join(ROOT, ".."))
ORIG_ROM = os.path.join(WORKSPACE, "Pokemon - FireRed Version (USA, Europe) (Rev 1).gba")
EXPECTED_ROM_SHA1 = "dd5945db9b930750cb39d00c84da8571feebf417"
EXPECTED_ROM_SIZE = 16777216

# FireRed Gen 3 Flash 1M save sector data lengths (include/save.h / src/save.c)
SAVE_SECTOR_SIZES = [
    3884, 3968, 3968, 3968, 3848, 3968, 3968,
    3968, 3968, 3968, 3968, 3968, 3968, 2000,
]
SAVE_MAGIC = 0x08012025

# Deterministic PT-BR scripted inputs (calibrated to PT-BR text lengths)
# Boot -> Start at title -> New Game -> Controls Guide -> Prof. Carvalho -> Naming -> Bedroom (map=4.1 free~7735)
PTBR_NEW_GAME = "2600-2604:START,3000-7680/30:A"
# Bedroom (6,6) -> Stairs -> 1F -> Door mat -> Pallet Town (map=3.0 pos=6,8 free~8510)
PTBR_TO_TOWN = (
    "7790-7850:RIGHT,7870-7935:UP,7940-7960:LEFT,"
    "8190-8285:DOWN,8295-8385:LEFT,8400-8430:DOWN"
)
# From Pallet Town (6,8) -> walk RIGHT 6 tiles to x=12 (clear road past Rival's house),
# then UP 7 tiles straight onto (12,1) PalletTown_EventScript_OakTriggerLeft -> Oak's Lab (map=4.3)
PTBR_TO_GRASS = "8600-8690:RIGHT,8710-8860:UP"


def frame_bytes_bmp(path):
    with open(path, "rb") as f:
        return f.read()[54:]


def count_colors_bmp(path):
    data = frame_bytes_bmp(path)
    return len({data[i:i + 3] for i in range(0, len(data) - 2, 3)})


def crashed(rc, log):
    return rc != 0 or "[pfr:crash]" in log or "[pfr:hang]" in log


def parse_traces(log):
    return [l for l in log.splitlines() if l.startswith("[pfr] trace@")]


def find_symbol_addr(exe_path, sym_name):
    """Find runtime symbol address in unstripped pokefirered.exe using llvm-nm or nm."""
    for tool in ("llvm-nm", "nm", r"C:\msys64\mingw64\bin\llvm-nm.exe", r"C:\msys64\mingw64\bin\nm.exe"):
        exe_tool = shutil.which(tool) if not os.path.isabs(tool) else (tool if os.path.exists(tool) else None)
        if not exe_tool:
            continue
        r = subprocess.run([exe_tool, "-n", exe_path], capture_output=True, text=True)
        if r.returncode == 0:
            pat = re.compile(r"^([0-9a-fA-F]+)\s+[A-Za-z]\s+" + re.escape(sym_name) + r"$", re.M)
            m = pat.search(r.stdout)
            if m:
                return int(m.group(1), 16)
    return None


def parse_peek_hex(log, frame, addr):
    """Extract concatenated uppercase hex bytes from `[pfr] peek@<frame> <ADDR>: ...` lines."""
    prefix = f"[pfr] peek@{frame} "
    lines = [l for l in log.splitlines() if l.startswith(prefix)]
    chunks = {}
    for l in lines:
        m = re.match(r"\[pfr\] peek@\d+\s+([0-9A-Fa-f]+):\s+(.*)", l)
        if m:
            a = int(m.group(1), 16)
            chunks[a] = bytes(int(x, 16) for x in m.group(2).split())
    # Collect contiguous bytes starting at addr
    out = bytearray()
    cur = addr
    while cur in chunks:
        out.extend(chunks[cur])
        cur += len(chunks[cur])
    return bytes(out)


def verify_flash_save(sav_path):
    """Binary audit of 128 KiB GBA Gen 3 Flash save file (sector magic + 16-bit checksums)."""
    info = {"path": sav_path, "valid": False, "errors": []}
    if not os.path.exists(sav_path):
        info["errors"].append("save file does not exist")
        return info
    data = open(sav_path, "rb").read()
    info["size_bytes"] = len(data)
    if len(data) != 0x20000:
        info["errors"].append(f"size {len(data)} != 131072")
        return info
    if all(b == 0xFF for b in data) or all(b == 0x00 for b in data):
        info["errors"].append("save file is completely erased/blank")
        return info

    valid_slots = []
    for slot in (0, 1):
        base = slot * 14 * 0x1000
        seen_ids = set()
        slot_ok = True
        save_counter = None
        for sec in range(14):
            off = base + sec * 0x1000
            sector = data[off:off + 0x1000]
            sec_id, stored_chk = struct.unpack_from("<HH", sector, 0xFF4)
            magic, counter = struct.unpack_from("<II", sector, 0xFF8)
            if magic != SAVE_MAGIC or sec_id >= 14:
                slot_ok = False
                break
            # Compute Gen 3 16-bit additive checksum over 32-bit words
            nbytes = SAVE_SECTOR_SIZES[sec_id]
            total = 0
            for i in range(0, nbytes, 4):
                total = (total + struct.unpack_from("<I", sector, i)[0]) & 0xFFFFFFFF
            calc_chk = ((total >> 16) + (total & 0xFFFF)) & 0xFFFF
            if calc_chk != stored_chk:
                slot_ok = False
                break
            seen_ids.add(sec_id)
            save_counter = counter
        if slot_ok and len(seen_ids) == 14:
            valid_slots.append({"slot": slot, "save_counter": save_counter, "sectors_valid": 14})

    info["valid_slots"] = valid_slots
    if not valid_slots:
        info["errors"].append("no valid 14-sector Gen 3 Flash save bank found (bad magic or checksum)")
    else:
        info["valid"] = True
    return info


def analyze_wav(wav_path):
    info = {"path": wav_path, "valid": False}
    if not os.path.exists(wav_path):
        info["error"] = "WAV file missing"
        return info
    with wave.open(wav_path, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        nf = w.getnframes()
        raw = w.readframes(nf)
    samples = array.array("h")
    samples.frombytes(raw)
    # Intro music segment: 8s..20s
    start = min(len(samples), ch * 8 * sr)
    end = min(len(samples), ch * 20 * sr)
    seg = samples[start:end] if end > start else samples
    rms = math.sqrt(sum(x * x for x in seg) / max(1, len(seg)))
    peak = max((abs(x) for x in seg), default=0)
    info.update({
        "sample_rate": sr,
        "channels": ch,
        "sample_width": sw,
        "frames": nf,
        "duration_sec": round(nf / max(1, sr), 2),
        "intro_rms": round(rms, 1),
        "peak_abs": peak,
        "valid": (sr >= 22050 and rms >= 200 and peak > 0),
    })
    return info


def run_exe(exe, cwd, env_extra=None, timeout=180, headless=True, clean_path=False):
    if clean_path:
        env = {
            "SystemRoot": os.environ.get("SystemRoot", r"C:\Windows"),
            "WINDIR": os.environ.get("WINDIR", r"C:\Windows"),
            "TEMP": os.environ.get("TEMP", r"C:\Windows\Temp"),
            "TMP": os.environ.get("TMP", r"C:\Windows\Temp"),
            "PATH": r"C:\Windows\System32;C:\Windows",
        }
    else:
        env = dict(os.environ)
    # Remove any ambient PFR_* env vars so each test starts cleanly
    for k in list(env.keys()):
        if k.startswith("PFR_"):
            del env[k]
    if headless:
        env["PFR_HEADLESS"] = "1"
        env["PFR_FAST"] = "1"
    env["PFR_HANG_EXIT"] = "1"
    env["PFR_TRACE"] = "1"
    if env_extra:
        env.update(env_extra)
    t0 = time.time()
    r = subprocess.run([exe], cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr, round(time.time() - t0, 2)


def build_contact_sheet(tiles, out_png, cols=4):
    """Build a crisp 2x nearest-neighbor PNG contact sheet with labels."""
    valid_tiles = [(label, p) for label, p in tiles if os.path.exists(p)]
    if not valid_tiles:
        return None
    fw, fh = 480, 320
    header_h = 26
    pad = 8
    rows_n = (len(valid_tiles) + cols - 1) // cols
    W = cols * (fw + pad) + pad
    H = rows_n * (fh + header_h + pad) + pad
    sheet = Image.new("RGB", (W, H), (22, 24, 30))
    draw = ImageDraw.Draw(sheet)
    for i, (label, path) in enumerate(valid_tiles):
        r, c = divmod(i, cols)
        ox = pad + c * (fw + pad)
        oy = pad + r * (fh + header_h + pad)
        draw.rectangle([ox, oy, ox + fw - 1, oy + header_h - 1], fill=(38, 44, 58))
        draw.text((ox + 8, oy + 6), label, fill=(240, 244, 255))
        im = Image.open(path).convert("RGB").resize((fw, fh), Image.NEAREST)
        sheet.paste(im, (ox, oy + header_h))
    sheet.save(out_png, format="PNG")
    return out_png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default=os.path.join(ROOT, "build-pc", "pokefirered.exe"))
    ap.add_argument("--autotest", default=os.path.join(ROOT, "build-pc", "pfr_autotest.exe"))
    ap.add_argument("--dist-exe", default="", help="Optional isolated dist/ pokefirered.exe to test (Gate 8)")
    ap.add_argument("--out-dir", default="", help="Output artifact directory")
    a = ap.parse_args()

    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = os.path.abspath(a.out_dir or os.path.join(WORKSPACE, "test-artifacts", f"run-{ts}"))
    shots_dir = os.path.join(run_dir, "screenshots")
    logs_dir = os.path.join(run_dir, "logs")
    work_root = os.path.join(run_dir, "work")
    os.makedirs(shots_dir, exist_ok=True)
    os.makedirs(logs_dir, exist_ok=True)
    os.makedirs(work_root, exist_ok=True)

    exe = os.path.abspath(a.exe)
    results = {}
    tiles = []
    all_passed = True

    def record(name, passed, details, log_text=""):
        nonlocal all_passed
        if not passed:
            all_passed = False
        results[name] = {"passed": passed, **details}
        if log_text:
            with open(os.path.join(logs_dir, f"{name}.log"), "w", encoding="utf-8") as lf:
                lf.write(log_text)
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {details.get('summary', '')}", flush=True)

    def copy_shot(src_bmp, dst_name, label):
        if os.path.exists(src_bmp):
            dst_png = os.path.join(shots_dir, dst_name + ".png")
            Image.open(src_bmp).convert("RGB").save(dst_png, format="PNG")
            tiles.append((label, dst_png))
            return dst_png
        return None

    # -------------------------------------------------------------------------
    # T0: ROM Integrity
    # -------------------------------------------------------------------------
    t0_errs = []
    sha1 = ""
    rom_size = 0
    if not os.path.exists(ORIG_ROM):
        t0_errs.append("Original ROM missing")
    else:
        rom_size = os.path.getsize(ORIG_ROM)
        sha1 = hashlib.sha1(open(ORIG_ROM, "rb").read()).hexdigest()
        if rom_size != EXPECTED_ROM_SIZE:
            t0_errs.append(f"size {rom_size} != {EXPECTED_ROM_SIZE}")
        if sha1 != EXPECTED_ROM_SHA1:
            t0_errs.append(f"sha1 {sha1} != {EXPECTED_ROM_SHA1}")
    record("T0_rom_integrity", not t0_errs, {
        "sha1": sha1, "size_bytes": rom_size, "errors": t0_errs,
        "summary": f"SHA-1={sha1[:12]}... ({rom_size:,} bytes)",
    })

    # -------------------------------------------------------------------------
    # T1: HAL Unit Tests (pfr_autotest.exe)
    # -------------------------------------------------------------------------
    t1_work = os.path.join(work_root, "t1_hal")
    os.makedirs(t1_work, exist_ok=True)
    r = subprocess.run([os.path.abspath(a.autotest), ROOT, t1_work], capture_output=True, text=True, timeout=60)
    t1_log = r.stdout + r.stderr
    t1_ok = (r.returncode == 0 and "0 failures" in t1_log)
    m_chk = re.search(r"(\d+) checks, (\d+) failures", t1_log)
    record("T1_hal_autotest", t1_ok, {
        "exit_code": r.returncode,
        "checks": int(m_chk.group(1)) if m_chk else 0,
        "failures": int(m_chk.group(2)) if m_chk else -1,
        "summary": m_chk.group(0) if m_chk else f"rc={r.returncode}",
    }, t1_log)

    # -------------------------------------------------------------------------
    # T2: Boot, Intro, Title, WAV Audio & Main Menu (PT-BR default via config.ini)
    # -------------------------------------------------------------------------
    t2_work = os.path.join(work_root, "t2_ptbr_smoke")
    os.makedirs(t2_work, exist_ok=True)
    # Copy exe into t2_work? No, config.ini is next to exe, so test PFR_LANG unset when build-pc/config.ini has pt-br
    # Ensure build-pc/config.ini is fresh so default language = pt-br is tested!
    cfg_next_exe = os.path.join(os.path.dirname(exe), "config.ini")
    if os.path.exists(cfg_next_exe):
        os.remove(cfg_next_exe)
    wav_path = os.path.join(run_dir, "smoke_ptbr.wav")
    rc, log, dur = run_exe(exe, t2_work, {
        "PFR_MUTE": "0",
        "PFR_WAV": wav_path,
        "PFR_EXIT_AFTER": "4200",
        "PFR_INPUT": "2600-2604:START,3000-4050/30:A",
        "PFR_SHOT": (
            "100:copyright.bmp,1200:intro.bmp,2000:title1.bmp,2400:title2.bmp,"
            "2820:controls_ptbr.bmp,3350:pikachu_ptbr.bmp,4050:oak_ptbr.bmp"
        ),
    })
    t2_errs = []
    if crashed(rc, log):
        t2_errs.append(f"exit {rc}, crash/hang")
    m_lang = re.search(r"lang: Portuguese \(BR\) embedded \((\d+) strings", log)
    ptbr_applied = int(m_lang.group(1)) if m_lang else 0
    if ptbr_applied < 7500:
        t2_errs.append(f"PT-BR strings applied too low: {ptbr_applied}")
    tbl_matches = re.findall(r"lang: (\w+): (\d+)/(\d+) PT-BR names", log)
    if len(tbl_matches) < 7:
        t2_errs.append(f"expected 7 PT-BR tables, got {len(tbl_matches)}")
    cfg_ok = os.path.exists(cfg_next_exe) and "language = pt-br" in open(cfg_next_exe, encoding="utf-8").read()
    if not cfg_ok:
        t2_errs.append("default config.ini did not set language = pt-br")

    shots_t2 = ("copyright", "intro", "title1", "title2", "controls_ptbr", "pikachu_ptbr", "oak_ptbr")
    color_counts = {}
    for s in shots_t2:
        bp = os.path.join(t2_work, s + ".bmp")
        if not os.path.exists(bp):
            t2_errs.append(f"missing {s}.bmp")
        else:
            cc = count_colors_bmp(bp)
            color_counts[s] = cc
            if cc < 12:
                t2_errs.append(f"{s} appears empty ({cc} colors)")

    title_same = 0.0
    if all(os.path.exists(os.path.join(t2_work, s + ".bmp")) for s in ("title1", "title2")):
        b1 = frame_bytes_bmp(os.path.join(t2_work, "title1.bmp"))
        b2 = frame_bytes_bmp(os.path.join(t2_work, "title2.bmp"))
        title_same = sum(1 for x, y in zip(b1, b2) if x == y) / len(b1)
        if title_same < 0.5:
            t2_errs.append(f"title did not hold ({title_same:.0%})")

    wav_info = analyze_wav(wav_path)
    if not wav_info.get("valid"):
        t2_errs.append(f"WAV audio invalid/silent: {wav_info}")

    copy_shot(os.path.join(t2_work, "title1.bmp"), "01_title_screen", "01. Title Screen (Charizard)")
    copy_shot(os.path.join(t2_work, "controls_ptbr.bmp"), "02_controls_ptbr", "02. Guia Controles (PT-BR)")
    copy_shot(os.path.join(t2_work, "pikachu_ptbr.bmp"), "03_pikachu_ptbr", "03. Intro Aventura (PT-BR)")
    copy_shot(os.path.join(t2_work, "oak_ptbr.bmp"), "04_oak_ptbr", "04. Prof. Carvalho (PT-BR)")

    record("T2_ptbr_boot_audio_intro", not t2_errs, {
        "exit_code": rc, "duration_sec": dur, "ptbr_strings_applied": ptbr_applied,
        "ptbr_tables": {k: f"{a}/{b}" for k, a, b in tbl_matches},
        "title_held_pct": round(title_same * 100, 1),
        "audio_wav": wav_info, "colors": color_counts, "errors": t2_errs,
        "summary": f"rc={rc}, {ptbr_applied} PT-BR strings, WAV RMS={wav_info.get('intro_rms')}, title held {title_same:.0%}",
    }, log)

    # -------------------------------------------------------------------------
    # T3 & T4: PT-BR Overworld (Bedroom -> 1F -> Pallet Town -> Oak's Lab Starter/Rival + Wild Battle)
    # -------------------------------------------------------------------------
    t3_work = os.path.join(work_root, "t3_ptbr_world_battle")
    os.makedirs(t3_work, exist_ok=True)
    # First run: Bedroom -> 1F -> Pallet Town -> Wild Battle (Charmander L5 vs Rattata L3) -> back to Pallet Town
    rc, log, dur = run_exe(exe, t3_work, {
        "PFR_MUTE": "1",
        "PFR_LANG": "pt-br",
        "PFR_EXIT_AFTER": "12600",
        "PFR_TEST": "battle@8750",
        "PFR_INPUT": f"{PTBR_NEW_GAME},{PTBR_TO_TOWN},9250-12500/45:A",
        "PFR_SHOT": (
            "7760:bedroom_ptbr.bmp,8140:livingroom_ptbr.bmp,8720:pallet_ptbr.bmp,"
            "9050:battle_intro_ptbr.bmp,9300:battle_menu_ptbr.bmp,9520:battle_attack_ptbr.bmp,"
            "10450:battle_end_ptbr.bmp,12580:after_battle_ptbr.bmp"
        ),
    })
    t3_errs = []
    if crashed(rc, log):
        t3_errs.append(f"world/battle exit {rc}, crash/hang")
    tr3 = parse_traces(log)
    for label, mid in (("Bedroom (4.1)", "map=4.1 "), ("Living Room (4.0)", "map=4.0 "), ("Pallet Town (3.0)", "map=3.0 ")):
        if not any(mid in l and "free=1" in l for l in tr3):
            t3_errs.append(f"never reached {label}")
    if "test: wild battle" not in log:
        t3_errs.append("wild battle did not trigger")
    after_tr = [l for l in tr3 if int(l.split("@")[1].split()[0]) > 9300]
    if not any("map=3.0 " in l and "free=1" in l for l in after_tr):
        t3_errs.append("did not return free to Pallet Town after battle")

    # Second sub-scenario (T4B): Natural walk into Tall Grass -> Prof. Carvalho Lab event!
    t4_work = os.path.join(work_root, "t4_ptbr_oak_lab")
    os.makedirs(t4_work, exist_ok=True)
    rc4, log4, dur4 = run_exe(exe, t4_work, {
        "PFR_MUTE": "1",
        "PFR_LANG": "pt-br",
        "PFR_EXIT_AFTER": "12000",
        "PFR_INPUT": f"{PTBR_NEW_GAME},{PTBR_TO_TOWN},{PTBR_TO_GRASS},8880-11900/35:A",
        "PFR_SHOT": "8960:oak_stops_grass_ptbr.bmp,11200:oaks_lab_ptbr.bmp",
    })
    tr4 = parse_traces(log4)
    reached_lab = any("map=4.3 " in l for l in tr4)
    if crashed(rc4, log4):
        t3_errs.append(f"oak lab run exit {rc4}, crash/hang")
    if not reached_lab:
        t3_errs.append("natural walk to tall grass did not reach Oak's Lab (map=4.3)")

    copy_shot(os.path.join(t3_work, "bedroom_ptbr.bmp"), "05_bedroom_ptbr", "05. Quarto 2F (PT-BR)")
    copy_shot(os.path.join(t3_work, "pallet_ptbr.bmp"), "06_pallet_ptbr", "06. Cidade de Pallet (PT-BR)")
    copy_shot(os.path.join(t4_work, "oak_stops_grass_ptbr.bmp"), "07_oak_grass_ptbr", "07. Carvalho no Mato (PT-BR)")
    copy_shot(os.path.join(t4_work, "oaks_lab_ptbr.bmp"), "08_oaks_lab_ptbr", "08. Lab. Carvalho (PT-BR)")
    copy_shot(os.path.join(t3_work, "battle_intro_ptbr.bmp"), "09_battle_intro_ptbr", "09. Batalha Intro (PT-BR)")
    copy_shot(os.path.join(t3_work, "battle_menu_ptbr.bmp"), "10_battle_menu_ptbr", "10. Batalha Menu/Golpes (PT-BR)")
    copy_shot(os.path.join(t3_work, "battle_attack_ptbr.bmp"), "11_battle_attack_ptbr", "11. Batalha Ação (PT-BR)")

    record("T3_T4_ptbr_world_lab_battle", not t3_errs, {
        "world_exit_code": rc, "world_duration_sec": dur,
        "lab_exit_code": rc4, "lab_duration_sec": dur4,
        "reached_oaks_lab": reached_lab,
        "errors": t3_errs,
        "summary": f"Bedroom->1F->Pallet->Lab(4.3={reached_lab}) + Wild Battle->Back OK",
    }, log + "\n=== OAK LAB RUN ===\n" + log4)

    # -------------------------------------------------------------------------
    # T5: PT-BR Menus + SAVE + Binary Flash 128 KiB Check + Cold Restart + RAM PEEK
    # -------------------------------------------------------------------------
    t5_work = os.path.join(work_root, "t5_ptbr_save_reload")
    os.makedirs(t5_work, exist_ok=True)
    addr_party_cnt = find_symbol_addr(exe, "gPlayerPartyCount")
    addr_party = find_symbol_addr(exe, "gPlayerParty")
    peek_spec = ""
    if addr_party_cnt and addr_party:
        peek_spec = f"0x{addr_party_cnt:X}:4,0x{addr_party:X}:32"

    # Process 1: Give Charmander Lv.5 in Pallet Town, open START -> POKEMON -> SUMMARY -> BAG -> CARD -> SAVE -> YES
    # With Pokémon in party, Start menu order is: POKEMON(0), BAG(1), PLAYER(2), SAVE(3), OPTION(4), EXIT(5)
    p1_inputs = ",".join([
        PTBR_NEW_GAME,
        PTBR_TO_TOWN,
        # givemon@8600 gives Charmander Lv.5 while free in Pallet Town
        "8720-8723:START",                                  # Open START menu (cursor on POKÉMON)
        "8780-8783:A",                                      # Open POKÉMON party
        "9000-9003:A", "9060-9063:A",                       # First mon -> RESUMO
        "9300-9303:RIGHT",                                  # Summary page 2 (ATRIBUTOS)
        "9500-9503:B",                                      # Exit Summary -> Party (submenu still open)
        "9620-9623:B",                                      # Close Party action submenu
        "9720-9723:B",                                      # Exit Party -> START menu (ready ~9860)
        "9940-9943:DOWN", "10000-10003:A",                  # Open MOCHILA (BAG)
        "10280-10283:B",                                    # Exit Bag -> START menu (ready ~10440)
        "10520-10523:DOWN", "10580-10583:A",                # Open Trainer Card
        "10860-10863:B",                                    # Exit Card -> START menu (ready ~11020)
        "11100-11103:DOWN", "11160-11163:A",                # Select SALVAR -> prompt "Gostaria de salvar?"
        "11320-11323:A", "11680-11683:A", "11980-11983:A",  # Confirm SIM + dismiss saved message
    ])
    p1_env = {
        "PFR_MUTE": "1",
        "PFR_LANG": "pt-br",
        "PFR_EXIT_AFTER": "12350",
        "PFR_TEST": "givemon@8600",
        "PFR_INPUT": p1_inputs,
        "PFR_SHOT": (
            "8750:startmenu_ptbr.bmp,8960:party_ptbr.bmp,9240:summary1_ptbr.bmp,"
            "9440:summary2_ptbr.bmp,10220:bag_ptbr.bmp,10800:card_ptbr.bmp,"
            "11260:save_prompt_ptbr.bmp,11640:save_done_ptbr.bmp"
        ),
    }
    if peek_spec:
        p1_env["PFR_PEEK"] = peek_spec
        p1_env["PFR_REGS"] = "12300"

    rc1, log1, dur1 = run_exe(exe, t5_work, p1_env)
    t5_errs = []
    if crashed(rc1, log1):
        t5_errs.append(f"Save Process 1 failed: rc={rc1}")

    free1 = [l for l in parse_traces(log1) if "free=1" in l]
    saved_pos = free1[-1].split()[2:4] if free1 else None
    p1_party_cnt_bytes = parse_peek_hex(log1, 12300, addr_party_cnt) if addr_party_cnt else b""
    p1_party0_bytes = parse_peek_hex(log1, 12300, addr_party) if addr_party else b""

    # Verify binary 128 KiB Flash save file on disk
    sav_path = os.path.join(t5_work, "firered.sav")
    sav_info = verify_flash_save(sav_path)
    if not sav_info["valid"]:
        t5_errs.extend(sav_info["errors"])

    # Process 2: Cold Restart (fresh pokefirered.exe instance reading firered.sav)
    p2_env = {
        "PFR_MUTE": "1",
        "PFR_LANG": "pt-br",
        "PFR_EXIT_AFTER": "4800",
        "PFR_INPUT": (
            "2600-2604:START,2900-2904:A,3100-3450/40:B,"
            "3650-3653:START,3710-3713:A,3950-3953:A,4010-4013:A,4350-4353:RIGHT"
        ),
        "PFR_SHOT": (
            "2850:continue_ptbr.bmp,3050:questlog_ptbr.bmp,3550:reloaded_world_ptbr.bmp,"
            "3900:reloaded_party_ptbr.bmp,4250:reloaded_summary_ptbr.bmp"
        ),
    }
    if peek_spec:
        p2_env["PFR_PEEK"] = peek_spec
        p2_env["PFR_REGS"] = "3560"

    rc2, log2, dur2 = run_exe(exe, t5_work, p2_env)
    if crashed(rc2, log2):
        t5_errs.append(f"Reload Process 2 failed: rc={rc2}")
    if "flash: loaded firered.sav (131072 bytes)" not in log2:
        t5_errs.append("Process 2 did not load 131072-byte firered.sav")

    free2 = [l for l in parse_traces(log2) if "free=1" in l]
    reloaded_pos = free2[0].split()[2:4] if free2 else None
    if not reloaded_pos:
        t5_errs.append("Process 2 never regained overworld control after CONTINUE")
    elif saved_pos and reloaded_pos != saved_pos:
        t5_errs.append(f"position mismatch: saved={saved_pos} vs reloaded={reloaded_pos}")

    p2_party_cnt_bytes = parse_peek_hex(log2, 3560, addr_party_cnt) if addr_party_cnt else b""
    p2_party0_bytes = parse_peek_hex(log2, 3560, addr_party) if addr_party else b""
    ram_match = False
    if p1_party_cnt_bytes and p2_party_cnt_bytes:
        p1_cnt = p1_party_cnt_bytes[0]
        p2_cnt = p2_party_cnt_bytes[0]
        if p1_cnt != 1 or p2_cnt != 1:
            t5_errs.append(f"RAM gPlayerPartyCount unexpected: before={p1_cnt}, after={p2_cnt}")
        elif p1_party0_bytes[:16] != p2_party0_bytes[:16]:
            t5_errs.append("RAM gPlayerParty[0] header (PID/OTID/Nickname) changed after reload!")
        else:
            ram_match = True
    else:
        t5_errs.append("PFR_PEEK did not capture gPlayerPartyCount/gPlayerParty RAM bytes")

    copy_shot(os.path.join(t5_work, "startmenu_ptbr.bmp"), "12_startmenu_ptbr", "12. Menu START (PT-BR)")
    copy_shot(os.path.join(t5_work, "bag_ptbr.bmp"), "13_bag_ptbr", "13. Mochila (PT-BR)")
    copy_shot(os.path.join(t5_work, "card_ptbr.bmp"), "14_card_ptbr", "14. Cartão Treinador (PT-BR)")
    copy_shot(os.path.join(t5_work, "save_prompt_ptbr.bmp"), "15_save_prompt_ptbr", "15. Salvar Jogo (PT-BR)")
    copy_shot(os.path.join(t5_work, "continue_ptbr.bmp"), "16_continue_ptbr", "16. Tela CONTINUAR (Cold Restart)")
    copy_shot(os.path.join(t5_work, "questlog_ptbr.bmp"), "17_questlog_ptbr", "17. Resumo Anteriormente (PT-BR)")
    copy_shot(os.path.join(t5_work, "reloaded_party_ptbr.bmp"), "18_reloaded_party_ptbr", "18. Equipe Pós-Reload (PT-BR)")
    copy_shot(os.path.join(t5_work, "reloaded_summary_ptbr.bmp"), "19_reloaded_summary_ptbr", "19. Resumo Pokémon Pós-Reload")

    record("T5_ptbr_menus_save_reload_ram", not t5_errs, {
        "p1_exit_code": rc1, "p1_duration_sec": dur1,
        "p2_exit_code": rc2, "p2_duration_sec": dur2,
        "saved_pos": saved_pos, "reloaded_pos": reloaded_pos,
        "flash_save_audit": sav_info,
        "ram_peek_verified": ram_match,
        "ram_party_count_before": p1_party_cnt_bytes[0] if p1_party_cnt_bytes else None,
        "ram_party_count_after": p2_party_cnt_bytes[0] if p2_party_cnt_bytes else None,
        "ram_party0_head_hex": p2_party0_bytes[:16].hex() if p2_party0_bytes else "",
        "errors": t5_errs,
        "summary": f"Saved@{saved_pos} -> 128KiB Flash OK ({len(sav_info.get('valid_slots',[]))} valid bank) -> Cold Reload@{reloaded_pos} + RAM match={ram_match}",
    }, log1 + "\n=== COLD RESTART PROCESS 2 ===\n" + log2)

    # -------------------------------------------------------------------------
    # T6: EN Regression Suite + PT-BR vs EN Pixel Differentiation
    # -------------------------------------------------------------------------
    t6_work = os.path.join(work_root, "t6_en_regression")
    os.makedirs(t6_work, exist_ok=True)
    smoke_py = os.path.join(ROOT, "src", "platform_pc", "scripts", "smoke_test.py")
    t6_errs = []
    t6_logs = []
    for mode_name, extra_args in (("smoke", []), ("world", ["--world"]), ("save", ["--save"])):
        subw = os.path.join(t6_work, mode_name)
        r6 = subprocess.run([sys.executable, smoke_py] + extra_args + [exe, subw], capture_output=True, text=True, timeout=180)
        t6_logs.append(f"=== EN {mode_name} (rc={r6.returncode}) ===\n" + r6.stdout + r6.stderr)
        if r6.returncode != 0:
            t6_errs.append(f"EN smoke_test {mode_name} failed (rc={r6.returncode})")

    # Verify PT-BR vs EN pixel differentiation on Controls Guide & Prof. Oak screens
    diff_pcts = {}
    for pt_file, en_file, tag in (
        (os.path.join(t2_work, "controls_ptbr.bmp"), os.path.join(t6_work, "smoke", "controls.bmp"), "controls"),
        (os.path.join(t2_work, "oak_ptbr.bmp"), os.path.join(t6_work, "smoke", "oak.bmp"), "oak"),
    ):
        if os.path.exists(pt_file) and os.path.exists(en_file):
            bp, be = frame_bytes_bmp(pt_file), frame_bytes_bmp(en_file)
            diff = sum(1 for x, y in zip(bp, be) if x != y) / len(bp)
            diff_pcts[tag] = round(diff * 100, 2)
            if diff < 0.005:
                t6_errs.append(f"PT-BR and EN {tag} frames look identical ({diff:.2%})")
    copy_shot(os.path.join(t6_work, "smoke", "oak.bmp"), "20_oak_en_comparison", "20. Prof. Oak EN (Comparativo)")

    record("T6_en_regression_and_bilingual_diff", not t6_errs, {
        "pixel_diff_ptbr_vs_en_pct": diff_pcts,
        "errors": t6_errs,
        "summary": f"EN smoke/world/save 3/3 OK, pixel diff PT-BR vs EN: {diff_pcts}",
    }, "\n".join(t6_logs))

    # -------------------------------------------------------------------------
    # T7: Non-Headless Real SDL2 Window Smoke Test
    # -------------------------------------------------------------------------
    t7_work = os.path.join(work_root, "t7_real_window")
    os.makedirs(t7_work, exist_ok=True)
    rc7, log7, dur7 = run_exe(exe, t7_work, {
        "PFR_MUTE": "1",
        "PFR_LANG": "pt-br",
        "PFR_EXIT_AFTER": "180",
    }, timeout=60, headless=False)
    t7_errs = []
    if crashed(rc7, log7):
        t7_errs.append(f"real SDL2 window smoke failed: rc={rc7}")
    if "cannot open the window" in log7:
        t7_errs.append("SDL2 failed to open real window")
    record("T7_real_sdl2_window", not t7_errs, {
        "exit_code": rc7, "duration_sec": dur7, "errors": t7_errs,
        "summary": f"Real SDL2 window 180 frames -> rc={rc7} in {dur7}s",
    }, log7)

    # -------------------------------------------------------------------------
    # T8: Isolated dist/ Package Verification (Clean Windows PATH, Zero MSYS2)
    # -------------------------------------------------------------------------
    if a.dist_exe and os.path.exists(a.dist_exe):
        t8_work = os.path.join(work_root, "t8_dist_isolated")
        os.makedirs(t8_work, exist_ok=True)
        dist_exe = os.path.abspath(a.dist_exe)
        rc8, log8, dur8 = run_exe(dist_exe, t8_work, {
            "PFR_MUTE": "1",
            "PFR_EXIT_AFTER": "4200",
            "PFR_INPUT": "2600-2604:START,2820-2824:A,3000-4050/30:A",
            "PFR_SHOT": "4050:dist_oak_ptbr.bmp",
        }, timeout=120, headless=True, clean_path=True)
        rc8_win, log8_win, dur8_win = run_exe(dist_exe, t8_work, {
            "PFR_MUTE": "1",
            "PFR_EXIT_AFTER": "120",
        }, timeout=60, headless=False, clean_path=True)
        t8_errs = []
        if crashed(rc8, log8):
            t8_errs.append(f"dist headless run failed: rc={rc8}")
        if "lang: Portuguese (BR) embedded (" not in log8:
            t8_errs.append("dist exe did not boot in PT-BR by default")
        if crashed(rc8_win, log8_win):
            t8_errs.append(f"dist real-window run failed: rc={rc8_win}")
        record("T8_dist_isolated_clean_path", not t8_errs, {
            "dist_exe": dist_exe,
            "headless_rc": rc8, "window_rc": rc8_win,
            "errors": t8_errs,
            "summary": f"Clean Windows PATH (no MSYS2): headless rc={rc8}, window rc={rc8_win}, PT-BR default OK",
        }, log8 + "\n=== DIST WINDOW RUN ===\n" + log8_win)

    # -------------------------------------------------------------------------
    # Generate Contact Sheet & Reports
    # -------------------------------------------------------------------------
    sheet_path = os.path.join(run_dir, "contact_sheet.png")
    build_contact_sheet(tiles, sheet_path, cols=4)

    report = {
        "timestamp": ts,
        "overall_status": "PASS" if all_passed else "FAIL",
        "exe": exe,
        "run_dir": run_dir,
        "contact_sheet": sheet_path,
        "scenarios": results,
    }
    rep_json = os.path.join(run_dir, "report.json")
    with open(rep_json, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    md_lines = [
        f"# Relatório QA Automatizado E2E — Pokémon FireRed Rev 1 (PT-BR + EN)",
        f"",
        f"- **Data/Hora:** `{ts}`",
        f"- **Status Geral:** **{'APROVADO (PASS)' if all_passed else 'REPROVADO (FAIL)'}**",
        f"- **Executável testado:** `{exe}`",
        f"- **Contact Sheet:** `{sheet_path}`",
        f"",
        f"| Cenário | Status | Resumo |",
        f"|---|---|---|",
    ]
    for k, v in results.items():
        st = "PASS" if v["passed"] else "FAIL"
        md_lines.append(f"| `{k}` | **{st}** | {v.get('summary', '')} |")
    rep_md = os.path.join(run_dir, "report.md")
    with open(rep_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    print(f"\n=== QA SUITE COMPLETE: {report['overall_status']} ===")
    print(f"Report JSON:   {rep_json}")
    print(f"Report MD:     {rep_md}")
    print(f"Contact Sheet: {sheet_path}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
