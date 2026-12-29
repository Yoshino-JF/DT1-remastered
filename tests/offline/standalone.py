"""Build the RC launcher around the merged 2.3.5 binary XML."""
from pathlib import Path
from struct import pack, pack_into, unpack_from
from zipfile import ZipFile, ZIP_STORED
import re, sys

def launcher(raw):
    u=lambda i:unpack_from('<I',raw,i)[0]
    assert (u(0),u(8),u(20),u(24))==(0x80003,0x1c0001,0,0)
    start=8+u(28)
    pos=8+u(12)
    count=u(16)
    assert start==36+4*count
    pool=[]
    for i in range(count):
        j=start+u(36+4*i)
        length=unpack_from('<H',raw,j)[0]
        pool.append(raw[j+2:j+2+2*length].decode('utf-16le'))
    name='org.retrodroid.dt1.IntroActivity'
    result=bytearray(raw[:start]+pack('<I',pos-start)+raw[start:pos])
    result+=pack('<H',len(name))+name.encode('utf-16le')+bytes(2)
    result+=bytes(-len(result)%4)
    pack_into('<II',result,12,len(result)-8,count+1)
    pack_into('<I',result,28,u(28)+4)
    inside=False
    added=0
    while pos<len(raw):
        size=u(pos+4)
        assert size>=8
        chunk=bytearray(raw[pos:pos+size])
        typ=u(pos)&65535
        tag=pool[u(pos+20)] if typ in (258,259) else ''
        if typ==258 and tag=='activity':
            attrs={pool[u(p+4)]:p for p in range(pos+36,pos+size,20)}
            if pool[u(attrs['name']+16)]=='com.madfingergames.unityplayer.MFUnityPlayerActivity':
                inside=True
                original=chunk[:]
                p=attrs['name']-pos
                pack_into('<I',chunk,p+8,count)
                pack_into('<I',chunk,p+16,count)
                pack_into('<I',chunk,attrs['launchMode']-pos+16,0)
                pack_into('<I',chunk,attrs['hardwareAccelerated']-pos+16,0xffffffff)
        if inside and typ==258 and tag=='meta-data':
            result+=pack('<HHIIIII',259,16,24,1,0xffffffff,0xffffffff,pool.index('activity'))
            result+=original
            inside=False
            added+=1
        result+=chunk
        pos+=size
    assert added==1 and not inside
    pack_into('<I',result,4,len(result))
    return result

if __name__=='__main__':
    folder,clip=map(Path,sys.argv[1:])
    with ZipFile(folder/'merged.apk') as z,ZipFile(folder/'unsigned.apk','w') as w:
        assert 'classes13.dex' not in z.namelist()
        for f in z.infolist():
            n=f.filename
            if re.fullmatch(r'META-INF/[^/]+\.(SF|MF|RSA|DSA|EC)',n,re.I):continue
            data=z.read(f)
            if n=='AndroidManifest.xml':data=launcher(data)
            if n=='resources.arsc': f.compress_type=ZIP_STORED
            w.writestr(f,data)
        w.write(clip,'assets/janfors.mp4',ZIP_STORED)
        w.write(folder/'dex/classes.dex','classes13.dex',ZIP_STORED)
