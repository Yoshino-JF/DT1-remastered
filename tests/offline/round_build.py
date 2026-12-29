"""Build RC5 from our exact RC4. Keep all RC4 save data and reward fields."""
from gold_display import root,native,ndk,ZipFile,hashlib,tempfile,subprocess,Path,UnityPy,re,strings,arena
import struct
src=root/'rc4/Dead-Trigger-2.3.5-Janfors-RC4-arm64.apk'
out=root/'rc5'
hooks={
 0x1628bb8:'instant',0x162d6ac:'load',
 0x15537cc:'offensive_item',0x1553e70:'offensive_item',0x1554648:'offensive_item',
 0x14cec7c:'completed',0x14a6c5c:'restore_attempts',
 0x14d4f34:'intro',0x14d4f94:'ended',0x1624fd8:'late',0x1626848:'first',0x1624448:'fade',
 0x14d1ca4:'reset',0x15cd528:'attack',0x15cea30:'counted',0x15cd54c:'head',
 0x16129d4:'fire',0x1570370:'blast',0x15707c8:'blast_done',0x14a712c:'quote'}
base=0x155d600
def engine(raw):
    targets=dict(session=0x331a630,play_intro=0x15c4294,intro_page=0x2ef5000,
      fade_next=0x1628bbc,load_next=0x162d6b0,
      attempts_next=0x14a6c60,item_used=0x14e2960,wave_reward=0x14cf998,
      after_intro=0x14d4f98,city_return=0x16250e8,late_init=0x1622360,city_next=0x1624fdc,
      accept=0x16288ac,disable=0x162d0b4,hide=0x163bf54,clear_next=0x14d1ca8,
      kill=0x15ce974,counted_next=0x15cea34,critical=0x15ce520,used=0x14e286c,
      blast_next=0x1570374,profile=0x1543d14,rank=0x1594094,add_gold=0x159612c)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        obj=Path(tmp)/'round.o'
        dest=Path(tmp)/'round.bin'
        subprocess.run([ndk/'clang.exe','--target=aarch64-linux-android29','-c',Path(__file__).with_name('round.S'),'-o',obj],check=True)
        names={s:int(o,16) for o,s in re.findall(r'^([0-9a-f]+) [tT] (\w+)$',subprocess.check_output([ndk/'llvm-nm.exe',obj],text=True),re.M)}
        subprocess.run([ndk/'ld.lld.exe','--oformat=binary',f'-Ttext={base:#x}',obj,
                        *(f'--defsym={k}={v:#x}' for k,v in targets.items()),'-o',dest],check=True)
        code=dest.read_bytes()
    assert base+len(code)<=0x155e54c and raw[0x155d5c8-16384:0x155d5cc-16384]==bytes.fromhex('c0035fd6')
    buf=bytearray(raw)
    buf[base-16384:base-16384+len(code)]=code
    # Add only round counters, after the last segment's existing .bss.
    ph=struct.unpack_from('<Q',raw,32)[0]
    size,n=struct.unpack_from('<HH',raw,54)
    for i in range(n):
        p=ph+i*size
        typ,flags,off,va,pa,filesz,memsz=struct.unpack_from('<IIQQQQQ',raw,p)
        if typ==1 and va+memsz==targets['session'] and flags==6:
            struct.pack_into('<Q',buf,p+40,memsz+64)
            break
    else: raise ValueError('session storage mismatch')
    # Keep the current arena entry count on finish, separate from casino chips.
    assert struct.unpack_from('<I',buf,0x16282e8-16384)[0]==0x51000508
    struct.pack_into('<I',buf,0x16282e8-16384,0xd503201f)
    for pc,name in hooks.items():
        d=base+names[name]-pc
        assert d%4==0 and abs(d)<2**27
        op=0x94000000 if name in ('intro','first','fade','attack','head','offensive_item','completed') else 0x14000000
        struct.pack_into('<I',buf,pc-16384,op|((d//4)&0x3ffffff))
    return buf

def title(raw,mission):
    env=UnityPy.load(raw)
    obj=env.objects[0].read()
    start,end=(49,81) if mission else (19,4096)
    prefix=0x100000 if mission else 0x200000
    label='任务成功' if mission else '等级 %d'
    text=obj.m_Script
    assert not any(prefix+start<=int(k)<=prefix+end for k in re.findall(r'(?m)^(\d+)\s',text))
    obj.m_Script=text.rstrip()+'\n'+''.join(f'{prefix+i:08d}\t{label}  金币 +{i}\n' for i in range(start,end+1))
    obj.save()
    return env.file.save()

if __name__=='__main__':
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='2a9f34afbc21d7fb9ddf79eb1f726b74d18f7a3b99b245466fcab6edd45e0a3e'
    out.mkdir(exist_ok=True)
    import sys
    old=Path(sys.argv[1])
    assert hashlib.sha256(old.read_bytes()).hexdigest()=='1d08627e16a295b55c81999e8f212803daa832df9708a71d094ffdad5b765235'
    with ZipFile(old) as apk:
        icon=apk.read('res/drawable-xhdpi/app_icon.png')
    def manifest(data):
        for rid in (0x7f0f0000,0x7f0f0001):
            pattern=struct.pack('<II',0x01000008,rid)
            assert data.count(pattern)==1
            data=data.replace(pattern,struct.pack('<II',0x01000008,0x7f0801fa))
        return data
    edits={native:engine,strings:lambda v:title(v,True),arena:lambda v:title(v,False)}
    edits.update({'AndroidManifest.xml':manifest,'res/drawable-nodpi-v4/ic_launcher.png':lambda _:icon})
    with ZipFile(src) as a,ZipFile(out/'unsigned.apk','w') as b:
        for info in a.infolist():
            name=info.filename
            if re.fullmatch(r'META-INF/[^/]+\.(SF|MF|RSA|DSA|EC)',name,re.I):continue
            data=a.read(name)
            if name in edits:data=edits.pop(name)(data)
            info.extra=b''
            b.writestr(info,data)
        assert not edits

