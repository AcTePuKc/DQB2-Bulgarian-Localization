"""Build self-contained Windows release archives from the reviewed delta."""
from pathlib import Path
import hashlib, json, os, re, subprocess, sys, zipfile
from localization_delta import load_payload, VERSION

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"out"
PAYLOAD=ROOT/"bulgarian-differences.zip"
SUM=ROOT/"payload.sha256"
LICENSES=sorted(p for p in (ROOT/"licenses").iterdir() if p.is_file())

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def verify_source():
    v=(ROOT/"VERSION").read_text().strip()
    assert v==VERSION and re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?",v)
    assert sha(PAYLOAD)==SUM.read_text().strip()
    with zipfile.ZipFile(PAYLOAD) as z:
        m=load_payload(z)
        assert z.testzip() is None
        assert set(z.namelist())=={"manifest.json"}|{f"resources/{x['index']:06d}.xor" for x in m["resources"]}
    return v

def run(args):
    subprocess.run(args,cwd=ROOT,check=True)

def archive(name,files):
    target=OUT/name
    with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for filename,source in files:
            z.write(source,filename)
    with zipfile.ZipFile(target) as z:
        assert z.namelist()==[n for n,_ in files] and z.testzip() is None
        for n,p in files:
            assert hashlib.sha256(z.read(n)).hexdigest()==sha(p)
    return target

def build():
    v=verify_source()
    OUT.mkdir(exist_ok=True)
    builddir=ROOT/"build"
    dist=ROOT/"dist"
    common=[sys.executable,"-m","PyInstaller","--noconfirm","--onefile","--noupx","--distpath",str(dist),"--workpath",str(builddir),"--specpath",str(builddir)]
    run(common+["--windowed","--name","DQB2-Bulgarian-Setup","--add-data",str(PAYLOAD)+os.pathsep+".","--add-data",str(SUM)+os.pathsep+".","tools/bulgarian_setup.py"])
    run(common+["--console","--name","DQB2-Bulgarian-Keyboard","tools/bulgarian_keyboard_launcher.py"])
    setup=dist/"DQB2-Bulgarian-Setup.exe";keyboard=dist/"DQB2-Bulgarian-Keyboard.exe"
    run([str(setup),"--self-test"])
    run([str(keyboard),"--help"])
    main_notices=[("licenses/"+p.name,p) for p in LICENSES if p.name!="psutil-LICENSE.txt"]
    notices=[("licenses/"+p.name,p) for p in LICENSES]
    main=archive(f"DQB2-Bulgarian-Localization-{v}.zip",[("DQB2-Bulgarian-Setup.exe",setup),("START-HERE.md",ROOT/"README.md"),("NOTICE.md",ROOT/"NOTICE.md")]+main_notices)
    key=archive(f"DQB2-Bulgarian-Keyboard-{v}.zip",[("DQB2-Bulgarian-Keyboard.exe",keyboard),("START-HERE.md",ROOT/"docs/BULGARIAN-KEYBOARD.md")]+notices)
    sources=["README.md","NOTICE.md","DEVELOPER-BUILD.txt","VERSION","requirements-build.txt","bulgarian-differences.zip","payload.sha256","tools/bulgarian_setup.py","tools/localization_delta.py","tools/inventory_linkdata.py","tools/keyboard_bg_runtime.py","tools/bulgarian_keyboard_launcher.py","tools/release.py","docs/BULGARIAN-KEYBOARD.md"]
    src=archive(f"DQB2-Bulgarian-Developer-Source-{v}.zip",[(n,ROOT/n) for n in sources]+notices)
    (OUT/"SHA256SUMS.txt").write_text("".join(f"{sha(p)}  {p.name}\n" for p in (main,key,src)),encoding="ascii")
    print("Built and verified all three packages.")

if __name__=="__main__":
    if "--verify-source" in sys.argv: print("Verified payload version",verify_source())
    else:build()
