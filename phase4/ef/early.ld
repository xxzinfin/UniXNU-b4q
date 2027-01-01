ENTRY(early)
SECTIONS {
 . = 0xfffffff007005000;
 .text : { KEEP(*(.text.start)) *(.text*) *(.rodata*) }
 ASSERT(. <= 0xfffffff007008000, "early code too large")
 . = 0xfffffff007008000;
 .bss (NOLOAD) : { *(.bss*) *(COMMON) }
 ASSERT(SIZEOF(.bss) <= 0x4000, "early bss too large")
 /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
