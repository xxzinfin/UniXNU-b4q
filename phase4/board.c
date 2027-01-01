#include "board.h"
#include <libfdt.h>

// Limit the search to the b4q high bank slice described in ios-b4q/docs/b4q-hardware.md.
// FDT coverage is necessary, but is not evidence of firmware ownership on real hardware.
static int istext(const void *f,int n,const char *key,const char *expected) {
    int len; const char *v=fdt_getprop(f,n,key,&len);
    return v && len==(int)strlen(expected)+1 && !memcmp(v,expected,len);
}
static int address(const void *f,int n,const char *key,UINT64 *out) {
    int len; const fdt32_t *p=fdt_getprop(f,n,key,&len);
    if (!p || (len!=4 && len!=8)) return 0;
    *out=fdt32_to_cpu(p[0]);
    if(len==8) *out=(*out<<32)|fdt32_to_cpu(p[1]);
    return 1;
}
static Span pair(const fdt32_t *reg) {
    return (Span){fdt64_ld((const fdt64_t *)reg),fdt64_ld((const fdt64_t *)(reg+2))};
}
static int cells(const void *f,int n) {
    return n>=0 && fdt_address_cells(f,n)==2 && fdt_size_cells(f,n)==2;
}
// ABL on the tested Samsung board exposes generic Qualcomm compatible strings.
// Require the full Samsung board tuple. "cape" alone matches other handsets.
static int b4q_cape(const void *f) {
    UINT64 soc,board;
    return !fdt_node_check_compatible(f,0,"qcom,cape-mtp") &&
           !fdt_node_check_compatible(f,0,"qcom,cape") &&
           istext(f,0,"model","Samsung B4Q PROJECT (board-id,10)") &&
           address(f,0,"qcom,msm-id",&soc) && soc==0x21200010000ULL &&
           address(f,0,"qcom,board-id",&board) && board==0x100080000000aULL;
}
static int ram_contains(const void *f, Span a) {
    int n,len,found=0;
    fdt_for_each_subnode(n,f,0) {
        if (!istext(f,n,"device_type","memory") || istext(f,n,"status","disabled")) continue;
        const fdt32_t *reg=fdt_getprop(f,n,"reg",&len);
        if (!reg || len<=0 || len%16) return 0;
        for(int i=0;i<len/4;i+=4) {
            Span r=pair(reg+i);
            if(!valid(r)) return 0;
            if(a.start>=r.start && a.start+a.size<=r.start+r.size) found++;
        }
    }
    return found==1;
}
const char *board_read(Board *b,const void *f,size_t limit,Span loader,int sim) {
    if(limit<40 || fdt_check_full(f,limit) || !cells(f,0)) return "FDT";
    int chosen=fdt_path_offset(f,"/chosen"), res=fdt_path_offset(f,"/reserved-memory");
    if (sim) {
        if (fdt_node_check_compatible(f,0,"b4q,qemu-test")) return "BOARD";
    } else if (!b4q_cape(f) && (fdt_node_check_compatible(f,0,"samsung,b4q") ||
               fdt_node_check_compatible(f,0,"qcom,sm8475"))) return "BOARD";
    if (!cells(f,res) || chosen<0) return "NODES";
    int len;
    if (!fdt_getprop(f,res,"ranges",&len) || len) return "RANGES";
    b->simulation=sim;
    b->plan_only=0;
    b->floor=sim?0x50000000ULL:0x840000000ULL;
    b->ceiling=sim?0x63000000ULL:0x93d300000ULL;
    b->loader=loader;
    b->fdt=(Span){(uintptr_t)f,fdt_totalsize(f)};
    UINT64 lo,hi;
    if (!address(f,chosen,"linux,initrd-start",&lo) || !address(f,chosen,"linux,initrd-end",&hi)
        || !lo || hi<=lo || (lo&7) || hi-lo>0x30000000ULL) return "INITRD";
    b->initrd=(Span){lo,hi-lo};
    b->payload_size=hi-lo;
    if (!valid(loader) || !ram_contains(f,b->initrd) || overlap(b->initrd,loader) ||
        overlap(b->initrd,b->fdt)) return "INITRD_RANGE";
    int n,found=0;
    fdt_for_each_subnode(n,f,res) {
        if(!istext(f,n,"label","cont_splash_region")) continue;
        const fdt32_t *r=fdt_getprop(f,n,"reg",&len);
        if(!r || len!=16 || found++) return "SPLASH";
        b->framebuffer=pair(r);
    }
    if (!found || !valid(b->framebuffer) ||
        b->framebuffer.start!=(sim?0x42000000ULL:0xb8000000ULL) ||
        b->framebuffer.size<4320ULL*2640 || overlap(b->framebuffer,b->initrd) ||
        overlap(b->framebuffer,loader) || overlap(b->framebuffer,b->fdt)) return "VIDEO";
    return NULL;
}
#include "live/pools.h"
int window_clear(const Board *b,const void *f,Span w) {
    if(!valid(w) || w.start<b->floor || w.start+w.size>b->ceiling ||
       !ram_contains(f,w) || overlap(w,b->initrd) || overlap(w,b->loader) || overlap(w,b->fdt)) return 0;
    int n,res=fdt_path_offset(f,"/reserved-memory");
    const int plan=b->plan_only && !b->simulation && b4q_cape(f);
    const Span tail={0x902000000ULL,0x7e000000ULL};
    unsigned seen=0;
    if(plan && (w.start+w.size>tail.start || !ram_contains(f,tail) ||
            overlap(tail,b->initrd) || overlap(tail,b->loader) || overlap(tail,b->fdt))) return 0;
    fdt_for_each_subnode(n,f,res) {
        if (istext(f,n,"status","disabled")) continue;
        int len;
        const fdt32_t *r=fdt_getprop(f,n,"reg",&len);
        if(!r) {
            if(plan) {
                Span slot={0,0};
                unsigned id=plan_pool(f,n,&slot);
                if(id) {
                    if((seen&id) || !valid(slot) || slot.start<tail.start ||
                        slot.start+slot.size>tail.start+tail.size || overlap(w,slot)) return 0;
                    seen|=id;
                    continue;
                }
            }
            // A size-only reservation can be excluded only when every allowed
            // allocation range is disjoint. Never guess an Android CMA address.
            UINT64 bytes;
            if(!address(f,n,"size",&bytes) || !bytes) return 0;
            r=fdt_getprop(f,n,"alloc-ranges",&len);
            if(!r || len<=0 || len%16) return 0;
        }
        if(len<=0 || len%16) return 0;
        for(int i=0;i<len/4;i+=4) {
            Span s=pair(r+i);
            if(!valid(s)||overlap(w,s)||(plan && overlap(tail,s))) return 0;
        }
    }
    if(plan && seen!=7) return 0;
    int count=fdt_num_mem_rsv(f);
    if(count<0) return 0;
    for(int i=0;i<count;i++) {
        uint64_t pa,bytes;
        if(fdt_get_mem_rsv(f,i,&pa,&bytes)) return 0;
        Span s={pa,bytes};
        if(!valid(s)||overlap(w,s)||(plan && overlap(tail,s))) return 0;
    }
    return 1;
}
