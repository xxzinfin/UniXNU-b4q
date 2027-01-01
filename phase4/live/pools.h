// For layout planning only. No permission to write physical RAM.
// Keep 2016 MiB outside XNU. The two CMA locations were read from debugfs.
// rbin's nominal slot is inferred. Budget even an additional 1 GiB below CMA.
static unsigned plan_pool(const void *f,int n,Span *slot) {
    UINT64 size,alignment,extra;
    int len;
    const char *name=fdt_get_name(f,n,NULL);
    if(!name || !address(f,n,"size",&size)) return 0;
    unsigned id;
    if(!strcmp(name,"va_md_mem_region")) id=1;
    else if(!strcmp(name,"demura_heap_region")) id=2;
    else if(!strcmp(name,"rbin")) id=4;
    else return 0;
    if(!fdt_getprop(f,n,"reusable",&len) || len || fdt_getprop(f,n,"no-map",NULL)) return 0;
    const fdt32_t *ranges=fdt_getprop(f,n,"alloc-ranges",&len);
    if(!ranges || len!=(id==4?32:16)) return 0;
    Span allowed=pair(ranges);
    if(id==4) {
        Span low=pair(ranges+4);
        if(size!=0x32000000 || allowed.start!=0x800000000ULL || allowed.size!=0x180000000ULL ||
           low.start!=0x80000000 || low.size!=0x80000000 ||
           !address(f,n,"alignment",&alignment) || alignment!=0x2000000 ||
           !address(f,n,"expand_size",&extra) || extra!=0x40000000) return 0;
        *slot=(Span){0x94e000000ULL,size};
    } else {
        if(!istext(f,n,"compatible","shared-dma-pool") ||
           allowed.start!=0x100000000ULL || allowed.size!=0xfffffffeffffffffULL ||
           fdt_getprop(f,n,"expand_size",NULL)) return 0;
        if(id==1) {
            if(size!=0x1000000 || fdt_getprop(f,n,"alignment",NULL)) return 0;
            *slot=(Span){0x94d000000ULL,size};
        } else {
            if(size!=0x2800000 || !address(f,n,"alignment",&alignment) || alignment!=0x400000) return 0;
            *slot=(Span){0x94a800000ULL,size};
        }
    }
    return id;
}
