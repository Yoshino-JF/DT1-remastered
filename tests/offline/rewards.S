// DT1 2.3.5 only. Keep separate blocks inside existing function boundaries.
// Mission breakdown: pay exact head/limb/carnage and collected money, no 67% truncation.
.text
.global _start
_start: // 14a6fa0
    mul w8,w8,w0
    str w8,[x19,#0x3c]
    mov x0,xzr
    b head_next
mission_cash:
    cbz w0,store_cash
    ldr x8,[x19,#0x30]
    ldr w9,[x8,#0x18]
    mov w10,#100
    madd w0,w9,w10,w0
store_cash:
    str w0,[x19,#0x54]
    b cash_next
.org 0x48 // 14a6fe8
    mul w8,w8,w0
    str w8,[x19,#0x40]
    mov x0,xzr
    b limb_next
arena_cash:
    ldp w10,w11,[x8,#0x1c]
    ldr w12,[x8,#0x18]
    mov w13,#100
    madd w10,w12,w13,w10
    stp w10,w11,[x19,#0x40]
    b arena_next
.org 0x90 // 14a7030
    ldp w10,w8,[x8,#0x1c]
    mul w9,w9,w0
    str w8,[x19,#0x4c]
    stp w9,w10,[x19,#0x44]
    mov x0,xzr
    b carnage_next
// MissionResult_Close only, after the original cash and XP calculations.
// Preserve XP across calls. ArenaResult_Close uses a separate path.
grant:
    mov w23,w0
    ldr x0,[x20,#0x30]
    cbz x0,finish
    ldr w8,[x0,#0x10]
    cbnz w8,finish
    mov w1,#10
    bl payout
finish:
    b close_next
xp_round:
    scvtf s8,w0
    fcvtns w8,s8
    b xp_next
.org 0x16c // 14a710c. XP is already an integer. Preserve conversion and ties-to-even.
    b xp_round
arena_grant:
    str x0,[sp,#-16]!
    ldr x0,[x20,#0x28]
    mov w1,wzr
    bl payout
    ldr x0,[sp],#16
    ldr w3,[x20,#0x50]
    b arena_close_next
payout:
    cbz x0,empty
    ldr w8,[x0,#0x34]
    ldr w9,[x0,#0x3c]
    add w8,w8,w9
    mov w9,#6
    cmp w8,w9
    csel w8,w8,w9,lo
    stp x30,x19,[sp,#-48]!
    stp w8,w1,[sp,#16]
    mov x0,xzr
    bl profile
    cbz x0,done
    mov x19,x0
    ldr w1,[sp,#20]
    cbz w1,roll
    mov x1,xzr
    bl rank
    mov w9,#3
    udiv w8,w0,w9
    add w1,w8,#10
    str w1,[sp,#20]
roll:
    str xzr,[sp,#40]
    add x0,sp,#32
    mov x1,xzr
    bl now
    ldr w9,[sp,#40] // low bits of tv_usec, 00/01 pay one, 10 two, 11 three
    ldp w8,w1,[sp,#16]
    cbz w8,credit
loop:
    ands w10,w9,#3
    csinc w10,w10,wzr,ne
    add w1,w1,w10
    lsr w9,w9,#2
    subs w8,w8,#1
    b.ne loop
credit:
    cbz w1,done
    mov x0,x19
    mov x2,xzr
    bl add_gold
done:
    ldp x30,x19,[sp],#48
empty:
    ret
