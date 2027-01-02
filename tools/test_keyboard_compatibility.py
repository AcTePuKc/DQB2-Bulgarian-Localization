"""Synthetic compatibility probes; no game installation or process access."""
import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import bulgarian_keyboard_launcher as k
from inventory_linkdata import RECORD

def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,m):p.write_text(json.dumps(m),encoding="utf-8")
def canonical(m):return sha(json.dumps(m,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode())
class Compatibility(unittest.TestCase):
    def test_version_independent_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            game=Path(d);root=game/"mods/localization-cache";root.mkdir(parents=True)
            font=b"synthetic verified font"; stock={n:sha(n.encode()) for n in k.STOCK}
            for n in stock:(game/n).write_bytes(n.encode())
            (game/"dinput8.dll").write_bytes(b"synthetic")
            with patch.multiple(k,STOCK=stock,FONT_SIZE=len(font),FONT_SHA=sha(font)):
                for version in ("0.1.0-beta.1","0.1.0-beta.2","0.1.0-beta.3","9.9.9-beta.999"):
                    pack="bulgarian-translation-"+version.replace(".","-")
                    cache=root/pack;cache.mkdir()
                    idx=bytearray(k.IDX_SIZE);RECORD.pack_into(idx,k.FONT_INDEX*RECORD.size,0,len(font),len(font),0)
                    (cache/"LINKDATA_PATCH.IDX").write_bytes(idx)
                    blob=font+version.encode();(cache/"LINKDATA_PATCH.BIN").write_bytes(blob)
                    ident={"id":pack,"locale":"bg","version":version,"profile":k.PROFILE,"idx_size":len(idx),"idx_sha256":sha(idx),"bin_size":len(blob),"bin_sha256":sha(blob)}
                    manifest={"schema":1,"id":pack,"locale":"bg","version":version,"profile":k.PROFILE,"name":"Bulgarian","type":"language","restart_required":True,"idx":{"size":len(idx),"sha256":sha(idx)},"bin":{"size":len(blob),"sha256":sha(blob)}}
                    save(cache/"manifest.json",manifest);save(root/"selection.json",{"schema":1,"selected":ident})
                    self.assertEqual(k.preflight(game),(cache,ident))
                # Hash-consistent edited archive with wrong font must still be refused.
                wrong=b"X"+blob[1:];(cache/"LINKDATA_PATCH.BIN").write_bytes(wrong)
                manifest["bin"]["sha256"]=ident["bin_sha256"]=sha(wrong)
                save(cache/"manifest.json",manifest);save(root/"selection.json",{"schema":1,"selected":ident})
                with self.assertRaisesRegex(RuntimeError,"font changed"):k.preflight(game)
                ident["id"]="../wrong";save(root/"selection.json",{"schema":1,"selected":ident})
                with self.assertRaisesRegex(RuntimeError,"package ID"):k.preflight(game)

if __name__=="__main__":unittest.main()
