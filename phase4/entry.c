#include "launch.h"
extern char _head[],_end[],_payload[];
extern void DarwinEnter(UINT64,UINT64,UINT64,UINT64,UINT64,UINT64) __attribute__((noreturn));
static Result result;
#ifdef QEMU_VIRT
static void log_uart(const char *s) {
    volatile uint32_t *uart=(void *)0x09000000;
    while(*s) { while(uart[6]&32) {} *uart=*s++; }
    *uart=10;
}
#else
// Published in the ELF for early debugger inspection. No display or storage writes.
volatile const char * volatile b4q_status;
volatile const Result * volatile b4q_result;
#endif
void b4q_main(const void *dtb) {
    Board b;
    Span image={(uintptr_t)_head,(uintptr_t)_end-(uintptr_t)_head};
#ifdef QEMU_VIRT
    int sim=1;
#else
    int sim=0;
#endif
    const char *err="NO_DTB";
    if(dtb && !((uintptr_t)dtb&7))
        err=board_read(&b,dtb,0x1000000,image,sim);
    const uint8_t *src=NULL;
    if(!err) {
        // The linker places a nonempty optional payload after BSS and the stack.
        // Continue excluding the entire original initrd and loader from XNU RAM.
        size_t embedded=(uintptr_t)_end-(uintptr_t)_payload;
        if(embedded) {
            src=(const uint8_t *)_payload;
            b.payload_size=embedded;
#ifndef QEMU_VIRT
            // Only this no-jump, no-destination diagnostic may plan dynamic slots.
            b.plan_only=1;
#endif
        } else src=(const uint8_t *)b.initrd.start;
        err=prepare(&b,dtb,src,b.payload_size,&result,NULL,SIZE_MAX);
    }
#ifdef QEMU_VIRT
    if(!err) err=prepare(&b,dtb,src,b.payload_size,&result,
                         (void *)result.args.PhysicalBase,result.bytes);
    if(err) { log_uart(err); return; }
    log_uart("B4Q EL1: DarwinEnter");
    DarwinEnter(result.arg_pa,result.entry_pa,result.args.PhysicalBase,result.bytes,
                result.args.Video[0],4320*2640);
#else
    b4q_status=err?err:"PLAN_ONLY";
    if(!err) b4q_result=&result;
#endif
}
