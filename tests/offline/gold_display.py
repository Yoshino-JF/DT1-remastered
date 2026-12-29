"""RC4 settlement titles, built only from the signed RC3."""
from rewards import root,native,ndk,ZipFile,hashlib,tempfile,subprocess,Path,UnityPy,re,strings
src=root/'rc3/Dead-Trigger-2.3.5-Janfors-RC3-arm64.apk'
out=root/'rc4'
arena='assets/bin/Data/5fd3979c24c27cd4fae626319ef1d06e'
spans=[(0x14a7068,0x14a707c),(0x14a712c,0x14a71cc),(0x1632128,0x1632194),(0x1637280,0x16372a8)]

def engine(raw):
    base=spans[0][0]
    targets=dict(xp_next=0x14a71cc,profile=0x1543d14,add_gold=0x159612c,rank=0x1594094,
                 database=0x14f0258,lookup=0x14f0da8,arena_error=0x16324b0,
                 int_string=0x24f81a4,placeholder=0x2ef5000,replace=0x239b45c,
                 label_string=0x149aa90,label_id=0x149ab78)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        obj=Path(tmp)/'display.o'
        dest=Path(tmp)/'display.bin'
        subprocess.run([ndk/'clang.exe','--target=aarch64-linux-android29','-c',Path(__file__).with_suffix('.S'),'-o',obj],check=True)
        subprocess.run([ndk/'ld.lld.exe','--oformat=binary',f'-Ttext={base:#x}',obj,
                        *(f'--defsym={k}={v:#x}' for k,v in targets.items()),'-o',dest],check=True)
        code=dest.read_bytes()
    assert len(code)==spans[-1][1]-base
    buf=bytearray(raw)
    last=base
    for start,end in spans:
        assert not any(code[last-base:start-base])
        buf[start-16384:end-16384]=code[start-base:end-base]
        last=end
    return bytes(buf)

def title(raw,mission):
    env=UnityPy.load(raw)
    obj=env.objects[0].read()
    text=obj.m_Script
    if mission:
        lines={0x100000:'任务失败'}
        lines.update({0x100000+i:f'任务成功  金币 +{i}' for i in range(10,49)})
    else:
        lines={0x200000+i:f'等级 %d  金币 +{i}' for i in range(19)}
    assert not set(lines).intersection(map(int,re.findall(r'(?m)^(\d+)\s',text)))
    obj.m_Script=text.rstrip('\r\n')+'\n'+''.join(f'{k:08d}\t{v}\n' for k,v in lines.items())
    obj.save()
    return env.file.save()

if __name__=='__main__':
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='8b49d7208d65caf1d6249c9bf9b3dcf7509a3a81ea60302e06215a6c92643af5'
    out.mkdir(exist_ok=True)
    edits={native:engine,strings:lambda v:title(v,True),arena:lambda v:title(v,False)}
    with ZipFile(src) as a,ZipFile(out/'unsigned.apk','w') as b:
        for info in a.infolist():
            name=info.filename
            if re.fullmatch(r'META-INF/[^/]+\.(SF|MF|RSA|DSA|EC)',name,re.I):continue
            data=a.read(name)
            if name in edits:data=edits.pop(name)(data)
            info.extra=b''
            b.writestr(info,data)
        assert not edits
