// Non-root Android arm64 ELF. Only read(stdin), write(stdout), getuid and exit.
// No physical mappings, system property writes, MMIO, or branches into the payload.
#include "launch.h"
#include <pexpert/device_tree.h>
static uint8_t tree[2<<20] __attribute__((aligned(16)));
static uint8_t input[32<<20] __attribute__((aligned(16)));
static uint8_t scratch[32<<20] __attribute__((aligned(16384)));
static Result result;
static long call(long nr,long a,long b,long c) {
    register long x8 __asm__("x8")=nr;
    register long x0 __asm__("x0")=a;
    register long x1 __asm__("x1")=b;
    register long x2 __asm__("x2")=c;
    __asm__ volatile("svc 0":"+r"(x0):"r"(x8),"r"(x1),"r"(x2):"memory","cc");
    return x0;
}
static void say(const char *s) { call(64,1,(long)s,strlen(s)); }
__attribute__((noreturn)) static void finish(int code,const char *s) {
    say(s); say("\n"); call(93,code,0,0); __builtin_unreachable();
}
void panic(const char *fmt,...) { (void)fmt; finish(2,"FAIL SecureDT"); }
static void read_all(void *p,size_t size) {
    while(size) {
        long n=call(63,0,(long)p,size);
        if(n<=0 || (size_t)n>size) finish(3,"FAIL truncated input");
        p=(uint8_t *)p+n; size-=n;
    }
}
static void expect(const char *path,const char *key,const void *data,unsigned n) {
    DTEntry entry;
    const void *v;
    unsigned len;
    if(SecureDTLookupEntry(NULL,path,&entry)!=kSuccess ||
       SecureDTGetProperty(entry,key,&v,&len)!=kSuccess || len!=n || memcmp(v,data,n))
       finish(4,"FAIL ADT property");
}
#ifdef B4Q_BRINGUP
#include "../../bringup/probe.inc"
#endif
__attribute__((noreturn)) void _start(void) {
    if(call(174,0,0,0)!=2000) finish(5,"FAIL require shell uid 2000");
    say("PASS Android arm64 shell uid 2000, private buffers only\n");
    uint32_t lengths[2];
    read_all(lengths,sizeof lengths);
    if(lengths[0]>sizeof(tree)||lengths[1]>sizeof(input)) finish(6,"FAIL length");
    read_all(tree,lengths[0]); read_all(input,lengths[1]);
    Board b;
    const char *err=board_read(&b,tree,lengths[0],(Span){0xa8120000,0x40000+lengths[1]},0);
    if(err) finish(7,err);
    b.payload_size=lengths[1];
    err=prepare(&b,tree,input,lengths[1],&result,NULL,SIZE_MAX);
    if(!err || strcmp(err,"WINDOW")) finish(8,err?err:"FAIL strict check");
    say("PASS strict physical window rejected\n");
    b.plan_only=1;
    err=prepare(&b,tree,input,lengths[1],&result,scratch,sizeof(scratch));
    if(err) finish(9,err);
    DARWIN_BOOT_ARGS *a=&result.args;
    UINT64 off=a->DeviceTree-a->VirtualBase;
    UINT64 arg=result.arg_pa-a->PhysicalBase;
    if(a->PhysicalBase!=0x841004000ULL || a->MemorySize!=0xc0000000ULL ||
       result.bytes>sizeof(scratch) || arg>sizeof(scratch)-sizeof(*a) ||
       memcmp(a,scratch+arg,sizeof(*a)) || off>=result.bytes ||
       a->DeviceTreeLength>result.bytes-off || a->Video[0]!=0xb8000000 ||
       a->Video[3]!=1080 || a->Video[4]!=2640 || memcmp(scratch,"\xcf\xfa\xed\xfe",4))
        finish(10,"FAIL layout");
    say("PASS XNU Mach-O copied to process RAM, boot_args, 3 GiB plan, splash excluded\n");
    SecureDTInit(scratch+off,a->DeviceTreeLength);
    expect("/chosen","dram-base",&a->PhysicalBase,8);
    expect("/chosen","dram-size",&a->MemorySize,8);
    expect("/psci","method","smc",4);
    expect("/cpus/cpu7","reg",&(uint32_t){0x700},4);
    expect("/arm-io/intc","redistributor-stride",&(uint64_t){0x40000},8);
    expect("/arm-io/timer","clock-frequency",&(uint32_t){19200000},4);
#ifdef B4Q_BRINGUP
    more_tests();
#endif
    finish(0,"PASS XNU SecureDT on b4q, CPU7 PSCI GIC timer. No kernel execution.");
}
