/* Clean-room N64 IPL3 bootloader (runs in SP DMEM at 0xA4000040).
 * Initializes CP0, acknowledges PIF, DMAs 1 MB from Cart ROM (0x10001000)
 * into RDRAM (0x80000400), invalidates I/D caches, and jumps to _start.
 */
.set noreorder
.set noat
.set mips3

.section .text.ipl3, "ax"
.globl ipl3_entry
ipl3_entry:
    /* Set CP0 Status = 0x34000000 (COP0/COP1/FR enabled, BEV=0) */
    lui   $t0, 0x3400
    mtc0  $t0, $12
    mtc0  $zero, $11         /* Compare = 0 */

    /* CP0 Config = 0x0006E463 (KSEG0 cached writeback) */
    lui   $t0, 0x0006
    ori   $t0, $t0, 0xE463
    mtc0  $t0, $16

    /* Acknowledge PIF boot (write 0x08 to 0xBFC007FC) */
    lui   $t0, 0xBFC0
    ori   $t1, $zero, 0x08
    sw    $t1, 0x07FC($t0)

    /* Configure PI BSD Domain 1 timings */
    lui   $t0, 0xA460
    ori   $t1, $zero, 0x40
    sw    $t1, 0x0014($t0)   /* PI_BSD_DOM1_LAT */
    ori   $t1, $zero, 0x12
    sw    $t1, 0x0018($t0)   /* PI_BSD_DOM1_PWD */
    ori   $t1, $zero, 0x07
    sw    $t1, 0x001C($t0)   /* PI_BSD_DOM1_PGS */
    ori   $t1, $zero, 0x03
    sw    $t1, 0x0020($t0)   /* PI_BSD_DOM1_RLS */

    /* Wait for PI idle */
pi_wait1:
    lw    $t1, 0x0010($t0)
    andi  $t1, $t1, 0x03
    bnez  $t1, pi_wait1
    nop

    /* DMA 1 MB from Cart ROM 0x10001000 -> RDRAM 0x00000400 */
    ori   $t1, $zero, 0x0400
    sw    $t1, 0x0000($t0)   /* PI_DRAM_ADDR */
    lui   $t1, 0x1000
    ori   $t1, $t1, 0x1000
    sw    $t1, 0x0004($t0)   /* PI_CART_ADDR */
    lui   $t1, 0x000F
    ori   $t1, $t1, 0xFFFF
    sw    $t1, 0x000C($t0)   /* PI_WR_LEN (1 MB - 1) */

    /* Wait for PI DMA completion */
pi_wait2:
    lw    $t1, 0x0010($t0)
    andi  $t1, $t1, 0x03
    bnez  $t1, pi_wait2
    nop

    /* Invalidate I-cache (16 KB, 32-byte line) */
    lui   $t0, 0x8000
    lui   $t1, 0x8000
    ori   $t1, $t1, 0x4000
icache_inv:
    cache 0x00, 0($t0)
    addiu $t0, $t0, 32
    bne   $t0, $t1, icache_inv
    nop

    /* Invalidate D-cache (8 KB, 16-byte line) */
    lui   $t0, 0x8000
    lui   $t1, 0x8000
    ori   $t1, $t1, 0x2000
dcache_inv:
    cache 0x01, 0($t0)
    addiu $t0, $t0, 16
    bne   $t0, $t1, dcache_inv
    nop

    /* Jump to RDRAM entry point 0x80000400 */
    lui   $t0, 0x8000
    ori   $t0, $t0, 0x0400
    jr    $t0
    nop
