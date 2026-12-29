"""Run from project root with balance-tools (Unicorn) and py36 (UnityPy)."""
import sys,struct
sys.path.insert(0,'out/dt235/balance-tools')
import unicorn as u
from unicorn.arm64_const import *
from rewards import src,out,native,strings,level,weapon,ZipFile,tune,labels

release='rc3' if '--rc3' in sys.argv else 'rc2'
with ZipFile(src) as a,ZipFile(out.parent/release/f'Dead-Trigger-2.3.5-Janfors-{release.upper()}-arm64.apk') as b:
    files=lambda z:{i.filename:i.CRC for i in z.infolist() if not i.filename.startswith('META-INF/')}
    before,after=files(a),files(b)
    assert before.keys()==after.keys()
    assert {k for k in before if before[k]!=after[k]}=={native,strings,level,weapon}
    for name in [level,weapon]:
        expected=tune(a.read(name),name==level)
        if release=='rc3' and name==level:
            from progression import balance
            expected=balance(expected)
        assert b.read(name)==expected
    assert b.read(strings)==labels(a.read(strings))
    code=b.read(native)

m=u.Uc(u.UC_ARCH_ARM64,u.UC_MODE_ARM)
for p,n in [(0x14a5000,0x3000),(0x162a000,4096)]:
    m.mem_map(p,n)
    m.mem_write(p,code[p-16384:p-16384+n])
m.mem_map(0x40000,0x5000)
reg=m.reg_write
get=m.reg_read
def put(p,v):m.mem_write(p,struct.pack('<I',v))
def read(p):return int.from_bytes(m.mem_read(p,4),'little')
def run(a,b):
    m.emu_start(a,b,count=200)
    assert get(UC_ARM64_REG_PC)==b
reg(UC_ARM64_REG_SP,0x45000)
reg(UC_ARM64_REG_X19,0x40000)
reg(UC_ARM64_REG_X20,0x40000)
put(0x40030,0x41000)
put(0x40028,0x41000)
put(0x40050,55)
put(0x4101c,175)
put(0x41020,42)
for kills in [0,1,7,150]:
    put(0x41018,kills)
    reg(UC_ARM64_REG_X8,0x41000)
    run(0x14a5da4,0x14a5dac)
    assert read(0x40040)==175+100*kills and read(0x40044)==42
    for cash in [0,2400,3360]:
        reg(UC_ARM64_REG_W0,cash)
        run(0x14a70a8,0x14a70ac)
        assert read(0x40054)==(cash+100*kills if cash else 0)
    reg(UC_ARM64_REG_X8,0x41000)
    reg(UC_ARM64_REG_W0,15)
    reg(UC_ARM64_REG_W9,kills)
    run(0x14a7030,0x14a707c)
    assert [read(0x40044+i*4) for i in range(3)]==[15*kills,175,42]

def mock(m,p,size,user):
    if p==0x1543d14:reg(UC_ARM64_REG_X0,0x42000)
    if p==0x1594094:reg(UC_ARM64_REG_W0,rank)
    if p==0x2d74430:put(get(UC_ARM64_REG_X0)+8,seed)
    if p==0x159612c:
        assert get(UC_ARM64_REG_X0)==0x42000
        paid.append(get(UC_ARM64_REG_W1))
for p in [0x1543d14,0x1594094,0x2d74430,0x159612c]:
    m.mem_map(p&~4095,4096)
    put(p,0xd65f03c0)
    m.hook_add(u.UC_HOOK_CODE,mock,begin=p,end=p)
cases=0
for rank in range(1,61):
    reg(UC_ARM64_REG_W0,100*rank)
    run(0x14a710c,0x14a71cc)
    assert get(UC_ARM64_REG_W8)==100*rank
    for seed in (0,0xaaa,0xfff,0xabc):
        for head,brutal in [(0,0),(1,0),(0,2),(2,4),(42,57)]:
            put(0x41034,head)
            put(0x4103c,brutal)
            roll=sum(max(1,(seed>>(2*i))&3) for i in range(min(6,head+brutal)))
            for arena,fail in [(False,False),(False,True),(True,False)]:
                paid=[]
                put(0x41010,int(fail))
                reg(UC_ARM64_REG_W0,987)
                if arena:
                    run(0x162ad5c,0x162ad60)
                    assert get(UC_ARM64_REG_W0)==987 and get(UC_ARM64_REG_W3)==55
                else:
                    run(0x162a708,0x162a70c)
                    assert get(UC_ARM64_REG_W23)==987
                expected=roll if arena else (0 if fail else 10+rank//3+roll)
                assert paid==([expected] if expected else []),(rank,paid,expected)
                assert get(UC_ARM64_REG_SP)==0x45000 and get(UC_ARM64_REG_X19)==0x40000
                cases+=1
print("PASS:",release,"assets, mission/arena cash, XP,",cases,"gold cases")
