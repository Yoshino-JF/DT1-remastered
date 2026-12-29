// Compute the random part from immutable per-run data before any calls.
.text
.global _start
_start: // 14a7068, completion XP is already an integer
    mov w8,w0
    b xp_next
pay:
    bl add_gold
done:
    ldp x30,x19,[sp],#32
empty:
    ret
.org 0xc4 // 14a712c, same entry point as RC3
quote:
    cbz x0,empty
    ldr w8,[x0,#0x34]
    ldr w9,[x0,#0x3c]
    add w8,w8,w9
    mov w9,#6
    cmp w8,w9
    csel w8,w8,w9,lo
    ldr w9,[x0,#0x14]
    eor w9,w9,w9,lsr #11

    mov w11,wzr
    cbz w8,base
loop:
    ands w10,w9,#3
    csinc w10,w10,wzr,ne
    add w11,w11,w10
    lsr w9,w9,#2
    subs w8,w8,#1
    b.ne loop
base:
    stp x30,x19,[sp,#-32]!
    stp w1,w11,[sp,#16]
    mov x0,xzr
    bl profile
    cbz x0,done
    mov x19,x0
    mov x1,xzr
    bl rank
    mov w9,#3
    udiv w8,w0,w9
    ldp w1,w11,[sp,#16]
    add w8,w8,#10
    tst w1,#0x1fffff
    csel w8,w8,wzr,ne
    add w11,w11,w8
    cmp w1,#10
    add w1,w1,w11
    b.hi done
    mov w1,w11
    cbz w1,done
    mov x0,x19
    mov x2,xzr
    b pay

// Keep arena's original %d rank field alongside the gold amount.
.org 0x1632128-0x14a7068
    bl database // no arguments consumed by get_instance
    cbz x0,arena_error
    mov x22,x0
    cbz x19,arena_error
    ldr x0,[x19,#0x28]
    mov w1,#0x200000
    bl quote
    mov x0,x22
    mov x2,xzr
    bl lookup
    cbz x0,arena_error
    mov x22,x0
    add x0,x19,#0x54
    mov x1,xzr
    bl int_string
    adrp x8,placeholder
    mov x2,x0
    mov x0,x22
    ldr x8,[x8,#0x188]
    mov x3,xzr
    ldr x1,[x8]
    bl replace
    cbz x21,arena_error
    mov x1,x0
    mov x0,x21
    mov x2,xzr
    bl label_string
// State != 0 uses the failure title at key 0x100000.
.org 0x1637280-0x14a7068
    ldr q0,[sp]
    stur q0,[x0,#0x48]
    mov w1,#0x100000
    cbnz w21,title
    ldr x0,[x19,#0x78]
    ldr x0,[x0,#0x30]
    bl quote
title:
    mov x0,x20
    mov x2,xzr
    bl label_id
