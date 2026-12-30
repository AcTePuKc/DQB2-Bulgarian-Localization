"""Read-only LINKDATA inventory: classify candidate UTF-8 tables and font signatures.

Raw assets remain in the game installation. Output is metadata, not a resource dump.
"""
import argparse, collections, hashlib, json, re, struct, time, zlib
from pathlib import Path

RECORD=struct.Struct("<QQQQ")
MAX_RAW=256*1024*1024
FONT_SIG=(b"G1N",b"GN1G",b"G1F",b"F1G",b"FONT",b"font",b"FNT",b"OTTO",b"ttcf",b"wOFF",b"wOF2",b"GFNT",b"SFNT")
def align(n): return (n+127)//128*128

def extract(f, record, full=False):
    off, raw, stored, flag=record
    if raw>MAX_RAW or stored>MAX_RAW: raise ValueError("resource limit")
    f.seek(off)
    if flag==0:
        if raw!=stored: raise ValueError("raw length mismatch")
        result=f.read(stored if full else min(stored,65536))
        return result
    if flag!=1: raise ValueError("unknown flag")
    header=f.read(12)
    cap,n,declared=struct.unpack("<III",header)
    if not 0<cap<=4*1024*1024 or not 0<n<=16384 or declared!=raw:
        raise ValueError("invalid chunk header")
    lengths=struct.unpack("<"+"I"*n,f.read(4*n))
    pos=align(12+4*n)
    chunks=[]
    for size in lengths if full else lengths[:1]:
        if not 0 < size or pos+size>stored: raise ValueError("chunk extent")
        f.seek(off+pos)
        chunk=f.read(size)
        expected=min(cap,raw-len(chunks)*cap)
        if size==expected:
            payload=chunk
        else:
            if size<4 or struct.unpack_from("<I",chunk)[0]!=size-4:
                raise ValueError("chunk size")
            dec=zlib.decompressobj()
            payload=dec.decompress(chunk[4:],cap+1)
            if not dec.eof or dec.unconsumed_tail or len(payload)!=expected:
                raise ValueError("invalid zlib chunk")
        chunks.append(payload)
        pos=align(pos+size)
    result=b"".join(chunks)
    if full and len(result)!=raw: raise ValueError("decoded length mismatch")
    return result

def potential(data, size):
    if len(data)<72 or any(data[4:64]): return False
    n=struct.unpack_from("<I",data)[0]
    return 0<n<=100000 and 64+8*n<=size

def inspect_table(data):
    n=struct.unpack_from("<I",data)[0]
    start=64+n*4
    if start>=len(data): return None
    ids=struct.unpack_from("<"+"I"*n,data,64)
    if len(set(ids))!=n: return None
    # First field of known schemas is the start of the string pool.
    first_target=start+struct.unpack_from("<I",data,start)[0]
    pool_bytes=first_target-start
    if pool_bytes%(4*n): return None
    cols=pool_bytes//(4*n)
    if not 1<=cols<=32: return None
    end=first_target
    if end>=len(data): return None
    text_columns=[]
    fields=[]
    for col in range(cols):
        values=[]
        try:
            for row in range(n):
                p=start+4*(row*cols+col)
                target=p+struct.unpack_from("<I",data,p)[0]
                if not end<=target<len(data): raise ValueError("not a text pointer")
                terminator=data.find(bytes([0]),target)
                if terminator<0: raise ValueError("unterminated")
                value=data[target:terminator].decode("utf-8")
                if any(ord(c)<32 and c not in "\t\n\r" for c in value):
                    raise ValueError("control data")
                values.append(value)
        except (ValueError,UnicodeDecodeError): continue
        text_columns.append(col)
        fields.extend(values)
    if not text_columns or text_columns[0]!=0: return None
    nonempty=[v for v in fields if v]
    choices=[dict(rows=n,cols=cols,text_columns=text_columns,fields=len(fields),
       nonempty=len(nonempty),unique_nonempty=len(set(nonempty)),
       ids_sha256=hashlib.sha256(data[64:start]).hexdigest(),
       text_chars=sum(map(len,nonempty)),
       latin_chars=sum(c.isascii() and c.isalpha() for v in nonempty for c in v),
       cjk_chars=sum(0x3040<=ord(c)<=0x9fff or 0xac00<=ord(c)<=0xd7af for v in nonempty for c in v),
       sample=next((v[:100] for v in nonempty if len(v)>3),""),
       sample2=next((v[:120] for v in nonempty if len(v)>40),""))]
    return choices[0] if len(choices)==1 else None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("game",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    tables=[]; candidates=[]; fonts=[]; errors=[]; magic=collections.Counter()
    for suffix in ("","_PATCH"):
        index=(args.game/f"LINKDATA{suffix}.IDX").read_bytes()
        records=list(RECORD.iter_unpack(index))
        with (args.game/f"LINKDATA{suffix}.BIN").open("rb") as f:
            for i,record in enumerate(records):
                off,raw,stored,flag=record
                if not raw or not stored: continue
                try:
                    first=extract(f,record)
                    magic[(suffix,first[:4].hex())]+=1
                    if potential(first,raw):
                        data=first if len(first)==raw else extract(f,record,True)
                        result=inspect_table(data)
                        if result:
                            tables.append(dict(archive=suffix or "base",index=i,raw_size=raw,**result))
                        else: candidates.append(dict(archive=suffix or "base",index=i,raw_size=raw,rows=struct.unpack_from("<I",first)[0]))
                    sig=[x.decode("ascii") for x in FONT_SIG if x in first[:64]]
                    sig.extend(x.decode("ascii")+"@"+str(first.find(x)) for x in (b"GN1G",b"G1NG",b"GFNT",b"ttcf",b"wOF2") if x in first[64:])
                    # SFNT/TrueType header with plausible table count at offset 0
                    if first.startswith(bytes([0,1,0,0])) and len(first)>=12 and 0<struct.unpack_from(">H",first,4)[0]<100:
                        sig.append("possible-sfnt")
                    if sig: fonts.append(dict(archive=suffix or "base",index=i,raw_size=raw,signatures=sig,header=first[:32].hex()))
                except (ValueError,OSError,struct.error,zlib.error) as exc:
                    errors.append(dict(archive=suffix or "base",index=i,reason=str(exc)))
                if i and i%10000==0: print(f"{suffix or 'base'} {i}: {len(tables)} tables; {len(errors)} failures",flush=True)
    out=dict(tables=tables,unclassified_candidates=candidates,font_candidates=fonts,errors=errors,
        common_magic=[(a,b,n) for (a,b),n in magic.most_common(100)])
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"{len(tables)} candidate tables; {sum(t['fields'] for t in tables)} fields; {len(candidates)} unclassified; {len(fonts)} font signatures; {len(errors)} errors",flush=True)
if __name__=="__main__":
    main()
