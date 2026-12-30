"""DQB2 EU verified temporary keyboard data-table helper.
No executable code is injected, no file writes to the game or saves.
Based on the local proven Cyrillic keyboard pilot.
"""
import ctypes as c
import struct
from pathlib import Path

def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def keyboard(exe, pid, mode, created):
    check(mode in ("inspect","apply"), "mode")
    import psutil
    process = psutil.Process(pid)
    check(process.create_time() == created and Path(process.exe()) == exe, "process identity")
    src = exe.read_bytes()
    import hashlib
    check(hashlib.sha256(src).hexdigest() == "7d4952a7e020e206836b4a52e31073ddf4480ab7951ac80bd6316d5ffea06d33", "unsupported executable")
    k=c.WinDLL("kernel32",use_last_error=True)
    P=c.c_void_p;D=c.c_ulong;Z=c.c_size_t
    def api(name,result,*args):
        f=getattr(k,name);f.restype=result;f.argtypes=args;return f
    h=api("OpenProcess",P,D,D,D)(0x410 if mode=="inspect" else 0x438,0,pid)
    check(h,"game not accessible")
    try:
        mod=P();n=D()
        check(api('K32EnumProcessModules',D,P,P,D,P)(h,c.byref(mod),8,c.byref(n)) and mod.value,'module')
        path=c.create_unicode_buffer(1024)
        check(api('K32GetModuleFileNameExW',D,P,P,P,D)(h,mod,path,len(path)) and Path(path.value)==exe,'module path')
        check(psutil.Process(pid).create_time() == created, 'process identity')
        base=mod.value
        def read(addr,size):
         b=c.create_string_buffer(size);done=Z()
         check(api('ReadProcessMemory',D,P,P,P,Z,P)(h,addr,b,size,c.byref(done)) and done.value==size,'read')
         return b.raw
        def orig(fileoff,count):
         data=src[fileoff:fileoff+count*8]
         return b''.join(struct.pack('<Q',v-0x140000000+base if v else 0) for v, in struct.iter_unpack('<Q',data))
        latin=0x1337610;special=0x1337880
        def live_template(off,toggle):
         a=bytearray(orig(off,78))
         for i,r in [(49,toggle),(62,0xeed7e8),(75,0xeed830)]:
          check(not any(a[8*i:8*i+8]),'reserved')
          struct.pack_into('<Q',a,8*i,base+r)
         return bytes(a)
        normal=live_template(0x1336210,0xeeda38)+live_template(0x1336480,0xeed9f4)
        addr=base+latin
        letters='AóBëÅaÉîËçE○òÜÑeÁïüàßûKÖMHOúÙÚÎoØPCTÂùpcÈy♫XÇô℃œxÛÏÄ☆ŒÔ♥ÒÆÓáÀÊ'
        positions=[78+13*j+i for j in range(6) for i in range(12 if j==1 else 10)]
        check(len(set(letters))==len(letters)==len(positions)==62,'layout')
        strings=dict(zip(positions,letters))
        strings.update({49:'óÉ',62:'ÜïÈpüà',78+62:'ÜïÈpüà'})
        pool=bytearray();offsets={}
        for i,t in strings.items():
         offsets[i]=len(pool)
         pool.extend(t.encode()+b'\0')
        def model(start):
         out=bytearray(normal)
         for i,o in offsets.items():struct.pack_into('<Q',out,i*8,start+o)
         return bytes(out)
        def put(a,b):
         done=Z()
         check(api('WriteProcessMemory',D,P,P,P,Z,P)(h,a,bytes(b),len(b),c.byref(done)) and done.value==len(b) and read(a,len(b))==b,'keyboard data readback')
        old=read(addr,len(normal))
        if old==normal:state='stock'
        else:
         start=struct.unpack_from('<Q',old,78*8)[0]
         check(old==model(start) and read(start,len(pool))==pool,'unrecognized keyboard')
         state='bg'

        label=base+0x1336bf0
        english=struct.pack('<Q',base+0xeed7e8)
        caption=old[62*8:63*8]
        check(read(label,8) in [english,caption],'unknown Delete')
        before=read(label,8)
        check(before==(english if state=='stock' else caption),'unexpected language control')
        if mode=='apply' and state=='stock':
         # Only constant, non-executable, zero-terminated keyboard captions. Kept until game exit.
         start=api('VirtualAllocEx',P,P,P,Z,D,D)(h,None,len(pool),0x3000,4)
         check(start,'label storage')
         put(start,pool)
         goal=model(start)
        else:goal=old
        if goal!=old:
         check(read(addr,len(normal))==old,'drift')
         try:
          for i in strings:put(addr+8*i,goal[i*8:i*8+8])
          put(label,goal[62*8:63*8])
          check(read(addr,len(normal))==goal and read(label,8)==goal[62*8:63*8],'table mismatch')
         except BaseException:
          if read(label,8)!=before:put(label,before)
          for i in strings:
           if read(addr+8*i,8)==goal[i*8:i*8+8]:put(addr+8*i,old[i*8:i*8+8])
          raise

        return "bg" if mode=="apply" else state
    finally:
        api("CloseHandle",D,P)(h)
