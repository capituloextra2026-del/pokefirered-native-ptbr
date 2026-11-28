#!/usr/bin/env python3
"""Painel Interativo (PT-BR) do Pokémon FireRed PC Nativo.

Abas: Jogar | Variáveis de Ambiente (PFR_*) + teste ao vivo | Backups do save (.sav) | Logs.
Lógica separada da interface (funções puras testáveis): `python painel_interativo.py --selftest`.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
EXE_NAME = "pokefirered.exe" if os.name == "nt" else "pokefirered"

# (nome, tipo, padrão, descrição). tipo: bool | int | choice:a,b | text
ENV_VARS = [
    ("PFR_LANG", "choice:,pt-br,en", "", "Idioma (vazio = usa o config.ini)"),
    ("PFR_SCALE", "int", "", "Escala da janela (1..6)"),
    ("PFR_MUTE", "bool", "", "Sem som"),
    ("PFR_HEADLESS", "bool", "", "Sem janela (modo teste)"),
    ("PFR_FAST", "bool", "", "Sem limite de FPS (turbo)"),
    ("PFR_EXIT_AFTER", "int", "", "Fechar após N frames"),
    ("PFR_HANG_EXIT", "bool", "", "Sair se o jogo travar"),
    ("PFR_TRACE", "bool", "", "Log detalhado"),
    ("PFR_INPUT", "text", "", "Botões roteirizados, ex.: 2600-2604:START,3000-7600/30:A"),
    ("PFR_SHOT", "text", "", "Capturas, ex.: 300:tela.bmp"),
    ("PFR_WAV", "text", "", "Gravar áudio em arquivo .wav"),
    ("PFR_REGS", "text", "", "Frames para despejar registradores"),
    ("PFR_PEEK", "text", "", "Ler memória ADDR:LEN,..."),
    ("PFR_TEST", "text", "", "Gancho de teste, ex.: givemon@N,battle@N"),
    ("PFR_SAVE", "text", "", "Caminho do arquivo .sav a usar"),
]

PRESETS_PADRAO = {
    "Jogar normal (PT-BR)": {"PFR_LANG": "pt-br"},
    "Jogar em inglês": {"PFR_LANG": "en"},
    "Teste rápido (3s, sem janela)": {"PFR_HEADLESS": "1", "PFR_FAST": "1", "PFR_MUTE": "1",
                                      "PFR_EXIT_AFTER": "600", "PFR_SHOT": "590:teste.bmp"},
    "Novo jogo até o quarto": {"PFR_HEADLESS": "1", "PFR_FAST": "1", "PFR_MUTE": "1",
                               "PFR_INPUT": "2600-2604:START,3000-7600/30:A",
                               "PFR_EXIT_AFTER": "7800", "PFR_SHOT": "7790:quarto.bmp"},
}


def find_exe(extra=None):
    cands = [extra] if extra else []
    cands += [os.path.join(HERE, EXE_NAME),
              os.path.join(HERE, "..", "..", "build-pc", EXE_NAME),
              os.path.join(HERE, "..", "..", "..", "dist", "Pokemon-FireRed-PTBR-PC", EXE_NAME)]
    for c in cands:
        if c and os.path.isfile(c):
            return os.path.abspath(c)
    return None


def build_env(values, base=None):
    """Valores vazios/'0' de bool são ignorados; bool marcado vira '1'."""
    env = dict(base if base is not None else os.environ)
    for name, typ, _d, _desc in ENV_VARS:
        v = str(values.get(name, "")).strip()
        if typ == "bool":
            v = "1" if v in ("1", "true", "True") else ""
        if v:
            env[name] = v
        else:
            env.pop(name, None)
    return env


def parse_ini(text):
    """Retorna {(seção, chave): valor} sem os comentários ';'."""
    out, sec = {}, ""
    for raw in text.splitlines():
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            sec = line[1:-1].lower()
        elif "=" in line:
            k, v = line.split("=", 1)
            out[(sec, k.strip().lower())] = v.strip()
    return out


def update_ini(text, updates):
    """Altera valores preservando comentários e ordem. updates: {(seção, chave): valor}."""
    lines, sec, done = text.splitlines(), "", set()
    for i, raw in enumerate(lines):
        body, sep, comment = raw.partition(";")
        s = body.strip()
        if s.startswith("[") and s.endswith("]"):
            sec = s[1:-1].lower()
        elif "=" in s:
            k = s.split("=", 1)[0].strip()
            key = (sec, k.lower())
            if key in updates:
                pad = " " * max(1, 18 - len(k) - 3)
                tail = f"{pad}{sep}{comment}" if sep else ""
                lines[i] = f"{k} = {updates[key]}{tail}"
                done.add(key)
    missing = [k for k in updates if k not in done]
    for (s_, k) in missing:
        lines.append(f"\n[{s_}]\n{k} = {updates[(s_, k)]}")
    return "\n".join(lines) + "\n"


def run_game(exe, env, workdir, timeout, on_line):
    """Executa o jogo; devolve (exit_code, segundos). timeout -> exit_code = -999."""
    t0 = time.time()
    p = subprocess.Popen([exe], cwd=workdir, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, errors="replace")
    timer = threading.Timer(timeout, p.kill)
    timer.start()
    try:
        for line in p.stdout:
            on_line(line.rstrip())
        p.wait()
    finally:
        timer.cancel()
    rc = p.returncode
    if time.time() - t0 >= timeout - 0.05 and rc != 0:
        rc = -999
    return rc, time.time() - t0


# ---- backups do save ----
def sav_path(workdir):
    return os.path.join(workdir, "firered.sav")


def sav_info(path):
    if not os.path.isfile(path):
        return None
    n = os.path.getsize(path)
    with open(path, "rb") as f:
        data = f.read()
    return {"bytes": n, "ok_size": n == 131072,
            "vazio": all(b == 0xFF for b in data) or all(b == 0 for b in data)}


def backup_dir(workdir):
    d = os.path.join(workdir, "backups_sav")
    os.makedirs(d, exist_ok=True)
    return d


def sav_backup(workdir, nome=""):
    src = sav_path(workdir)
    if not os.path.isfile(src):
        raise FileNotFoundError("firered.sav ainda não existe (jogue e salve primeiro).")
    nome = "".join(c for c in nome if c.isalnum() or c in "-_ ").strip() or time.strftime("%Y%m%d-%H%M%S")
    dst = os.path.join(backup_dir(workdir), f"{nome}.sav")
    shutil.copy2(src, dst)
    return dst


def sav_restore(workdir, backup):
    info = sav_info(backup)
    if not info or not info["ok_size"]:
        raise ValueError("Backup inválido (precisa ter 131072 bytes).")
    if os.path.isfile(sav_path(workdir)):
        shutil.copy2(sav_path(workdir), os.path.join(backup_dir(workdir), "antes-de-restaurar.sav"))
    shutil.copy2(backup, sav_path(workdir))


def sav_list(workdir):
    d = backup_dir(workdir)
    return sorted((os.path.join(d, f) for f in os.listdir(d) if f.endswith(".sav")),
                  key=os.path.getmtime, reverse=True)


def load_presets(workdir):
    p = os.path.join(workdir, "presets_env.json")
    data = dict(PRESETS_PADRAO)
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            data.update(json.load(f))
    return data


def save_presets(workdir, presets):
    custom = {k: v for k, v in presets.items() if k not in PRESETS_PADRAO}
    with open(os.path.join(workdir, "presets_env.json"), "w", encoding="utf-8") as f:
        json.dump(custom, f, ensure_ascii=False, indent=2)


# ---- interface ----
def gui(exe_arg=None):
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog, ttk

    exe = find_exe(exe_arg)
    if not exe:
        r = tk.Tk(); r.withdraw()
        exe = filedialog.askopenfilename(title="Selecione o pokefirered.exe")
        if not exe:
            return 1
    workdir = os.path.dirname(exe)
    ini_path = os.path.join(workdir, "config.ini")

    root = tk.Tk()
    root.title("Painel — Pokémon FireRed PC Nativo")
    root.geometry("860x640")
    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=6, pady=6)

    vars_ = {}
    log_box = {}

    def logw(msg):
        t = log_box["w"]
        t.configure(state="normal"); t.insert("end", msg + "\n"); t.see("end"); t.configure(state="disabled")

    def values():
        return {k: v.get() for k, v in vars_.items()}

    def iniget(sec, key, default=""):
        if os.path.isfile(ini_path):
            with open(ini_path, encoding="utf-8") as f:
                return parse_ini(f.read()).get((sec, key), default)
        return default

    def launch(env_values, timeout=None, label="Jogo"):
        env = build_env(env_values)

        def worker():
            logw(f"--- {label}: iniciando ({time.strftime('%H:%M:%S')}) ---")
            rc, dt = run_game(exe, env, workdir, timeout or 36000, lambda l: root.after(0, logw, l))
            root.after(0, done, rc, dt, env_values)

        threading.Thread(target=worker, daemon=True).start()

    def done(rc, dt, ev):
        ok = rc == 0
        badge.config(text=f"exit_code = {rc}  ({dt:.1f}s)  {'OK' if ok else 'FALHA'}",
                     foreground="#0a7a2f" if ok else "#b00020")
        logw(f"--- fim: exit_code={rc} em {dt:.1f}s ---")
        shot = next((p.split(":", 1)[1] for p in ev.get("PFR_SHOT", "").split(",") if ":" in p), "")
        shot = shot if os.path.isabs(shot) else os.path.join(workdir, shot)
        if shot and os.path.isfile(shot):
            try:
                from PIL import Image, ImageTk
                im = Image.open(shot).convert("RGB").resize((480, 320), Image.NEAREST)
                ph = ImageTk.PhotoImage(im)
                preview.config(image=ph); preview.image = ph
            except Exception as e:
                logw(f"(sem preview: {e})")

    # Aba 1: Jogar
    f1 = ttk.Frame(nb); nb.add(f1, text="Jogar")
    ttk.Label(f1, text="Pokémon FireRed — PC Nativo", font=("Segoe UI", 16, "bold")).pack(pady=10)
    pv = {"lang": tk.StringVar(value=iniget("game", "language", "pt-br")),
          "scale": tk.StringVar(value=iniget("video", "scale", "3")),
          "fs": tk.StringVar(value=iniget("video", "fullscreen", "0")),
          "mute": tk.StringVar(value=iniget("audio", "mute", "0")),
          "vol": tk.StringVar(value=iniget("audio", "volume", "100"))}
    g = ttk.LabelFrame(f1, text="Configuração (config.ini)"); g.pack(fill="x", padx=20, pady=6)
    ttk.Label(g, text="Idioma").grid(row=0, column=0, sticky="w", padx=6, pady=4)
    ttk.Combobox(g, textvariable=pv["lang"], values=["pt-br", "en"], width=8, state="readonly").grid(row=0, column=1)
    ttk.Label(g, text="Escala da janela").grid(row=1, column=0, sticky="w", padx=6, pady=4)
    ttk.Spinbox(g, from_=1, to=6, textvariable=pv["scale"], width=5).grid(row=1, column=1)
    ttk.Label(g, text="Volume").grid(row=2, column=0, sticky="w", padx=6, pady=4)
    ttk.Scale(g, from_=0, to=100, command=lambda x: pv["vol"].set(str(int(float(x)))), length=200).grid(row=2, column=1)
    ttk.Checkbutton(g, text="Tela cheia", variable=pv["fs"], onvalue="1", offvalue="0").grid(row=3, column=0, padx=6)
    ttk.Checkbutton(g, text="Mudo", variable=pv["mute"], onvalue="1", offvalue="0").grid(row=3, column=1)

    def save_cfg():
        text = open(ini_path, encoding="utf-8").read() if os.path.isfile(ini_path) else ""
        upd = {("game", "language"): pv["lang"].get(), ("video", "scale"): pv["scale"].get(),
               ("video", "fullscreen"): pv["fs"].get(), ("audio", "mute"): pv["mute"].get(),
               ("audio", "volume"): pv["vol"].get()}
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(update_ini(text, upd))
        logw("config.ini salvo.")

    bf = ttk.Frame(f1); bf.pack(pady=12)
    ttk.Button(bf, text="Salvar config.ini", command=save_cfg).grid(row=0, column=0, padx=6)
    ttk.Button(bf, text="▶ Jogar", command=lambda: (save_cfg(), launch({}, label="Jogar"))).grid(row=0, column=1, padx=6)

    # Aba 2: variáveis de ambiente
    f2 = ttk.Frame(nb); nb.add(f2, text="Variáveis de Ambiente")
    top = ttk.Frame(f2); top.pack(fill="x", padx=8, pady=6)
    grid = ttk.Frame(top); grid.pack(side="left", fill="both", expand=True)
    for i, (name, typ, dflt, desc) in enumerate(ENV_VARS):
        ttk.Label(grid, text=name).grid(row=i, column=0, sticky="w", padx=4)
        if typ == "bool":
            v = tk.StringVar(value="")
            ttk.Checkbutton(grid, variable=v, onvalue="1", offvalue="").grid(row=i, column=1, sticky="w")
        elif typ.startswith("choice:"):
            v = tk.StringVar(value=dflt)
            ttk.Combobox(grid, textvariable=v, values=typ[7:].split(","), width=10, state="readonly").grid(row=i, column=1, sticky="w")
        else:
            v = tk.StringVar(value=dflt)
            ttk.Entry(grid, textvariable=v, width=34 if typ == "text" else 8).grid(row=i, column=1, sticky="w")
        ttk.Label(grid, text=desc, foreground="#666").grid(row=i, column=2, sticky="w", padx=8)
        vars_[name] = v
    preview = ttk.Label(top, text="(prévia da captura)", relief="sunken", width=24)
    preview.pack(side="right", padx=6)

    presets = load_presets(workdir)
    pf = ttk.Frame(f2); pf.pack(fill="x", padx=8, pady=4)
    pname = tk.StringVar(value=list(presets)[0])
    cb = ttk.Combobox(pf, textvariable=pname, values=list(presets), width=34, state="readonly")
    cb.pack(side="left")

    def apply_preset():
        p = presets.get(pname.get(), {})
        for k, v in vars_.items():
            v.set(p.get(k, ""))

    def save_preset():
        n = simpledialog.askstring("Preset", "Nome do preset:")
        if n:
            presets[n] = {k: v for k, v in values().items() if str(v).strip()}
            save_presets(workdir, presets)
            cb.config(values=list(presets)); pname.set(n)

    ttk.Button(pf, text="Aplicar", command=apply_preset).pack(side="left", padx=4)
    ttk.Button(pf, text="Salvar como preset", command=save_preset).pack(side="left", padx=4)
    badge = ttk.Label(pf, text="exit_code: —", font=("Consolas", 11, "bold")); badge.pack(side="right", padx=8)
    ttk.Button(f2, text="▶ Testar agora",
               command=lambda: launch(values(), timeout=120, label="Teste")).pack(pady=4)

    # Aba 3: backups do save
    f3 = ttk.Frame(nb); nb.add(f3, text="Backups do Save (.sav)")
    lb = tk.Listbox(f3, height=14); lb.pack(fill="both", expand=True, padx=10, pady=8)
    info = ttk.Label(f3, text=""); info.pack()

    def refresh():
        lb.delete(0, "end")
        for p in sav_list(workdir):
            lb.insert("end", os.path.basename(p))
        i = sav_info(sav_path(workdir))
        info.config(text="firered.sav: não existe" if not i else
                    f"firered.sav: {i['bytes']} bytes — {'tamanho OK (128 KiB)' if i['ok_size'] else 'TAMANHO INVÁLIDO'}"
                    f"{' — vazio' if i['vazio'] else ''}")

    def do_backup():
        try:
            n = simpledialog.askstring("Backup", "Nome (opcional):") or ""
            logw(f"Backup criado: {sav_backup(workdir, n)}"); refresh()
        except Exception as e:
            messagebox.showerror("Backup", str(e))

    def do_restore():
        s = lb.curselection()
        if s and messagebox.askyesno("Restaurar", "Substituir o firered.sav atual por este backup?"):
            try:
                sav_restore(workdir, os.path.join(backup_dir(workdir), lb.get(s[0]))); refresh(); logw("Save restaurado.")
            except Exception as e:
                messagebox.showerror("Restaurar", str(e))

    bb = ttk.Frame(f3); bb.pack(pady=6)
    ttk.Button(bb, text="Criar backup agora", command=do_backup).pack(side="left", padx=4)
    ttk.Button(bb, text="Restaurar selecionado", command=do_restore).pack(side="left", padx=4)
    ttk.Button(bb, text="Atualizar", command=refresh).pack(side="left", padx=4)
    refresh()

    # Aba 4: logs
    f4 = ttk.Frame(nb); nb.add(f4, text="Logs")
    t = tk.Text(f4, state="disabled", bg="#111", fg="#ddd", font=("Consolas", 9))
    t.pack(fill="both", expand=True); log_box["w"] = t
    logw(f"Executável: {exe}")
    root.mainloop()
    return 0


def selftest():
    import tempfile
    # build_env
    e = build_env({"PFR_HEADLESS": "1", "PFR_MUTE": "", "PFR_SCALE": "2"}, base={"PFR_MUTE": "1"})
    assert e["PFR_HEADLESS"] == "1" and e["PFR_SCALE"] == "2" and "PFR_MUTE" not in e
    # ini
    ini = "[game]\nlanguage = pt-br   ; idioma\n\n[audio]\nvolume = 100 ; vol\n"
    assert parse_ini(ini)[("game", "language")] == "pt-br"
    out = update_ini(ini, {("game", "language"): "en", ("video", "scale"): "4"})
    p = parse_ini(out)
    assert p[("game", "language")] == "en" and p[("audio", "volume")] == "100" and p[("video", "scale")] == "4"
    assert "; idioma" in out
    # backups
    with tempfile.TemporaryDirectory() as d:
        open(sav_path(d), "wb").write(b"\x01" * 131072)
        b = sav_backup(d, "teste")
        open(sav_path(d), "wb").write(b"\x02" * 131072)
        sav_restore(d, b)
        assert open(sav_path(d), "rb").read()[0] == 1
        assert os.path.isfile(os.path.join(backup_dir(d), "antes-de-restaurar.sav"))
        open(os.path.join(d, "ruim.sav"), "wb").write(b"x")
        try:
            sav_restore(d, os.path.join(d, "ruim.sav")); raise SystemExit("deveria falhar")
        except ValueError:
            pass
        save_presets(d, {**PRESETS_PADRAO, "meu": {"PFR_LANG": "en"}})
        assert load_presets(d)["meu"]["PFR_LANG"] == "en"
    # execução real headless (se o exe existir)
    exe = find_exe()
    if exe:
        with tempfile.TemporaryDirectory() as d:
            shutil.copy2(exe, d)
            env = build_env({"PFR_HEADLESS": "1", "PFR_FAST": "1", "PFR_MUTE": "1", "PFR_EXIT_AFTER": "300",
                             "PFR_SHOT": "290:t.bmp"})
            lines = []
            rc, dt = run_game(os.path.join(d, os.path.basename(exe)), env, d, 60, lines.append)
            assert rc == 0, (rc, lines[-5:])
            assert os.path.getsize(os.path.join(d, "t.bmp")) > 1000
            print(f"execução real headless OK: rc={rc} {dt:.1f}s, {len(lines)} linhas de log")
    else:
        print("(exe não encontrado: pulei o teste de execução real)")
    print("SELFTEST OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        sys.exit(gui(next((a for a in sys.argv[1:] if not a.startswith("-")), None)))
