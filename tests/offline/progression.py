"""RC3. Balance payouts, not existing experience or enemy stats."""
from rewards import root,level,native,ndk,ZipFile,hashlib,tempfile,struct,subprocess,Path,UnityPy,re
src=root/'rc2/Dead-Trigger-2.3.5-Janfors-RC2-arm64.apk'
out=root/'rc3'
targets=[(1,1.2),(2,1.5),(5,2),(10,2.5),(20,3.5),(30,4.5),(40,5.5),(50,6.5),(58,7),(59,9)]

def pace(rank):
    for (a,x),(b,y) in zip(targets,targets[1:]):
        if a<=rank<=b:
            return x+(rank-a)*(y-x)/(b-a)
    raise ValueError(rank)

def offset(raw):
    data,=[o.get_raw_data() for o in UnityPy.load(raw).objects
           if o.type.name=='MonoBehaviour' and len(o.get_raw_data())==2196]
    assert raw.count(data)==1 and struct.unpack_from('<I',data,32)==(60,)
    return raw.index(data)+36

def rows(raw):
    start=offset(raw)
    return [struct.unpack_from('<9i',raw,start+36*i) for i in range(60)]

def balance(raw):
    buf=bytearray(raw)
    start=offset(raw)
    levels=rows(raw)
    for i,(rank,xp,_,kill,mission,*_) in enumerate(levels[:-1]):
        assert i+1==rank
        if rank<=2: continue
        # Keep the original split. Calibrate for 18 kills without special hits.
        budget=(levels[i+1][1]-xp)/pace(rank)
        unit=max(kill,round(kill*budget/(mission+18*kill)))
        clear=max(mission,round(budget)-18*unit)
        struct.pack_into('<ii',buf,start+36*i+12,unit,clear)
    return bytes(buf)

def skill(raw):
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        obj=Path(tmp)/'xp.o'
        dest=Path(tmp)/'xp.bin'
        subprocess.run([ndk/'clang.exe','--target=aarch64-linux-android29','-c',Path(__file__).with_suffix('.S'),'-o',obj],check=True)
        subprocess.run([ndk/'ld.lld.exe','--oformat=binary','-Ttext=0x14a5dec',obj,
                        '--defsym=constants=0x762000','--defsym=resume=0x14a5e24','-o',dest],check=True)
        code=dest.read_bytes()
    assert len(code)==0x12e0
    buf=bytearray(raw)
    base=0x14a5dec-0x4000
    for start,end in [(0,0x38),(0x12dc,0x12e0)]:
        buf[base+start:base+end]=code[start:end]
    return bytes(buf)

if __name__=='__main__':
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='7a59a18abc084888d799b3733c1f7b25b2794f75c2bea1e2488bc20908e853c4'
    out.mkdir(exist_ok=True)
    edits={native:skill,level:balance}
    with ZipFile(src) as a,ZipFile(out/'unsigned.apk','w') as b:
        for info in a.infolist():
            name=info.filename
            if re.fullmatch(r'META-INF/[^/]+\.(SF|MF|RSA|DSA|EC)',name,re.I):continue
            data=a.read(name)
            if name in edits:data=edits.pop(name)(data)
            info.extra=b''
            b.writestr(info,data)
        assert not edits
