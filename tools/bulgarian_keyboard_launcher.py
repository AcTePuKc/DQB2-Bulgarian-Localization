"""Standalone optional Bulgarian keyboard launcher 0.1.1 (Windows Steam EU).
Starts a fresh Steam game, checks the selected localization and its verified keyboard font,
and only changes the previously verified temporary keyboard data table.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import stat
import struct
import sys
import time
import psutil
from keyboard_bg_runtime import keyboard
from inventory_linkdata import RECORD, extract
from localization_delta import validate_rooms, validate_battle

APPID=1072420
PROFILE="steam-eu-1-7-3d"
VERSION="0.1.1"
STOCK={
    "DQB2_EU.exe":"7d4952a7e020e206836b4a52e31073ddf4480ab7951ac80bd6316d5ffea06d33",
    "LINKDATA_PATCH.IDX":"df8e27617f40316473b7b716b38e55b4cfca45493274c765b1538c93ec209905",
    "LINKDATA_PATCH.BIN":"5cc4a96123b8ea984aff7f9b108768e1eb6790586e9cccb1f4b55c9e10366180",
}
# Keyboard compatibility depends on the verified game and actual font resource,
# not on unrelated text changes or the localization's release version.
FONT_INDEX=784
FONT_SIZE=4194360
FONT_SHA="88a712ba7b5d7a570760410e598e79760a6ce1a58fab582017df6903a0e27065"
IDX_SIZE=2941184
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

def selected_identity(value):
    require(isinstance(value,dict) and set(value)=={"schema","selected"} and type(value["schema"]) is int and value["schema"]==1,
            "Invalid localization selection.")
    ident=value["selected"]
    keys={"id","locale","version","profile","idx_size","idx_sha256","bin_size","bin_sha256"}
    require(isinstance(ident,dict) and set(ident) in (keys,keys|{"manifest_sha256"}),
            "Enable Bulgarian localization in F1, close the game and try again.")
    pack=ident["id"]
    require(isinstance(pack,str) and len(pack)<=64 and re.fullmatch(r"bulgarian-translation-[a-z0-9]+(?:-[a-z0-9]+)*",pack),
            "Unsupported Bulgarian package ID.")
    require(ident["locale"]=="bg" and ident["profile"]==PROFILE and isinstance(ident["version"],str)
            and re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+-]{0,31}",ident["version"]),
            "Unsupported Bulgarian language profile.")
    require(type(ident["idx_size"]) is int and ident["idx_size"]==IDX_SIZE and type(ident["bin_size"]) is int
            and 0<ident["bin_size"]<=4*1024**3,"Invalid archive sizes.")
    require(all(isinstance(ident[k],str) and re.fullmatch(r"[0-9a-f]{64}",ident[k]) for k in ("idx_sha256","bin_sha256","manifest_sha256") if k in ident),
            "Invalid archive fingerprints.")
    return ident

def selection(game):
    root=game/"mods"/"localization-cache"
    plain(game,True);plain(game/"mods",True);plain(root,True)
    ident=selected_identity(read_json(root/"selection.json"))
    cache=root/ident["id"];plain(cache,True)
    m=read_json(cache/"manifest.json")
    base={"schema","type","id","name","locale","version","profile","restart_required","idx","bin"}
    require(isinstance(m,dict) and type(m.get("schema")) is int and m["schema"] in (1,2,3),
            "Unsupported language manifest schema.")
    schema=m["schema"]
    expected=base|({"room_labels"} if schema>=2 else set())|({"battle_banner"} if schema==3 else set())
    require(set(m)==expected and m["type"]=="language" and m["restart_required"] is True and
            isinstance(m["name"],str) and 0<len(m["name"])<=128 and
            all(m.get(k)==ident[k] for k in ("id","locale","version","profile")) and
            m.get("idx")=={"size":ident["idx_size"],"sha256":ident["idx_sha256"]} and
            m.get("bin")=={"size":ident["bin_size"],"sha256":ident["bin_sha256"]},
            "Unexpected Bulgarian localization manifest.")
    if schema>=2:
        require("manifest_sha256" in ident and hashlib.sha256(json.dumps(m,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()==ident["manifest_sha256"],
                "Selected manifest changed.")
        rooms=m["room_labels"]
        # Older schema 2 packs may omit the optional Field selector.
        if schema==2 and isinstance(rooms,dict) and "field_gender" not in rooms:
            rooms={**rooms,"field_gender":"M"}
        validate_rooms(rooms)
    else:
        require("manifest_sha256" not in ident,"Unexpected schema-1 manifest fingerprint.")
    if schema==3:
        image=m["battle_banner"]
        validate_battle(image)
        banner=cache/"battle_banner.bgra"
        require(plain(banner).st_size==image["size"] and digest(banner)==image["sha256"],
                "Unexpected battle banner.")
    return cache,ident

def check_keyboard_font(cache,identity):
    # Bound the decoder to this single known-size resource, never arbitrary data.
    require(plain(cache/"LINKDATA_PATCH.IDX").st_size==identity["idx_size"] and plain(cache/"LINKDATA_PATCH.BIN").st_size==identity["bin_size"],"Keyboard cache changed.")
    with (cache/"LINKDATA_PATCH.IDX").open("rb") as idx:
        idx.seek(FONT_INDEX*RECORD.size)
        record=RECORD.unpack(idx.read(RECORD.size))
    off,raw,stored,flag=record
    require(raw==FONT_SIZE and 0<stored<=8*1024*1024 and off+stored<=identity["bin_size"] and flag in (0,1),
            "Unrecognized keyboard font resource.")
    with (cache/"LINKDATA_PATCH.BIN").open("rb") as f:
        font=extract(f,record,True)
    require(hashlib.sha256(font).hexdigest()==FONT_SHA,
            "The keyboard font changed. A new keyboard compatibility update is needed.")

def preflight(game):
    require(struct.calcsize("P")==8,"64-bit launcher required.")
    cache,identity=selection(game)
    for name,sha in STOCK.items():
        plain(game/name)
        require(digest(game/name)==sha,"Unsupported original game file: "+name)
    for name,sizekey,shakey in (("LINKDATA_PATCH.IDX","idx_size","idx_sha256"),("LINKDATA_PATCH.BIN","bin_size","bin_sha256")):
        require(plain(cache/name).st_size==identity[sizekey] and digest(cache/name)==identity[shakey],
                "Unexpected Bulgarian cache: "+name)
    check_keyboard_font(cache,identity)
    plain(game/"dinput8.dll")
    return cache,identity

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
    cache,identity_before=preflight(game)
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
                require(selection(game)==(cache,identity_before),"Selected archive manifest changed during startup.")
                check_keyboard_font(cache,identity_before)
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
    p=argparse.ArgumentParser(description="DQB2 Bulgarian keyboard "+VERSION)
    p.add_argument("--game",type=Path)
    p.add_argument("--check",action="store_true",help="Verify files and selection only; do not launch or access memory.")
    args=p.parse_args()
    try:
        game=args.game.resolve() if args.game else choose_game()
        if args.check:
            preflight(game);print("PREFLIGHT OK - exact original game and compatible Bulgarian keyboard font; no process accessed.")
        else: launch(game)
    except (Exception,KeyboardInterrupt) as exc:
        print("ERROR:",exc,file=sys.stderr)
        if not args.check and sys.stdin.isatty():input("Press Enter to close.")
        return 1
    if not args.check and sys.stdin.isatty():input("Press Enter to close.")
    return 0

if __name__=="__main__":sys.exit(main())
