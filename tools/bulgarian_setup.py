"""Standalone Bulgarian localization setup. No game files are overwritten."""
import argparse
import csv
import io
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import zipfile

from localization_delta import VERSION, build_cache, load_payload, make_dir, sha_file


def embedded_payload():
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    payload = root / "bulgarian-differences.zip"
    expected = (root / "payload.sha256").read_text(encoding="ascii").strip()
    if len(expected) != 64 or sha_file(payload) != expected:
        raise ValueError("Localization payload failed its integrity check.")
    with zipfile.ZipFile(payload) as z:
        load_payload(z)
        if z.testzip() is not None:
            raise ValueError("Corrupt localization payload.")
    return payload


def running_game():
    try:
        result = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=10, check=True,
        )
        names = {"dqb2.exe", "dqb2_eu.exe", "dqb2_as.exe"}
        return any(row and row[0].lower() in names for row in csv.reader(io.StringIO(result.stdout)))
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError("Не успяхме да проверим дали играта е затворена.")


def default_game():
    base = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    folder = base / "Steam" / "steamapps" / "common" / "DRAGON QUEST BUILDERS 2"
    return str(folder) if (folder / "DQB2_EU.exe").is_file() else ""


def ui():
    win = tk.Tk()
    win.title("Dragon Quest Builders 2 | Български " + VERSION)
    win.geometry("675x400")
    win.minsize(620, 375)
    frame = ttk.Frame(win, padding=20)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Българска локализация за Dragon Quest Builders 2", font=("Segoe UI", 14, "bold"), wraplength=630).pack(anchor="w")
    ttk.Label(frame, text="Създава проверен езиков кеш от твоето копие на играта. Не променя оригиналните файлове, записите или избрания език.", wraplength=620).pack(anchor="w", pady=(10, 12))
    ttk.Label(frame, text="Папка на играта (Steam > Управление > Преглед на локалните файлове):", wraplength=620).pack(anchor="w")
    path = tk.StringVar(value=default_game())
    row = ttk.Frame(frame); row.pack(fill="x", pady=(5, 12))
    entry = ttk.Entry(row, textvariable=path);entry.pack(side="left",fill="x",expand=True)
    def browse():
        chosen=filedialog.askdirectory(initialdir=path.get() or None,title="Избери папката с DQB2_EU.exe")
        if chosen:path.set(chosen)
    chooser=ttk.Button(row,text="Избери...",command=browse);chooser.pack(side="left",padx=(8,0))
    bar=ttk.Progressbar(frame,mode="indeterminate");bar.pack(fill="x")
    status=tk.StringVar(value="Затвори играта, преди да започнеш.")
    ttk.Label(frame,textvariable=status,wraplength=620).pack(anchor="w",pady=(8,10))
    result=tk.StringVar(value="")
    ttk.Label(frame,textvariable=result,wraplength=620,foreground="#145c32").pack(anchor="w",pady=(0,8))
    tasks=queue.Queue()
    working=False
    def poll():
        nonlocal working
        try:
            while True:
                kind,msg=tasks.get_nowait()
                if kind=="progress":
                    if msg.startswith("Rebuilt and verified"):
                        status.set(msg.replace("Rebuilt and verified ","Проверени ресурси: ").replace(" resources.",""))
                    else:status.set(msg)
                elif kind in ("success","error"):
                    working=False;bar.stop();entry.configure(state="normal");chooser.configure(state="normal");start.configure(state="normal")
                    if kind=="success":
                        status.set("Готово. Игровите файлове не са променени.")
                        result.set("Стартирай играта, включи Bulgarian localization от F1, затвори и я стартирай отново.")
                        messagebox.showinfo("Готово",result.get())
                    else:
                        status.set("Инсталацията е прекъсната. Оригиналните файлове не са променени.")
                        messagebox.showerror("Неуспешна инсталация",msg)
        except queue.Empty:pass
        win.after(120,poll)
    def install():
        nonlocal working
        if working:return
        if not path.get().strip():
            messagebox.showerror("Избери папка","Избери папката с DQB2_EU.exe.");return
        game=Path(path.get()).absolute()
        working=True;entry.configure(state="disabled");chooser.configure(state="disabled");start.configure(state="disabled")
        result.set("");status.set("Проверка на играта и пакета...");bar.start(14)
        def worker():
            try:
                if running_game():raise ValueError("Играта още работи. Затвори я и опитай отново.")
                if not (game/"DQB2_EU.exe").is_file():raise ValueError("В тази папка няма DQB2_EU.exe.")
                payload=embedded_payload()
                from localization_delta import stock_indexes
                stock_indexes(game)
                mods=game/"mods";make_dir(mods)
                build_cache(game,payload,mods/"localization-cache",lambda msg:tasks.put(("progress",msg)))
                tasks.put(("success",""))
            except Exception as exc:
                tasks.put(("error",str(exc)))
        threading.Thread(target=worker,daemon=False).start()
    start=ttk.Button(frame,text="Създай българския пакет",command=install);start.pack(anchor="w",pady=5)
    def close():
        if working:messagebox.showinfo("Моля, изчакай","В момента се създава и проверява езиковият кеш.");return
        win.destroy()
    win.protocol("WM_DELETE_WINDOW",close)
    win.after(120,poll)
    win.mainloop()


def main():
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--build-cache",nargs=2,metavar=("GAME","CACHE_ROOT"))
    args=parser.parse_args()
    if args.self_test:
        embedded_payload();return 0
    if args.build_cache:
        game,cache=(Path(x).absolute() for x in args.build_cache)
        build_cache(game,embedded_payload(),cache,lambda msg:None);return 0
    ui();return 0

if __name__=="__main__":
    sys.exit(main())
