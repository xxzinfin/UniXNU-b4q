// QEMU only. No handset MMIO. XNU's SecureDT runs on the ADT placed by DarwinBoot.
#include <pexpert/arm64/boot.h>
#include <pexpert/device_tree.h>
__attribute__((noreturn)) static void stop(const char *s) {
    volatile uint32_t *uart=(void *)0x09000000;
    while(*s) { while(uart[6]&32) {} *uart=*s++; }
    *uart=10;
    for(;;) __asm__ volatile("wfe");
}
void panic(const char *fmt,...) { (void)fmt; stop("FAIL SecureDT bounds"); }
static void expect(const char *path,const char *key,const void *data,unsigned bytes) {
    DTEntry entry;
    const void *value;
    unsigned size;
    if(SecureDTLookupEntry(NULL,path,&entry)!=kSuccess ||
       SecureDTGetProperty(entry,key,&value,&size)!=kSuccess ||
       size!=bytes || memcmp(value,data,size)) stop("FAIL SecureDT property");
}
__attribute__((section(".text.start"),noreturn))
void early(const boot_args *a) {
    uintptr_t el,ctl;
    __asm__ volatile("mrs %0,CurrentEL":"=r"(el));
    __asm__ volatile("mrs %0,sctlr_el1":"=r"(ctl));
    if(el!=4 || (ctl&0x1005) || a->Revision!=2 || a->Version!=2 ||
       a->physBase!=0x51004000 || a->memSize!=0x10000000 ||
       a->Video.v_width!=1080 || a->Video.v_height!=2640 ||
       a->Video.v_rowBytes!=4320) stop("FAIL boot_args");
    uintptr_t offset=(uintptr_t)a->deviceTreeP-a->virtBase;
    if(offset>=a->memSize || a->deviceTreeLength>a->memSize-offset) stop("FAIL ADT range");
    SecureDTInit((void *)(a->physBase+offset),a->deviceTreeLength);
    expect("/chosen","dram-base",&a->physBase,8);
    expect("/chosen","dram-size",&a->memSize,8);
    expect("/psci","method","smc",4);
    expect("/cpus/cpu7","reg",&(uint32_t){0x700},4);
    expect("/arm-io/intc","redistributor-stride",&(uint64_t){0x40000},8);
    expect("/arm-io/timer","clock-frequency",&(uint32_t){19200000},4);
    expect("/arm-io/timer","interrupts",(uint32_t[]){1,11,4},12);
    stop("PASS XNU SecureDT: EL1 boot_args, DRAM, PSCI, CPU7, GICv3, timer");
}
