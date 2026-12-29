// Offline packs use the existing UI's selected fund, never a billing result.
.text
.global _start
_start:
#ifdef RANDOM_GIFT
    tbz w1, #0, done
    stp x19, x30, [sp, #-32]!
    str x20, [sp, #16]
    mov x0, xzr
    bl profile
    cbz x0, finish
    mov x19, x0
    mov w0, #10
    mov w1, #101
    mov x2, xzr
    bl random_range
    mov w20, w0
    mov x0, x19
    mov x1, xzr
    bl gold
    adds w8, w0, w20
    b.vs finish
    mov x0, x19
    mov w1, w20
    mov x2, xzr
    bl add_gold
    mov x0, x19
    mov x1, xzr
    bl save
finish:
    ldr x20, [sp, #16]
    ldp x19, x30, [sp], #32
done:
    ret
#elif defined(VERIFY_GIFT)
    mov x0, x24
    mov x1, xzr
    bl save
    mov x0, x24
    mov x1, xzr
    bl gold
    cmp w0, w25
    b.ne cancel
    mov x0, x24
    mov x1, xzr
    bl money
    cmp w0, w21
    b.ne cancel
    ldr x20, [x19, #32]
    mov x0, xzr
    bl text_manager
    b popup
#else
    // Within GuiShopMenu.OnBuyButton, x19 is the menu, x21 the selection.
    ldr w1, [x21, #16]
    cmp w1, #15
    b.hi cancel
    adr x8, values
    ldr w8, [x8, w1, uxtw #2]
    cmp w8, #0
    b.eq cancel
    csel w22, w8, wzr, gt
    cneg w23, w8, lt
    csel w23, w23, wzr, lt
    mov x0, xzr
    bl profile
    cbz x0, cancel
    mov x24, x0
    mov x1, xzr
    bl gold
    adds w25, w0, w22
    b.vs cancel
    mov x0, x24
    mov x1, xzr
    bl money
    adds w21, w0, w23
    b.vs cancel
    mov x0, x24
    mov w1, w22
    mov x2, xzr
    bl add_gold
    mov x0, x24
    mov w1, w23
    mov x2, xzr
    bl add_money
    b verify_gift
#endif
