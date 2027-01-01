#include "launch.h"
#include "console.h"
// QEMU-only hook. Never trust the fallback physical address in the upstream console.
void display(const Board *b, const Result *r) {
    if (!b->simulation || b->framebuffer.start!=0x42000000 ||
        b->framebuffer.size<(uint64_t)FB_H*FB_STRIDE ||
        r->args.Video[0]!=b->framebuffer.start || r->args.Video[2]!=FB_STRIDE ||
        r->args.Video[3]!=FB_W || r->args.Video[4]!=FB_H || r->args.Video[5]!=32) return;
    con_fb=(volatile uint32_t *)(uintptr_t)b->framebuffer.start;
    con_clear(0xff0d1d2e);
    con_str("B4Q","Z Flip4   /   QEMU virt   /   EL1");
    con_str("MODE","Simulation only   |   synthetic sidecars");
    con_skip();
    con_str("DISPLAY","1080 x 2640   BGRA   stride 4320");
    con_hex("FB",r->args.Video[0]);
    con_hex("DRAM",r->args.PhysicalBase);
    con_hex("SIZE",r->args.MemorySize);
    con_hex("ADT VA",r->args.DeviceTree);
    con_hex("ARGS PA",r->arg_pa);
    con_hex("ENTRY",r->entry_pa);
    con_skip();
    con_str("NEXT","DarwinEnter -> XNU 12377   arm64e");
}
