"""Drive real RC5 ARM64 event sites in isolation with synthetic round data."""
import sys
sys.argv.append('--rc5')
import check_gold_display as d
from check_gold_display import *
session=0x331a630
def counter(n):return int.from_bytes(m.mem_read(session+n,4),'little')
def execute(a,b):
    m.emu_start(a,b,count=160)
    assert get(UC_ARM64_REG_PC)==b
def reset():
    execute(0x14d1ca4,0x14d1ca8)
    reg(UC_ARM64_REG_SP,0x45000)
    assert not any(m.mem_read(session+16,40))
    for i in (0x10,0x14,0x18,0x34,0x3c):put(0x41000+i,0)
    put(0x41028,0x3f800000)
def kill(head=False,melee=False):
    reg(UC_ARM64_REG_W20,18 if melee else 10)
    reg(UC_ARM64_REG_W24,6 if melee else 2)
    execute(0x15cd528,0x15ce974)
    reg(UC_ARM64_REG_X8,0x41000)
    reg(UC_ARM64_REG_W9,counter(16)+1)
    execute(0x15cea30,0x15cea34)
    if head:
        reg(UC_ARM64_REG_W1,1)
        execute(0x15cd54c,0x15ce520)
def blast(n):
    execute(0x1570370,0x1570374)
    for _ in range(n):kill()
    execute(0x15707c8,get(UC_ARM64_REG_X30))
    assert get(UC_ARM64_REG_SP)==0x45000

def check(extra,survival=False):
    d.seen=[];d.paid=[];d.rank=1
    reg(UC_ARM64_REG_X20,0x40000)
    reg(UC_ARM64_REG_X19,0x40000)
    reg(UC_ARM64_REG_X0,0x43000)
    reg(UC_ARM64_REG_W21,0)
    if survival:run(0x1632124,0x1632194)
    else:run(0x1637280,0x16372a8)
    assert not d.paid
    reg(UC_ARM64_REG_W0,456)
    if survival:run(0x162ad5c,0x162ad60)
    else:run(0x162a708,0x162a70c)
    total=extra+(0 if survival else 10)
    assert d.paid==([total] if total else []) and d.seen[0].endswith('+'+str(total)),(d.paid,total,d.seen)
reset()
kill(True);kill(True);kill();kill(True);check(0)
kill(True);kill(True);check(3)
kill(True);check(3)
reset()
blast(4);blast(1);check(0)
blast(5);check(5)
blast(7);check(5)
reset()
kill(melee=True);check(15)
put(0x41028,0);check(25)
reg(UC_ARM64_REG_W1,10)
execute(0x16129d4,0x14e286c)
check(10)
reset()
kill(melee=True)
execute(0x15537cc,0x14e2960)
check(0)

reset()
for wave in (1,4,5,6,10,19,20):
    put(0x42038,wave)
    reg(UC_ARM64_REG_X0,0x42000)
    execute(0x14cec7c,0x14cf998)
    check(10*(wave//5),True)
for remaining in (0,1,5,100000):
    reg(UC_ARM64_REG_X24,0x42000)
    reg(UC_ARM64_REG_W0,remaining)
    execute(0x14a6c5c,0x14a6c60)
    reg(UC_ARM64_REG_X0,0x42000)
    execute(0x16282e4,0x16282f0)
    assert int.from_bytes(m.mem_read(0x42030,4),'little')==(remaining or 5)
print('PASS consecutive kills, single blast threshold, no damage, melee, invalidation, waves, arena attempts')
