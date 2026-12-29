import sys
sys.argv.append('--rc3')
from check_rewards import *
from progression import rows,src as previous,pace

with ZipFile(previous) as a, ZipFile(out.parent/'rc3/Dead-Trigger-2.3.5-Janfors-RC3-arm64.apk') as b:
    before,after=files(a),files(b)
    assert before.keys()==after.keys()
    assert {k for k in before if before[k]!=after[k]}=={level,native}
    old=rows(a.read(level))
    new=rows(b.read(level))
    prev=a.read(native)
    cursor=0
    for start,end in [(0x14a5dec,0x14a5e24),(0x14a70c8,0x14a70cc)]:
        assert prev[cursor:start-16384]==code[cursor:start-16384]
        cursor=end-16384
    assert prev[cursor:]==code[cursor:]
assert old[:2]==new[:2] and old[-1]==new[-1]
m.mem_map(0x762000,4096)
m.mem_write(0x762000,code[0x762000:0x763000])
m.mem_map(0x2ef2000,8192)
m.mem_map(0x30f6000,4096)
put(0x2ef2d08,0x42000)
put(0x42000,0x43000)
put(0x430e4,1)
put(0x2ef3340,0x42000)
for i,row in enumerate(new[:-1]):
    rank,xp,_,unit,clear,*_=row
    assert row[:3]+row[5:]==old[i][:3]+old[i][5:]
    assert unit>=old[i][3] and clear>=old[i][4]
    games=(new[i+1][1]-xp)/(18*unit+clear)
    assert abs(games-pace(rank))<0.04
    if rank in [1,5,10,20,30,40,50,59]:print(rank,unit,clear,round(games,2))
    for kills,head,brutal in [(0,0,0),(18,0,0),(18,9,0),(20,0,8),(1000,500,300)]:
        put(0x41018,kills)
        put(0x41034,head)
        put(0x4103c,brutal)
        total=(kills+head+brutal)*unit
        for state in [0,1]:
            put(0x41010,state)
            reg(UC_ARM64_REG_W0,unit)
            run(0x14a70c0,0x14a70f8 if not state else 0x14a71cc)
            assert read(0x40058)==total
            if state:assert get(UC_ARM64_REG_W8)==0
        reg(UC_ARM64_REG_W0,unit)
        run(0x14a5de4,0x14a5e70)
        assert read(0x4004c)==total
        assert abs(read(0x40050)-total*1.2)<1.01
def campaign(table,k):
    xp=i=n=0
    while i<59:
        xp+=table[i][3]*k+table[i][4]
        n+=1
        while i<59 and xp>=table[i+1][1]:i+=1
    return n
print('18 kills, 0/6/12 specials', [campaign(new,k) for k in (18,24,30)],'old',campaign(old,18))
assert 200<=campaign(new,18)<=300
print('PASS 59 rank transitions, 885 ARM64 XP cases')
