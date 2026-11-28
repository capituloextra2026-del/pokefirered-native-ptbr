#!/usr/bin/env python3
"""Single-command on-demand pipeline (Protocol Gates 0..8):
  1. Gate 4: Verify/refresh PT-BR font proof (patch_fonts.py --proof)
  2. Gate 6: Static PT-BR Audit (audit_ptbr.py)
  3. Gate 5: Compile embedded PT-BR pack (build_ptbr_pack.py)
  4. Gate 2: Incremental CMake/Ninja build of pokefirered.exe (Rev 1)
  5. Gate 8: Package standalone dist/Pokemon-FireRed-PTBR-PC/
  6. Gate 7: Complete Automated E2E QA Suite (PT-BR + EN + Save/Reload + RAM + WAV + Window + Dist)
  7. Mirror & append live execution log entry to docs/MEMORY.md

Usage:
    python native-firered/tools/ptbr/run_all.py
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WORKSPACE = os.path.abspath(os.path.join(ROOT, ".."))
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.join(ROOT, "build-pc")
DIST_DIR = os.path.join(WORKSPACE, "dist", "Pokemon-FireRed-PTBR-PC")


def with_toolchain_env():
    env = dict(os.environ)
    msys_paths = [r"C:\msys64\mingw64\bin", r"C:\msys64\usr\bin"]
    cur_path = env.get("PATH", "")
    add = [p for p in msys_paths if os.path.isdir(p) and p.lower() not in cur_path.lower()]
    if add:
        env["PATH"] = ";".join(add) + ";" + cur_path
    return env


def run_step(title, cmd, cwd=ROOT, env=None):
    print(f"\n==================== {title} ====================", flush=True)
    r = subprocess.run(cmd, cwd=cwd, env=env)
    if r.returncode != 0:
        sys.exit(f"FAILED step '{title}' with exit code {r.returncode}")


def append_memory_log(memory_path, run_dir):
    """Append a structured run row to docs/MEMORY.md Section 6 (idempotent per run_dir)."""
    if not os.path.isfile(memory_path):
        return False
    rep_path = os.path.join(run_dir, "report.json")
    audit_path = os.path.join(run_dir, "audit_ptbr_report.json")
    if not os.path.isfile(rep_path):
        return False
    rep = json.load(open(rep_path, encoding="utf-8"))
    audit = json.load(open(audit_path, encoding="utf-8")) if os.path.isfile(audit_path) else {}

    run_name = os.path.basename(os.path.normpath(run_dir))
    text = open(memory_path, encoding="utf-8").read()
    dedup_tag = f"Run `{run_name}`:"
    if dedup_tag in text:
        print(f"Memory log already contains entry for {run_name}; skipping duplicate.", flush=True)
        return False

    try:
        commit = subprocess.check_output(
            ["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
            text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        commit = "local"

    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    passed_n = sum(1 for v in rep["scenarios"].values() if v["passed"])
    total_n = len(rep["scenarios"])
    rc = 0 if rep.get("overall_status") == "PASS" else 1
    cov = audit.get("coverage_percent", "?")
    errs = audit.get("errors_count", "?")
    warns = audit.get("warnings_count", "?")
    failed_keys = [k for k, v in rep["scenarios"].items() if not v["passed"]]
    notes = (
        f"Run `{run_name}`: PT-BR {cov}% (0 err/{warns} warn), `dist/` + janela SDL2 + Save/RAM OK."
        if not failed_keys
        else f"Run `{run_name}`: FALHOU em {', '.join(failed_keys)} (audit err={errs}, warn={warns})."
    )
    row = f"| {now_str} | `{commit}` (Rev 1 + PT-BR) | `run_all.py` (PT-BR + EN + dist) | `{rc}` | **{passed_n}/{total_n} {rep.get('overall_status')}** | {notes} |\n"

    # Update top timestamp line if present
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith("> **Última atualização:**"):
            lines[i] = f"> **Última atualização:** {now_str} (-03:00)  \n"
            break
    text = "".join(lines)

    marker = "<!-- RUN_LOG_END -->"
    if marker in text:
        text = text.replace(marker, row + marker, 1)
    else:
        idx = text.find("\n## 7.")
        if idx != -1:
            text = text[:idx] + "\n" + row + text[idx:]
        else:
            text = text.rstrip("\n") + "\n" + row

    with open(memory_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"Updated memory log: {memory_path} (+ {run_name})", flush=True)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true", help="Skip cmake --build step")
    ap.add_argument("--out-dir", default="", help="Custom test-artifacts run output dir")
    ap.add_argument("--no-memory-update", action="store_true", help="Do not append run entry to docs/MEMORY.md")
    ap.add_argument("--update-memory-from", default="", help="Only update docs/MEMORY.md from an existing run dir and exit")
    a = ap.parse_args()

    memory_path = os.path.join(WORKSPACE, "docs", "MEMORY.md")
    if a.update_memory_from:
        append_memory_log(memory_path, os.path.abspath(a.update_memory_from))
        return 0

    env = with_toolchain_env()
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = os.path.abspath(a.out_dir or os.path.join(WORKSPACE, "test-artifacts", f"run-{ts}"))
    os.makedirs(run_dir, exist_ok=True)

    # 1. Font proof verification
    run_step("1/7 Font Glyph Proof (Gate 4)", [
        sys.executable, os.path.join(TOOLS_DIR, "patch_fonts.py"),
        "--proof", os.path.join(WORKSPACE, "test-artifacts", "font_glyph_proof.png"),
    ], env=env)

    # 2. Static PT-BR Audit (Gate 6)
    audit_rep = os.path.join(run_dir, "audit_ptbr_report.json")
    run_step("2/7 Static PT-BR Audit (Gate 6)", [
        sys.executable, os.path.join(TOOLS_DIR, "audit_ptbr.py"),
        "--report", audit_rep,
    ], env=env)

    # 3. Compile embedded PT-BR pack (Gate 5)
    run_step("3/7 Build Embedded PT-BR Pack (Gate 5)", [
        sys.executable, os.path.join(TOOLS_DIR, "build_ptbr_pack.py"),
    ], env=env)

    # 4. Incremental build (Gate 2)
    if not a.skip_build:
        cmake_exe = shutil.which("cmake", path=env["PATH"]) or "cmake"
        run_step("4/7 Incremental Build pokefirered.exe (Gate 2)", [
            cmake_exe, "--build", BUILD_DIR,
        ], env=env)

    # 5. Package dist/ (Gate 8)
    run_step("5/7 Package Standalone dist/ (Gate 8)", [
        sys.executable, os.path.join(TOOLS_DIR, "package_dist.py"),
        "--build-dir", BUILD_DIR, "--dist-dir", DIST_DIR,
    ], env=env)

    # 6. Complete E2E QA Suite (Gate 7 + Gate 8 isolated dist test)
    run_step("6/7 Full Automated E2E QA Suite (Gates 7 & 8)", [
        sys.executable, os.path.join(TOOLS_DIR, "run_qa_suite.py"),
        "--exe", os.path.join(BUILD_DIR, "pokefirered.exe"),
        "--autotest", os.path.join(BUILD_DIR, "pfr_autotest.exe"),
        "--dist-exe", os.path.join(DIST_DIR, "pokefirered.exe"),
        "--out-dir", run_dir,
    ], env=env)

    # 7. Update docs/MEMORY.md live execution log
    if not a.no_memory_update:
        print("\n==================== 7/7 Update docs/MEMORY.md ====================", flush=True)
        append_memory_log(memory_path, run_dir)

    # Summarize results
    rep = json.load(open(os.path.join(run_dir, "report.json"), encoding="utf-8"))
    audit = json.load(open(audit_rep, encoding="utf-8"))
    passed_n = sum(1 for v in rep["scenarios"].values() if v["passed"])
    total_n = len(rep["scenarios"])
    print("\n========================================================")
    print(f"ALL GATES COMPLETE: {rep['overall_status']} ({passed_n}/{total_n} E2E scenarios passed)")
    print(f"PT-BR Coverage:     {audit['coverage_percent']}% ({audit['covered_active_strings']}/{audit['active_en_strings']} strings + {audit['table_entries_total']} table entries)")
    print(f"Standalone Package: {DIST_DIR}")
    print(f"QA Artifacts:       {run_dir}")
    print("========================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
