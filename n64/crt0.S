/* Bare-metal N64 startup & cache helpers (RDRAM entry 0x80000400). */
.set noreorder
.set mips3

.section .text.boot, "ax"
.globl _start
_start:
    /* Set stack pointer near top of 4 MB RDRAM & initialize $gp */
    lui   $sp, 0x803F
    ori   $sp, $sp, 0xF000
    la    $gp, _gp

    /* Clear .bss */
    la    $t0, __bss_start
    la    $t1, __bss_end
    beq   $t0, $t1, bss_done
    nop
bss_loop:
    sw    $zero, 0($t0)
    addiu $t0, $t0, 4
    bltu  $t0, $t1, bss_loop
    nop
bss_done:

    /* Jump to C main() */
    jal   main
    nop

halt_loop:
    b     halt_loop
    nop

/* void dcache_wb_inval_range(uint32_t addr, uint32_t len) */
.section .text, "ax"
.globl dcache_wb_inval_range
dcache_wb_inval_range:
    addu  $t1, $a0, $a1
    /* Align start down to 16 bytes */
    ori   $t2, $zero, 0xFFF0
    lui   $t3, 0xFFFF
    or    $t2, $t2, $t3
    and   $t0, $a0, $t2
wb_loop:
    cache 0x19, 0($t0)       /* Hit Writeback Invalidate D */
    addiu $t0, $t0, 16
    bltu  $t0, $t1, wb_loop
    nop
    jr    $ra
    nop

/* void dcache_inval_range(uint32_t addr, uint32_t len) */
.globl dcache_inval_range
dcache_inval_range:
    addu  $t1, $a0, $a1
    ori   $t2, $zero, 0xFFF0
    lui   $t3, 0xFFFF
    or    $t2, $t2, $t3
    and   $t0, $a0, $t2
iv_loop:
    cache 0x11, 0($t0)       /* Hit Invalidate D */
    addiu $t0, $t0, 16
    bltu  $t0, $t1, iv_loop
    nop
    jr    $ra
    nop
