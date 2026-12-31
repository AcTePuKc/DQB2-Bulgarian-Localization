"""Build and apply a resource-wise localization delta, without shipping game archives.

Developer creation uses an owned, locally verified QA cache. Player apply reads
the original verified game resources and creates a new standalone loader cache.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import struct
import uuid
import zipfile
import zlib

from inventory_linkdata import extract, RECORD, align

PROFILE = "steam-eu-1-7-3d"
VERSION = "0.1.0-beta.2"
PACK_ID = "bulgarian-translation-0-1-0-beta-2"
BATTLE_FILE = "battle_banner.bgra"
BATTLE_SIZE = 22369620
MAX_RAW = 64 * 1024 * 1024
MAX_TOTAL = 256 * 1024 * 1024
IDX = "LINKDATA_PATCH.IDX"
BIN = "LINKDATA_PATCH.BIN"
BASE_IDX = "LINKDATA.IDX"
BASE_BIN = "LINKDATA.BIN"
STOCK = {
    "DQB2_EU.exe": "7d4952a7e020e206836b4a52e31073ddf4480ab7951ac80bd6316d5ffea06d33",
    IDX: "df8e27617f40316473b7b716b38e55b4cfca45493274c765b1538c93ec209905",
    BIN: "5cc4a96123b8ea984aff7f9b108768e1eb6790586e9cccb1f4b55c9e10366180",
    BASE_IDX: "b1b5971e79014da933be8216e4976d36657cae1102db78315c9a44f49cef57af",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def plain(path, directory=False):
    s = path.lstat()
    if getattr(s, "st_file_attributes", 0) & 0x400 or path.is_symlink():
        raise ValueError(f"Unsafe link: {path.name}")
    if directory:
        if not stat.S_ISDIR(s.st_mode):
            raise ValueError(f"Expected directory: {path.name}")
    elif not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        raise ValueError(f"Expected plain file: {path.name}")
    return s


def stock_indexes(game):
    plain(game, True)
    for name, expected in STOCK.items():
        plain(game / name)
        if sha_file(game / name) != expected:
            raise ValueError(f"Incorrect original {name}; this beta supports the verified Steam EU build only.")
    plain(game / BASE_BIN)
    base_idx = (game / BASE_IDX).read_bytes()
    patch_idx = (game / IDX).read_bytes()
    if len(base_idx) != len(patch_idx) or len(patch_idx) % RECORD.size:
        raise ValueError("Incorrect archive index length")
    return base_idx, patch_idx


def resource(base_idx, patch_idx, base, patch, i):
    p = RECORD.unpack_from(patch_idx, i * RECORD.size)
    if p[1] and p[2]:
        source, rec, f = "patch", p, patch
    else:
        source, rec, f = "base", RECORD.unpack_from(base_idx, i * RECORD.size), base
    if not 0 < rec[1] <= MAX_RAW or not 0 < rec[2] <= MAX_RAW:
        raise ValueError(f"Unsupported original resource {i}")
    raw = extract(f, rec, True)
    if len(raw) != rec[1]:
        raise ValueError(f"Truncated original resource {i}")
    return source, raw


def xor_bytes(a, b):
    if len(a) != len(b):
        raise ValueError("XOR length mismatch")
    return (int.from_bytes(a, "little") ^ int.from_bytes(b, "little")).to_bytes(len(a), "little")


def difference(original, changed):
    n = min(len(original), len(changed))
    # Overlapping bytes are XOR differences, not the original or target.
    # Only newly appended bytes are literals (e.g. translated strings).
    return xor_bytes(original[:n], changed[:n]) + changed[n:]


def apply_difference(original, delta):
    n = min(len(original), len(delta))
    return xor_bytes(original[:n], delta[:n]) + delta[n:]


def pack(raw, cap):
    if not 0 < cap <= 4 * 1024 * 1024:
        raise ValueError("Unsupported archive chunk size")
    blocks = []
    for i in range(0, len(raw), cap):
        part = raw[i:i+cap]
        compressed = zlib.compress(part, 9)
        candidate = struct.pack("<I", len(compressed)) + compressed
        blocks.append(candidate if len(candidate) < len(part) else part)
    if not blocks or len(blocks) > 16384:
        raise ValueError("Unsupported chunk count")
    head = struct.pack("<III", cap, len(blocks), len(raw)) + struct.pack("<" + "I"*len(blocks), *(len(x) for x in blocks))
    def pad(b):
        return b + bytes(align(len(b)) - len(b))
    return pad(head) + b"".join(pad(b) for b in blocks)


def zip_write(z, name, data):
    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    z.writestr(info, data)


def create_payload(game, qa, output, progress=print):
    base_idx, patch_idx = stock_indexes(game)
    plain(qa, True)
    for n in (IDX, BIN):
        plain(qa / n)
    target_idx = (qa / IDX).read_bytes()
    if len(target_idx) != len(patch_idx):
        raise ValueError("QA index length mismatch")
    # QA package is a locally validated schema-3 cache; do not copy its
    # original archives into the distributable ZIP.
    plain(qa / "manifest.json")
    plain(qa / BATTLE_FILE)
    qa_meta = json.loads((qa / "manifest.json").read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_keys)
    if qa_meta.get("schema") != 3 or qa_meta.get("profile") != PROFILE:
        raise ValueError("Expected verified schema-3 QA cache")
    for name, key in ((IDX, "idx"), (BIN, "bin")):
        if qa_meta[key] != {"size": (qa/name).stat().st_size, "sha256": sha_file(qa/name)}:
            raise ValueError("QA archive integrity mismatch")
    rooms = qa_meta["room_labels"]
    validate_rooms(rooms)
    battle = qa_meta["battle_banner"]
    validate_battle(battle)
    if (qa/BATTLE_FILE).stat().st_size != BATTLE_SIZE:
        raise ValueError("Incorrect QA banner size")
    banner = (qa/BATTLE_FILE).read_bytes()
    if digest(banner) != battle["sha256"]:
        raise ValueError("QA banner integrity mismatch")
    changes = []
    raw_total = 0
    with (game / BASE_BIN).open("rb") as base, (game / BIN).open("rb") as patch, (qa / BIN).open("rb") as target, zipfile.ZipFile(output, "x", compresslevel=9) as z:
        for i in range(len(patch_idx)//RECORD.size):
            off = i * RECORD.size
            if patch_idx[off:off+RECORD.size] == target_idx[off:off+RECORD.size]:
                continue
            source, original = resource(base_idx, patch_idx, base, patch, i)
            rec = RECORD.unpack_from(target_idx, off)
            if not 0 < rec[1] <= MAX_RAW or not 0 < rec[2] <= MAX_RAW or rec[3] != 1:
                raise ValueError(f"Unsupported QA resource {i}")
            target.seek(rec[0])
            cap = struct.unpack("<I", target.read(4))[0]
            changed = extract(target, rec, True)
            if len(changed) != rec[1]:
                raise ValueError(f"Truncated QA resource {i}")
            if changed == original:
                continue
            delta = difference(original, changed)
            if apply_difference(original, delta) != changed:
                raise ValueError(f"Delta roundtrip failed: {i}")
            raw_total += len(delta)
            if raw_total > MAX_TOTAL:
                raise ValueError("Payload resource budget exceeded")
            name = f"resources/{i:06d}.xor"
            zip_write(z, name, delta)
            changes.append({
                "index": i, "source": source, "source_size": len(original),
                "source_sha256": digest(original), "target_size": len(changed),
                "target_sha256": digest(changed), "delta_sha256": digest(delta),
                "cap": cap,
            })
        zip_write(z, BATTLE_FILE, banner)
        metadata = {"schema": 2, "profile": PROFILE, "version": VERSION,
                    "pack_id": PACK_ID, "stock": STOCK, "resources": changes,
                    "room_labels": rooms, "battle_banner": battle}
        zip_write(z, "manifest.json", json.dumps(metadata, separators=(",", ":")).encode())
    progress(f"Created resource differences only: {len(changes)} resources, {output.stat().st_size:,} bytes.")
    return metadata


def reject_duplicate_keys(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Duplicate JSON key")
        result[k] = v
    return result


def valid_hash(h):
    return isinstance(h, str) and len(h) == 64 and all(c in "0123456789abcdef" for c in h)


def validate_rooms(rooms):
    if not isinstance(rooms,dict) or set(rooms) != {"encoding","sizes","ambience","field_gender"} or rooms["encoding"] != "eu-carrier-v1" or rooms["field_gender"] not in ("M","F","N"):
        raise ValueError("Invalid room metadata")
    for group, names in (("sizes", {"tiny","small","large","enormous"}), ("ambience", {"cute","cool","natural","flamboyant","cheeky"})):
        bank = rooms[group]
        if not isinstance(bank,dict) or set(bank) != names:
            raise ValueError("Invalid room bank")
        for forms in bank.values():
            if not isinstance(forms,dict) or set(forms) != {"M","F","N"}:
                raise ValueError("Invalid room grammar")
            for word in forms.values():
                if not isinstance(word,str) or not 2 <= len(word.encode("utf-8")) <= 31 or len(word)>17 or not word.endswith(" ") or word.startswith(" ") or "  " in word:
                    raise ValueError("Invalid room descriptor")
                for c in word:
                    if not ("a"<=c<="z" or "A"<=c<="Z" or c==" " or 0xc0<=ord(c)<=0xff and ord(c) not in (0xd7,0xf7) or ord(c) in (0x152,0x153,0x2103,0x2606,0x2665,0x266b,0x25cb)):
                        raise ValueError("Unsupported room descriptor character")


def validate_battle(battle):
    if not isinstance(battle,dict) or set(battle)!={"size","sha256"} or type(battle["size"]) is not int or battle["size"]!=BATTLE_SIZE or not valid_hash(battle["sha256"]):
        raise ValueError("Invalid battle banner metadata")


def load_payload(z):
    infos = z.infolist()
    if not 1 < len(infos) <= 10002 or len({i.filename for i in infos}) != len(infos):
        raise ValueError("Invalid payload inventory")
    if any((i.external_attr >> 16) & 0o170000 == 0o120000 or i.is_dir() or PurePosixPath(i.filename).is_absolute() or ".." in PurePosixPath(i.filename).parts or "\\" in i.filename or ":" in i.filename for i in infos):
        raise ValueError("Invalid payload member")
    m = z.getinfo("manifest.json")
    if m.file_size > 8 * 1024 * 1024:
        raise ValueError("Payload manifest too large")
    j = json.loads(z.read(m), object_pairs_hook=reject_duplicate_keys)
    if set(j) != {"schema","profile","version","pack_id","stock","resources","room_labels","battle_banner"} or j["schema"] != 2 or j["profile"] != PROFILE or j["version"] != VERSION or j["pack_id"] != PACK_ID or j["stock"] != STOCK or not isinstance(j["resources"],list):
        raise ValueError("Unsupported payload identity")
    validate_rooms(j["room_labels"])
    validate_battle(j["battle_banner"])
    if z.getinfo(BATTLE_FILE).file_size!=BATTLE_SIZE or digest(z.read(BATTLE_FILE))!=j["battle_banner"]["sha256"]:
        raise ValueError("Corrupt battle banner")
    expected = {"manifest.json",BATTLE_FILE}
    prior = -1
    total = 0
    for e in j["resources"]:
        if set(e)!={"index","source","source_size","source_sha256","target_size","target_sha256","delta_sha256","cap"}:
            raise ValueError("Invalid resource metadata")
        i = e["index"]
        if type(i) is not int or i <= prior or i >= 100000 or e["source"] not in ("base","patch"):
            raise ValueError("Invalid resource index/order")
        prior = i
        if not all(type(e[k]) is int and 0<e[k]<=MAX_RAW for k in ("source_size","target_size")) or type(e["cap"]) is not int or not 0<e["cap"]<=4*1024*1024:
            raise ValueError("Invalid resource size")
        if not all(valid_hash(e[k]) for k in ("source_sha256","target_sha256","delta_sha256")):
            raise ValueError("Invalid resource fingerprint")
        name = f"resources/{i:06d}.xor"
        if z.getinfo(name).file_size != e["target_size"]:
            raise ValueError("Incorrect resource delta length")
        expected.add(name); total += e["target_size"]
        if total>MAX_TOTAL:raise ValueError("Payload resource budget exceeded")
    if expected != {i.filename for i in infos}:
        raise ValueError("Unexpected payload member")
    return j


def make_dir(path):
    if not path.exists():
        path.mkdir()
    plain(path, True)


def build_cache(game, payload, cache_root, progress=print):
    """Write a new versioned cache only. Never overwrite originals or selection."""
    base_idx, patch_idx = stock_indexes(game)
    # Caller chooses either an isolated test directory or the game's exact
    # mods/localization-cache. All parents must already be plain directories.
    make_dir(cache_root)
    final = cache_root / PACK_ID
    if final.exists():
        raise FileExistsError("This version is already installed. Existing files are not overwritten.")
    stage = cache_root / (".build-" + uuid.uuid4().hex)
    stage.mkdir()
    try:
        idx = bytearray(patch_idx)
        with zipfile.ZipFile(payload) as z:
            data = load_payload(z)
            with (stage/BATTLE_FILE).open("xb") as banner:
                banner.write(z.read(BATTLE_FILE));banner.flush();os.fsync(banner.fileno())
            if sha_file(stage/BATTLE_FILE)!=data["battle_banner"]["sha256"]:
                raise ValueError("Battle banner write verification failed")
            with (game / BASE_BIN).open("rb") as base, (game / BIN).open("rb") as patch, (stage / BIN).open("xb") as out:
                shutil.copyfileobj(patch, out, 1024*1024)
                for count, e in enumerate(data["resources"],1):
                    i = e["index"]
                    if i >= len(idx)//RECORD.size:
                        raise ValueError("Resource index outside game")
                    source, original = resource(base_idx, patch_idx, base, patch, i)
                    if source != e["source"] or len(original) != e["source_size"] or digest(original) != e["source_sha256"]:
                        raise ValueError(f"Original resource {i} does not match the supported game.")
                    delta = z.read(f"resources/{i:06d}.xor")
                    if digest(delta) != e["delta_sha256"]:
                        raise ValueError(f"Corrupt resource difference {i}")
                    changed = apply_difference(original, delta)
                    if len(changed) != e["target_size"] or digest(changed) != e["target_sha256"]:
                        raise ValueError(f"Resource {i} reconstruction failed.")
                    packed = pack(changed, e["cap"])
                    # Every encoded resource is independently decoded before
                    # publishing the cache; no mixed native archive pair.
                    import io
                    if extract(io.BytesIO(packed),(0,len(changed),len(packed),1),True)!=changed:
                        raise ValueError(f"Archive roundtrip failed: {i}")
                    pos = out.tell();offset=(pos+255)//256*256
                    out.write(bytes(offset-pos));out.write(packed)
                    RECORD.pack_into(idx,i*RECORD.size,offset,len(changed),len(packed),1)
                    if count%250==0 or count==len(data["resources"]):
                        progress(f"Rebuilt and verified {count}/{len(data['resources'])} resources.")
                out.flush();os.fsync(out.fileno())
        with (stage / IDX).open("xb") as f:
            f.write(idx);f.flush();os.fsync(f.fileno())
        # Independent final on-disk verification of all affected resource bytes.
        with (stage / BIN).open("rb") as f:
            h=hashlib.sha256();remaining=(game/BIN).stat().st_size
            while remaining:
                block=f.read(min(remaining,1024*1024))
                if not block:raise ValueError("Truncated copied original prefix")
                h.update(block);remaining-=len(block)
            if h.hexdigest()!=STOCK[BIN]:raise ValueError("Copied original prefix differs")
            for e in data["resources"]:
                if digest(extract(f,RECORD.unpack_from(idx,e["index"]*RECORD.size),True))!=e["target_sha256"]:
                    raise ValueError("Final cache verification failed")
        if sha_file(game / BIN)!=STOCK[BIN] or sha_file(game / IDX)!=STOCK[IDX]:
            raise ValueError("Original archives changed during build")
        manifest = {
            "schema": 3, "type": "language", "id": PACK_ID, "name": "Bulgarian localization",
            "locale": "bg", "version": VERSION, "profile": PROFILE, "restart_required": True,
            "idx": {"size": (stage/IDX).stat().st_size,"sha256":sha_file(stage/IDX)},
            "bin": {"size": (stage/BIN).stat().st_size,"sha256":sha_file(stage/BIN)},
            "room_labels": data["room_labels"], "battle_banner": data["battle_banner"],
        }
        (stage/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
        if final.exists():raise FileExistsError("Destination was created concurrently")
        stage.rename(final)
        progress("Cache verified. Start the game, select Bulgarian localization, close and start again.")
        return final
    except BaseException:
        # Only our own unpublished stage, at its checked absolute path.
        if stage.exists() and stage.parent.resolve()==cache_root.resolve() and stage.name.startswith(".build-"):
            plain(stage, True)
            shutil.rmtree(stage)
        raise


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="cmd",required=True)
    c=sub.add_parser("create");c.add_argument("game",type=Path);c.add_argument("qa",type=Path);c.add_argument("payload",type=Path)
    b=sub.add_parser("apply");b.add_argument("game",type=Path);b.add_argument("payload",type=Path);b.add_argument("cache_root",type=Path)
    a=ap.parse_args()
    if a.cmd=="create":create_payload(a.game.absolute(),a.qa.absolute(),a.payload.absolute())
    else:build_cache(a.game.absolute(),a.payload.absolute(),a.cache_root.absolute())

if __name__=="__main__":main()
