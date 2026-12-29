// DT1 2.3.5. Own code lives behind the offline Init return. No managed
// pointers saved. A fresh 64-byte zero-filled extension holds round counters.
// #0 intro pending 1=movie/2=ended/3=first dialog; #4 entry active
// #16 counted kills, #20 current run, #24 best, #28 last headshot kill
// #32 explosion depth, #36 kills, #40 best, #44 non-melee, #48 melee,
// #52 last completed arena wave (the results field counts waves entered).
.text
.global _start
_start:
.macro state reg
    adrp \reg,session
    add \reg,\reg,:lo12:session
.endm
intro:
    state x9
    mov w10,#1
    str w10,[x9]
    b play_intro
ended:
    state x9
    mov w10,#2
    str w10,[x9]
    adrp x8,intro_page
    b after_intro
late:
    state x9
    ldr w10,[x9]
    cmp w10,#1
    b.eq city_return
    bl late_init
    state x9
    ldr w10,[x9]
    str wzr,[x9]
    cmp w10,#3
    b.ne city_next
    str w10,[x9]
    mov x0,x19
    mov x1,xzr
    bl accept
    state x9
    str wzr,[x9]
    b city_next
// Only during the synchronous automatic accept, keep the fade opaque
// and start the same load coroutine at its post-fade state.
instant:
    state x9
    ldr w10,[x9]
    cmp w10,#3
    cset w1,eq
    b fade_next
load:
    ldr w21,[x19,#0x10]
    cbnz w21,load_next
    state x9
    ldr w10,[x9]
    cmp w10,#3
    cset w21,eq
    b load_next
first:
    state x9
    ldr w10,[x9]
    cmp w10,#2
    b.ne normal
    mov w10,#3
    str w10,[x9]
normal:
    b disable
fade:
    state x9
    ldr w10,[x9]
    cmp w10,#3
    b.ne hide
    ret
reset:
    state x9
    stp xzr,xzr,[x9,#16]
    stp xzr,xzr,[x9,#32]
    str xzr,[x9,#48]
    str x30,[sp,#-32]!
    b clear_next
attack:
    state x9
    str w20,[x9,#4]
    str w24,[x9,#8]
    b kill
counted:
    str w9,[x8,#0x18]
    state x11
    str w9,[x11,#16]
    ldr w12,[x11,#32]
    cbz w12,weapon
    ldr w13,[x11,#36]
    add w13,w13,#1
    str w13,[x11,#36]
    ldr w12,[x11,#40]
    cmp w13,w12
    csel w13,w13,w12,hi
    str w13,[x11,#40]
    b ranged
weapon:
    ldp w12,w13,[x11,#4]
    cmp w13,#6
    b.eq melee
    sub w12,w12,#18
    cmp w12,#1
    b.ls melee
ranged:
    mov w13,#1
    str w13,[x11,#44]
    b counted_next
melee:
    mov w13,#1
    str w13,[x11,#48]
    b counted_next
head:
    cmp w1,#1
    b.ne pass
    state x9
    ldr w10,[x9,#16]
    cbz w10,pass
    ldr w11,[x9,#28]
    cmp w11,w10
    b.eq pass
    str w10,[x9,#28]
    add w11,w11,#1
    ldp w12,w13,[x9,#20]
    cmp w11,w10
    csel w12,w12,wzr,eq
    add w12,w12,#1
    cmp w12,w13
    csel w13,w12,w13,hi
    stp w12,w13,[x9,#20]
pass:
    b critical
fire:
    sub w9,w1,#18
    cmp w9,#1
    b.ls used
    state x9
    mov w10,#1
    str w10,[x9,#44]
    b used
offensive_item:
    state x9
    mov w10,#1
    str w10,[x9,#44]
    b item_used
completed:
    state x9
    ldr w10,[x0,#0x38]
    str w10,[x9,#52]
    b wave_reward
restore_attempts:
    // Preserve the caller's version comparison flags and all positive counts.
    cbnz w0,store_attempts
    mov w0,#5
store_attempts:
    str w0,[x24,#0x30]
    b attempts_next
blast:
    sub sp,sp,#0xb0
    state x9
    ldp w10,w11,[x9,#32]
    str w11,[sp,#0xa0]
    add w10,w10,#1
    stp w10,wzr,[x9,#32]
    b blast_next
blast_done:
    state x9
    ldr w10,[x9,#32]
    ldr w11,[sp,#0xa0]
    sub w10,w10,#1
    stp w10,w11,[x9,#32]
    add sp,sp,#0xb0
    ret

quote:
    cbz x0,empty
    mov w11,wzr
    state x12
    ldr w8,[x12,#24]
    cmp w8,#3
    b.lo check_blast
    mov w11,#3
check_blast:
    ldr w8,[x12,#40]
    cmp w8,#5
    b.lo mode
    add w11,w11,#5
mode:
    cbz w1,waves
    tbnz w1,#21,waves
    ldr w8,[x0,#0x28]
    tst w8,#0x7fffffff
    b.ne blades
    add w11,w11,#10
blades:
    ldp w8,w9,[x12,#44]
    cbnz w8,skills
    cbz w9,skills
    add w11,w11,#15
    b skills
waves:
    ldr w8,[x12,#52]
    mov w9,#5
    cmp w8,#0
    csel w8,w8,wzr,gt
    udiv w8,w8,w9
    mov w9,#10
    madd w11,w8,w9,w11
skills:
    ldr w8,[x0,#0x34]
    ldr w9,[x0,#0x3c]
    add w8,w8,w9
    mov w9,#6
    cmp w8,w9
    csel w8,w8,w9,lo
    ldr w9,[x0,#0x14]
    eor w9,w9,w9,lsr #11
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
    ldp w1,w11,[sp,#16]
    cbz x0,done
    mov x19,x0
    tst w1,#0x1fffff
    b.eq award
    mov x1,xzr
    bl rank
    mov w9,#3
    udiv w8,w0,w9
    ldp w1,w11,[sp,#16]
    add w11,w11,w8
    add w11,w11,#10
award:
    cmp w1,#10
    add w1,w1,w11
    b.hi done
    mov w1,w11
    cbz w1,done
    mov x0,x19
    mov x2,xzr
    bl add_gold
done:
    ldp x30,x19,[sp],#32
empty:
    ret
