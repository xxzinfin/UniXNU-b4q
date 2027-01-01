// Synthetic Mach-O entry for QEMU virt. Check fixed offsets independently of the loader.
.section .text, "ax"
.global _start
.macro eq reg, constant
    ldr x15, =\constant
    cmp \reg,x15
    b.ne fail
.endm
_start:
    mrs x1, CurrentEL
    eq x1,4
    mrs x1,sctlr_el1
    mov x2,#0x1005
    tst x1,x2
    b.ne fail
    tst x0,#0x3fff
    b.ne fail
    ldr w1,[x0]
    eq x1,0x20002
    ldp x3,x4,[x0,#8]
    eq x3,0xfffffff007004000
    eq x4,0x51004000
    adr x1,_start
    sub x1,x1,x4
    eq x1,0x1000
    ldr x1,[x0,#24]
    eq x1,0x10000000
    ldr x1,[x0,#0x478]
    eq x1,0x10000000
    ldr x1,[x0,#32]
    eq x1,0x51024000
    ldp x1,x2,[x0,#40]
    eq x1,0x42000000
    eq x2,1
    ldp x1,x2,[x0,#56]
    eq x1,4320
    eq x2,1080
    ldp x1,x2,[x0,#72]
    eq x1,2640
    eq x2,32
    ldr x5,[x0,#96]
    sub x5,x5,x3
    add x5,x5,x4
    eq x5,0x51010000
    ldr w1,[x0,#104]
    eq x1,ADT_LENGTH
    ldr x1,[x4,#0x4000]
    cbnz x1,fail
    // Check RAM disk, cache, addon and root policy PA/size pairs.
    .macro pair slot, pa, size, magic
    mov x6,#\slot
    add x6,x5,x6
    ldp w1,w2,[x6]
    orr x1,x1,x2,lsl #32
    eq x1,\pa
    ldp w2,w3,[x6,#8]
    orr x2,x2,x3,lsl #32
    eq x2,\size
    ldr x1,[x1]
    eq x1,\magic
    .endm
    pair DISK_SLOT,0x51014000,0x4000,0x4b5349444d415244
    pair TRUST_SLOT,0x51018000,56,0x800000001
    pair GPU_SLOT,0x5101c000,24,0x324444415550474e
    pair ROOT_SLOT,0x51020000,32,0x313042544f4f5256
    add x7,x0,#108
    adr x8,args
1:  ldrb w1,[x7],#1
    ldrb w2,[x8],#1
    cmp w1,w2
    b.ne fail
    cbnz w2,1b
    adr x0,ok
    b print
fail:
    adr x0,bad
print:
    mov x1,#0x09000000
2:  ldrb w2,[x0],#1
    cbz w2,3f
    str w2,[x1]
    b 2b
3:  wfe
    b 3b
args: .asciz "-v keepsyms=1 cpus=1 use_contiguous_hint=0"
ok: .asciz "PASS B4Q: EL1 x0, MMU off, boot_args, BSS, ADT, RAMDisk, TrustCache, GPU, root, video\n"
bad: .asciz "FAIL B4Q\n"
