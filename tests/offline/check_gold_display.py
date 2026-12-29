"""Exercise both RC4 dialog paths and their credit handlers from the signed APK."""
import sys,struct,re
sys.path.insert(0,'out/dt235/balance-tools')
import unicorn as u
from unicorn.arm64_const import *
from gold_display import src,out,ZipFile,native,strings,arena,spans,UnityPy
rc5='--rc5' in sys.argv
if rc5:
    from round_build import src,out
with ZipFile(src) as a,ZipFile(next(out.glob("Dead-*.apk"))) as b:
    def files(z):return {i.filename:i.CRC for i in z.infolist() if not i.filename.startswith('META-INF/')}
    x,y=files(a),files(b)
    changes={native,strings,arena}
    if rc5:changes.update(['AndroidManifest.xml','res/drawable-nodpi-v4/ic_launcher.png'])
    assert x.keys()==y.keys() and {k for k in x if x[k]!=y[k]}==changes
    old,code=a.read(native),b.read(native)
    cur=0
    for start,end in ([] if rc5 else spans):
        assert old[cur:start-16384]==code[cur:start-16384]
        cur=end-16384
    if not rc5:assert old[cur:]==code[cur:]
    labels={}
    for name in [strings,arena]:
        raw=UnityPy.load(b.read(name)).objects[0].read().m_Script
        labels.update({int(k):v.strip() for k,v in re.findall(r'(?m)^(\d+)\t([^\n]+)',raw)})
m=u.Uc(u.UC_ARCH_ARM64,u.UC_MODE_ARM)
reg,get=m.reg_write,m.reg_read
def put(p,v):m.mem_write(p,struct.pack('<I',v))
for p in [0x14a7000,0x162a000,0x1632000,0x1637000]:
    m.mem_map(p,4096)
    m.mem_write(p,code[p-16384:p-16384+4096])
m.mem_map(0x40000,0x6000)
if rc5:
    m.mem_map(0x331a000,4096)
    for p in [0x155d000,0x155e000,0x14d1000,0x15cd000,0x15ce000,0x1570000,0x1612000,0x14ce000,0x14a6000,0x1628000,0x1553000]:
        m.mem_map(p,4096)
        m.mem_write(p,code[p-16384:p-16384+4096])
    put(0x41028,0x3f800000)
m.mem_map(0x2ef5000,4096)
put(0x2ef5188,0x44000)
put(0x40078,0x40000)
put(0x40030,0x41000)
put(0x40028,0x41000)
reg(UC_ARM64_REG_SP,0x45000)
def mock(m,p,size,unused):
    if p==0x1543d14:reg(UC_ARM64_REG_X0,0x42000)
    if p==0x1594094:reg(UC_ARM64_REG_W0,rank)
    if p==0x159612c:
        assert get(UC_ARM64_REG_X0)==0x42000
        paid.append(get(UC_ARM64_REG_W1))
    if p==0x14f0258:reg(UC_ARM64_REG_X0,0x43000)
    if p in (0x14f0da8,0x149ab78):seen.append(labels[get(UC_ARM64_REG_W1)])
    if p==0x24f81a4:assert get(UC_ARM64_REG_X0)==0x40054
    if p==0x149aa90:assert get(UC_ARM64_REG_X0)==0x43000
    for i in range(1,18):reg(UC_ARM64_REG_X0+i,0xdead)
for p in [0x1543d14,0x1594094,0x159612c,0x14f0258,0x14f0da8,0x149ab78,0x24f81a4,0x239b45c,0x149aa90]:
    if p not in (0x14f0da8,0x149aa90):m.mem_map(p&~4095,4096)
    put(p,0xd65f03c0)
    m.hook_add(u.UC_HOOK_CODE,mock,begin=p,end=p)
def run(a,b):
    m.emu_start(a,b,count=220)
    assert get(UC_ARM64_REG_PC)==b and get(UC_ARM64_REG_SP)==0x45000
cases=0
for rank in range(1,61):
    for t in (0,0x42962b34,0x418ffffff & 0xffffffff,0x42aa1abc):
        put(0x41014,t)
        for head,brutal in [(0,0),(1,0),(0,2),(2,4),(30,50)]:
            put(0x41034,head)
            put(0x4103c,brutal)
            bits=t^(t>>11)
            bonus=sum(max(1,(bits>>(2*i))&3) for i in range(min(6,head+brutal)))
            for survival,fail in [(False,0),(False,1),(True,0)]:
                seen,paid=[],[]
                put(0x41010,fail)
                gold=bonus if survival else (0 if fail else 10+rank//3+bonus)
                title=f'等级 %d  金币 +{gold}' if survival else ('任务失败' if fail else f'任务成功  金币 +{gold}')
                for j in range(2):
                    reg(UC_ARM64_REG_X0,0x43000)
                    reg(UC_ARM64_REG_X19,0x40000)
                    reg(UC_ARM64_REG_W21,fail)
                    reg(UC_ARM64_REG_X20,0x40000)
                    if survival:run(0x1632124,0x1632194)
                    else:run(0x1637280,0x16372a8)
                assert seen==[title,title] and not paid,(seen,title,paid)
                reg(UC_ARM64_REG_X0,456)
                if survival:run(0x162ad5c,0x162ad60)
                else:run(0x162a708,0x162a70c)
                assert get(UC_ARM64_REG_W0 if survival else UC_ARM64_REG_W23)==456
                assert paid==([gold] if gold else []),(paid,gold)
                cases+=1
print("PASS",cases,"preview twice then credit, including failure and survival")
