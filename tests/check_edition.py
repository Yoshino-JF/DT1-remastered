"""Check the final splits against the edited language rows, font tables and timing baseline."""
import sys
import local_scene
from edition import Path, zipfile, UnityPy, re, struct, strings, TABLES, PREFIX, code

def check(root, fps):
    tr = strings()
    got = {}
    with zipfile.ZipFile(root/'UnityDataAssetPack.apk') as a:
        for key in TABLES:
            s = UnityPy.load(a.read('assets/bin/Data/'+key)).objects[0].read().m_Script
            got.update(re.findall(r'^(\d{8})[ \t]+([^\r\n]*)',s,re.M))
    assert all(got.get(i)==t for i,t in tr.items())
    leftover = {i:v for i,v in got.items() if i not in tr and re.search('[A-Za-z]',v.replace(r'\n','')) and v.strip()!='%s'}
    assert not leftover, leftover
    chars = {ord(c) for c in ''.join(tr.values())+''.join(local_scene.LABELS.values()) if ord(c)>127}
    with zipfile.ZipFile(root/'Dead_Trigger-2.3.5.apk') as z:
        print(local_scene.apply(local_scene.scene(z),verify=True),'scene labels verified')
        from audit_offline import CALLBACK_SHA256
        from hashlib import sha256
        assert ('classes12.dex' in z.namelist())==(fps==120)
        assert sha256(z.read('classes12.dex' if fps==120 else 'classes11.dex')).hexdigest()==CALLBACK_SHA256
        n = sum(name.startswith(PREFIX) for name in z.namelist())
        objs = UnityPy.load(b''.join(z.read(PREFIX+str(i)) for i in range(n))).file.objects
        for i,tex in enumerate([60,74,68]):
            data = objs[151+i].get_raw_data()
            width,height,count = struct.unpack_from('<3i',data,48)
            img = objs[tex].read()
            assert (width,height)==(img.m_Width,img.m_Height)
            glyphs = set()
            p = 60
            for _ in range(count):
                ch,x,y,w,h,_,_,_,pairs = struct.unpack_from('<9i',data,p)
                glyphs.add(ch)
                assert 0<=x<=width-w and 0<=y<=height-h
                p += 36+8*pairs
            assert p==len(data)-28 and chars<=glyphs
            assert f'chars count={count}' in objs[113+i].read().m_Script
    def native(d):
        with zipfile.ZipFile(d/'config.arm64_v8a.apk') as z:
            return z.read('lib/arm64-v8a/libil2cpp.so')
    assert native(root)==code(native(root.parent/'signed35'),fps)
    print('PASS',len(tr),'rows',len(chars),'non-ASCII glyphs per atlas, target',fps)

if __name__=='__main__':
    check(Path(sys.argv[1]), int(sys.argv[2]))
