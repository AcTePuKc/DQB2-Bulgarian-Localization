"""Standalone optional Bulgarian keyboard launcher for beta.2 (Windows Steam EU).
Starts a fresh Steam game, checks the exact selected and reconstructed localization,
and only changes the previously verified temporary keyboard data table.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
import time
import psutil
from keyboard_bg_runtime import keyboard

APPID=1072420
PACK="bulgarian-translation-0-1-0-beta-2"
PROFILE="steam-eu-1-7-3d"
VERSION="0.1.0-beta.2"
STOCK={
    "DQB2_EU.exe":"7d4952a7e020e206836b4a52e31073ddf4480ab7951ac80bd6316d5ffea06d33",
    "LINKDATA_PATCH.IDX":"df8e27617f40316473b7b716b38e55b4cfca45493274c765b1538c93ec209905",
    "LINKDATA_PATCH.BIN":"5cc4a96123b8ea984aff7f9b108768e1eb6790586e9cccb1f4b55c9e10366180",
}
FILES={
    "LINKDATA_PATCH.IDX":(2941184,"a72ccb094bd25cd191593c68e1bd74d5089a5c2ec6c88c4ae925454f8e65b551"),
    "LINKDATA_PATCH.BIN":(143677696,"a24ff9f210643dfe1cde4c7fc0935ff15f05dbd5ccc3286d544244fbd27b55ab"),
}
BATTLE_SIZE=22369620
BATTLE_SHA="23cec3c42ac27bf44928e43f5e07406623d1995b265f457ada5214593339fd57"
MANIFEST_SHA="ac40eb17d45c890b618db0a1326892cb0ad207c2f602e355418269920364b4af"
IDENTITY={"id":PACK,"locale":"bg","version":VERSION,"profile":PROFILE,
          "idx_size":FILES["LINKDATA_PATCH.IDX"][0],"idx_sha256":FILES["LINKDATA_PATCH.IDX"][1],
          "bin_size":FILES["LINKDATA_PATCH.BIN"][0],"bin_sha256":FILES["LINKDATA_PATCH.BIN"][1],
          "manifest_sha256":MANIFEST_SHA}
NAMES={"dqb2.exe","dqb2_as.exe","dqb2_eu.exe"}

def require(condition, message):
    if not condition: raise RuntimeError(message)

def plain(path,directory=False):
    s=path.lstat()
    require(not path.is_symlink() and not getattr(s,"st_file_attributes",0)&0x400,
            "Unsafe file or directory link: "+path.name)
    require(stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink==1,
            "Unexpected file or directory type: "+path.name)
    return s

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def strict_object(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,"Duplicate JSON field")
        result[key]=value
    return result

def read_json(path):
    require(plain(path).st_size<=32768,"Invalid manifest size")
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=strict_object)

def selection(game):
    root=game/"mods"/"localization-cache"
    plain(game,True);plain(game/"mods",True);plain(root,True);plain(root/PACK,True)
    value=read_json(root/"selection.json")
    require(value=={"schema":1,"selected":IDENTITY},
            "Enable Bulgarian localization (beta.2) in F1, close the game and try again.")
    m=read_json(root/PACK/"manifest.json")
    require(m.get("schema")==3 and m.get("type")=="language" and m.get("restart_required") is True and
            all(m.get(k)==IDENTITY[k] for k in ("id","locale","version","profile")) and
            m.get("idx")=={"size":IDENTITY["idx_size"],"sha256":IDENTITY["idx_sha256"]} and
            m.get("bin")=={"size":IDENTITY["bin_size"],"sha256":IDENTITY["bin_sha256"]},
            "Unexpected Bulgarian localization manifest.")
    require(hashlib.sha256(json.dumps(m,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()==MANIFEST_SHA,
            "Unexpected Bulgarian schema-3 manifest fingerprint.")
    banner=root/PACK/"battle_banner.bgra"
    require(plain(banner).st_size==BATTLE_SIZE and digest(banner)==BATTLE_SHA,
            "Unexpected Bulgarian battle banner.")
    return root/PACK

def preflight(game):
    require(struct.calcsize("P")==8,"64-bit launcher required.")
    cache=selection(game)
    for name,sha in STOCK.items():
        plain(game/name)
        require(digest(game/name)==sha,"Unsupported original game file: "+name)
    for name,(size,sha) in FILES.items():
        require(plain(cache/name).st_size==size and digest(cache/name)==sha,
                "Unexpected Bulgarian cache: "+name)
    plain(game/"dinput8.dll")
    return cache

def game_processes():
    return [p for p in psutil.process_iter(["name"]) if (p.info.get("name") or "").lower() in NAMES]

def route_evidence(data):
    # Only a fresh loader session with positive evidence for both archive opens.
    start=data.find("=== DQB2 Mod Loader")
    pin=data.find("phase=verified clean original and pinned language cache pair",start)
    idx=data.find("phase=redirected PATCH.IDX to language cache",pin)
    bin=data.find("phase=redirected PATCH.BIN to language cache",pin)
    if not (0<=start<pin<idx and pin<bin):return False
    return not any(marker in data[pin:] for marker in (
        "no mixed pair","cache route exception","unexpected patch path after cache selection",
        "refused unexpected access to selected cache pair"))

def fresh_log(game,created,started):
    path=game/"mods"/"DQB2ModLoader.log"
    try:
        s=plain(path)
        # Log is truncated at the start of each loader process, not necessarily recreated.
        if s.st_mtime<max(created,started) or s.st_size>16*1024*1024:return False
        return route_evidence(path.read_text(encoding="utf-8",errors="replace"))
    except (OSError,RuntimeError):return False

def launch(game):
    require(not game_processes(),"Close all DQB2 game processes before using this launcher.")
    preflight(game)
    # Snapshot the selection file to detect even a change-and-restore during startup.
    sel=game/"mods"/"localization-cache"/"selection.json"
    snap=(plain(sel).st_mtime_ns,digest(sel))
    log=game/"mods"/"DQB2ModLoader.log"
    old_log_time=log.stat().st_mtime_ns if log.exists() else 0
    require(not game_processes(),"Game already running.")
    started=time.time()
    print("Starting the game through Steam...",flush=True)
    os.startfile(f"steam://rungameid/{APPID}")
    deadline=time.monotonic()+120
    first=None
    last="Waiting for the game and localization cache..."
    while time.monotonic()<deadline:
        running=game_processes()
        require(len(running)<=1,"Multiple game processes. No keyboard changes.")
        if running:
            proc=running[0]
            created=proc.create_time()
            require(created>=started-1 and Path(proc.exe())==game/"DQB2_EU.exe",
                    "Steam started a different or unsupported executable.")
            identity=(proc.pid,created)
            require(first is None or first==identity,"Game process changed. No keyboard changes.")
            first=identity
            require((plain(sel).st_mtime_ns,digest(sel))==snap,"Language selection changed during startup.")
            if log.exists() and log.stat().st_mtime_ns>old_log_time and fresh_log(game,created,started):
                try:
                    state=keyboard(game/"DQB2_EU.exe",proc.pid,"inspect",created)
                except RuntimeError as exc:
                    last=str(exc);time.sleep(1);continue
                # Once writes start, never retry a failed apply automatically.
                selection(game)
                require((plain(sel).st_mtime_ns,digest(sel))==snap,"Language selection changed during startup.")
                if state=="stock":keyboard(game/"DQB2_EU.exe",proc.pid,"apply",created)
                require(keyboard(game/"DQB2_EU.exe",proc.pid,"inspect",created)=="bg","Keyboard readback failed.")
                print("Bulgarian keyboard enabled. It lasts until the game exits.",flush=True)
                print("If the name screen is open, close and reopen it.",flush=True)
                return
        elif first:
            raise RuntimeError("The game exited before the keyboard could be enabled.")
        time.sleep(1)
    raise RuntimeError("Keyboard not verified within two minutes. "+last)

def choose_game():
    candidates=[Path(sys.executable).parent,Path.cwd(),
        Path(os.environ.get("ProgramFiles(x86)",r"C:\Program Files (x86)"))/
        "Steam"/"steamapps"/"common"/"DRAGON QUEST BUILDERS 2"]
    for path in candidates:
        if (path/"DQB2_EU.exe").is_file():return path.resolve()
    import tkinter as tk
    from tkinter import filedialog
    win=tk.Tk();win.withdraw()
    try: chosen=filedialog.askdirectory(title="Choose the Dragon Quest Builders 2 game folder")
    finally: win.destroy()
    require(chosen,"No game folder selected.")
    return Path(chosen).resolve()

def main():
    p=argparse.ArgumentParser(description="DQB2 Bulgarian keyboard - beta.2")
    p.add_argument("--game",type=Path)
    p.add_argument("--check",action="store_true",help="Verify files and selection only; do not launch or access memory.")
    args=p.parse_args()
    try:
        game=args.game.resolve() if args.game else choose_game()
        if args.check:
            preflight(game);print("PREFLIGHT OK - exact original files and Bulgarian beta.2 cache; no process accessed.")
        else: launch(game)
    except (Exception,KeyboardInterrupt) as exc:
        print("ERROR:",exc,file=sys.stderr)
        if not args.check and sys.stdin.isatty():input("Press Enter to close.")
        return 1
    if not args.check and sys.stdin.isatty():input("Press Enter to close.")
    return 0

if __name__=="__main__":sys.exit(main())
