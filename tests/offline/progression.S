// RC2 2.3.5 ARM64. XpPerZombie has already initialized the math class
// and metadata flag 0x30f6386 on every normal return. Reuse its duplicate
// initialization block. Both callers have saved LR and validated x8.
.text
.global _start
_start: // 14a5dec
    bl weighted
    mul w8,w9,w0
    adrp x9,constants
    ldr s9,[x9,#0x78c]
    scvtf s8,w8
    str w8,[x19,#0x4c]
    b resume
weighted:
    ldr w9,[x8,#0x18]
    ldr w10,[x8,#0x34]
    ldr w11,[x8,#0x3c]
    add w9,w9,w10
    add w9,w9,w11
    ret
.org 0x12dc // 14a70c8
    bl weighted
