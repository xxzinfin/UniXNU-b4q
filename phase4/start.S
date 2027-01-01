// ABL / QEMU Linux arm64 Image entry. Preserve x0 (FDT) and stay on one CPU.
.section .text.head, "ax"
.global _head
_head:
    b start
    .long 0
    .quad 0x80000, _end, 0xa, 0, 0, 0
    .ascii "ARM\x64"
    .long 0
start:
    msr daifset,#15
    mrs x1, CurrentEL
    cmp x1,#4
    b.ne stop
    mrs x1,sctlr_el1
    tst x1,#1
    b.ne stop
    msr spsel,#1
    adr x1,_stack_top
    mov sp,x1
    adr x1,_bss_start
    adr x2,_bss_end
1:  cmp x1,x2
    b.hs 2f
    str xzr,[x1],#8
    b 1b
2:  bl b4q_main
stop:
    wfe
    b stop
