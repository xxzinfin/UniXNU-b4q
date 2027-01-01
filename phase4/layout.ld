ENTRY(_head)
SECTIONS {
 . = 0;
 .text : { KEEP(*(.text.head)) *(.text*) }
 .rodata : { *(.rodata*) }
 .data : { *(.data*) }
 . = ALIGN(16);
 _bss_start = .;
 .bss : { *(.bss*) *(COMMON) }
 . = ALIGN(16);
 _bss_end = .;
 . += 0x20000;
 _stack_top = .;
 _payload = .;
 .payload : { KEEP(*(.payload)) }
 _end = .;
 /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
