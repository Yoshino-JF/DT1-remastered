"""Build DT1 RC2 from verified RC1 with local rewards and classic shop prices."""
from pathlib import Path
from zipfile import ZipFile
import hashlib, csv, struct, subprocess, re, tempfile
import UnityPy

root = Path("out/dt235")
src = next((root/"rc1").glob("*.apk"))
out = root/"rc2"
ndk = Path("../mc2-android/.tools/sdk/ndk/29.0.14206865/toolchains/llvm/prebuilt/windows-x86_64/bin")
level = 'assets/bin/Data/c39e3e49c444838429d6444fad94b392'
weapon = 'assets/bin/Data/8c16a813954e2dc45aa680097e4a33cc'
native = 'lib/arm64-v8a/libil2cpp.so'
strings = 'assets/bin/Data/b0fde0ea4fa000f4b8412b84156cbd3a'

def engine(raw):
    assert hashlib.sha256(raw).hexdigest()=='b38def6446907416cead326a0993bb4b90bde6768a52b002ecc2b8a54d4150a6'
    base=0x14a6fa0
    targets=dict(head_next=0x14a6fcc,limb_next=0x14a7014,carnage_next=0x14a707c,
                 cash_next=0x14a70ac,arena_next=0x14a5dac,close_next=0x162a70c,
                 profile=0x1543d14,add_gold=0x159612c,rank=0x1594094,
                 now=0x2d74430,xp_next=0x14a71cc,arena_close_next=0x162ad60)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        obj=Path(temp)/'rewards.o'
        binary=Path(temp)/'rewards.bin'
        subprocess.run([ndk/'clang.exe','--target=aarch64-linux-android29','-c',Path(__file__).with_suffix('.S'),'-o',obj],check=True)
        subprocess.run([ndk/'ld.lld.exe','--oformat=binary',f'-Ttext={base:#x}',obj,
                        *(f'--defsym={k}={v:#x}' for k,v in targets.items()),'-o',binary],check=True)
        code=binary.read_bytes()
    assert len(code)==0x22c,len(code)
    result=bytearray(raw)
    for start,end in [(0,0x2c),(0x48,0x70),(0x90,0xd8),(0x16c,0x22c)]:
        result[base-16384+start:base-16384+end]=code[start:end]
    for pc,offset in [(0x14a70a8,0x10),(0x14a5da4,0x58),(0x162a708,0xa8),(0x162ad5c,0x170)]:
        diff=base+offset-pc
        assert diff%4==0 and abs(diff)<2**27
        struct.pack_into('<I',result,pc-16384,0x14000000|((diff//4)&0x3ffffff))
    return bytes(result)

def rows(name):
    with (root/'balance'/name).open(encoding='utf-8-sig') as f:
        return list(csv.reader(f))[1:]

def tune(raw,is_level):
    result=bytearray(raw)
    old={(int(r[1]),int(r[3])):tuple(map(int,r[4:6])) for r in rows('weapons.csv') if r[0]=='1.8.2'}
    updated=set()
    for o in UnityPy.load(raw).objects:
        if o.type.name!='MonoBehaviour':continue
        data=o.get_raw_data()
        if len(data)!=(2196 if is_level else 444):continue
        assert raw.count(data)==1
        pos=raw.index(data)+32
        if is_level:
            assert struct.unpack_from('<I',raw,pos)[0]==60
            for i in range(60):
                off=pos+4+i*36
                rank,xp,rec,k,b,unit,mission,hp,atk=struct.unpack_from('<9i',raw,off)
                assert rank==i+1
                struct.pack_into('<ii',result,off+20,unit*6,mission*12)
                updated.add(rank)
        else:
            wid=struct.unpack_from('<I',raw,pos+8)[0]
            assert struct.unpack_from('<I',raw,pos+88)[0]==5
            for tier in range(5):
                off=pos+92+tier*64
                cash,gold=struct.unpack_from('<ii',raw,off)
                if tier==0:cash,gold=old[wid,tier]
                elif tier<4 and old[wid,tier][0]>0:
                    cash=min(cash,old[wid,tier][0])
                elif tier==4:
                    prior=struct.unpack_from('<i',result,off-64)[0]
                    cash=min(cash,max(prior,((prior*5+3999)//4000)*1000))
                struct.pack_into('<ii',result,off,cash,gold)
            updated.add(wid)
    assert len(updated)==(60 if is_level else 22),len(updated)
    return bytes(result)

def labels(raw):
    env=UnityPy.load(raw)
    obj=env.objects[0].read()
    text=obj.m_Script
    for key,value in [('01010110','任务成功  等级与击杀奖励金币'),('01010130','通关与击杀'),('01010150','拾取与奖励')]:
        text,count=re.subn(r'^'+key+r'[ \t]+[^\r\n]*',key+'\t'+value,text,flags=re.M)
        assert count==1
    obj.m_Script=text
    obj.save()
    return env.file.save()

if __name__=='__main__':
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='751d5d563071823fd65692093ced159d9df6f7f54872bcce17be38e0045a7daa'
    out.mkdir(exist_ok=True)
    edits={native:engine,level:lambda v:tune(v,True),weapon:lambda v:tune(v,False),strings:labels}
    with ZipFile(src) as a,ZipFile(out/'unsigned.apk','w') as b:
        for info in a.infolist():
            name=info.filename
            if re.fullmatch(r'META-INF/[^/]+\.(SF|MF|RSA|DSA|EC)',name,re.I):continue
            data=a.read(name)
            if name in edits:data=edits.pop(name)(data)
            info.extra=b''
            b.writestr(info,data)
        assert not edits
