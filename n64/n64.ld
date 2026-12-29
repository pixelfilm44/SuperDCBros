ENTRY(_start)

MEMORY {
    /* Stay inside the 1 MB PI DMA window loaded by IPL3 */
    rdram (rwx) : ORIGIN = 0x80000400, LENGTH = 0x000F0000
}

SECTIONS {
    .text.boot : ALIGN(16) {
        KEEP(*(.text.boot))
    } > rdram

    .text : ALIGN(16) {
        *(.text*)
    } > rdram

    .rodata : ALIGN(16) {
        *(.rodata*)
    } > rdram

    .data : ALIGN(16) {
        *(.data*)
        *(.sdata*)
    } > rdram

    _gp = ALIGN(16) + 0x7FF0;

    .bss : ALIGN(16) {
        __bss_start = .;
        *(.bss*)
        *(.sbss*)
        *(COMMON)
        . = ALIGN(16);
        __bss_end = .;
    } > rdram

    /DISCARD/ : {
        *(.reginfo)
        *(.MIPS.abiflags)
        *(.eh_frame*)
        *(.comment)
    }
}
