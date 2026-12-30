"""Fail if unreviewed artifacts, game archives, personal paths or credentials are tracked."""
import re,subprocess
from pathlib import Path

root=Path(__file__).resolve().parents[1]
files=subprocess.check_output(["git","ls-files","-z"],cwd=root).decode("utf-8").split("\0")
for n in filter(None,files):
    p=root/n
    assert not p.is_symlink(),n
    assert not re.search(r"(?i)(?:^|/)(?:\.work|saves?|logs?|build|dist|out)(?:/|$)|LINKDATA.*\.(?:BIN|IDX)$|\.(?:exe|dll|vdf|log|rar|7z)$",n),n
    assert not re.search(r"\.zip$",n,re.I) or n=="bulgarian-differences.zip",n
    if p.suffix.lower() in {".py",".md",".txt",".yml",".mjs",".json"}:
        t=p.read_text(encoding="utf-8-sig",errors="strict")
        assert not re.search(r"(?i)[A-Z]:[/\\]+(?:Users[/\\]+[^/\\]+[/\\]|WebStuff[/\\]|MyGame[/\\])",t),n
        assert not re.search(r"(?i)[\\w.+-]+@gmail\.com",t),n
print("Tracked source hygiene passed")
