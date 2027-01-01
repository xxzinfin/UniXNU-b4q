// Use a private buffer in place of physical RAM. No MMIO.
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include "launch.h"
static uint8_t *read_file(const char *path,size_t *len,size_t limit) {
    FILE *fp=fopen(path,"rb");
    if(!fp || fseek(fp,0,SEEK_END)) exit(2);
    long end=ftell(fp);
    if(end<=0 || (uint64_t)end>limit || fseek(fp,0,SEEK_SET)) exit(2);
    uint8_t *p=malloc(*len=end);
    if(!p || fread(p,1,*len,fp)!=*len) exit(2);
    fclose(fp); return p;
}
int main(int argc,char **argv) {
    int plan=argc==4 && !strcmp(argv[3],"--plan-only");
    int embedded=plan || (argc==4 && !strcmp(argv[3],"--embedded"));
    if(argc!=3 && !embedded) return 2;
    size_t fn,n;
    uint8_t *f=read_file(argv[1],&fn,0x1000000),*p=read_file(argv[2],&n,0x30000000);
    Board b; Result result;
    Span loader=embedded?(Span){0xa8120000,0x40000+n}:(Span){0x80080000,0x40000};
    const char *err=board_read(&b,f,fn,loader,0);
    if(!err && embedded) { b.payload_size=n; b.plan_only=plan; }
    if(!err) err=prepare(&b,f,p,n,&result,NULL,SIZE_MAX);
    if(!err) {
        uint64_t bytes=result.bytes;
        uint8_t *mem=malloc(bytes);
        if (!mem) return 2;
        err=prepare(&b,f,p,n,&result,mem,bytes);
        if(!err) {
            DARWIN_BOOT_ARGS *a=&result.args;
            if(memcmp(mem+(result.arg_pa-a->PhysicalBase),a,sizeof(*a))) return 3;
            printf("b4q plan: base=0x%" PRIx64 " entry=0x%" PRIx64 " x0=0x%" PRIx64
                   " top=0x%" PRIx64 " ADT_VA=0x%" PRIx64 " window=0x%" PRIx64 "\n",
                   a->PhysicalBase,result.entry_pa,result.arg_pa,a->TopOfKernelData,a->DeviceTree,a->MemorySize);
        }
        free(mem);
    }
    free(f); free(p);
    if(err) { printf("REJECT %s\n",err); return 1; }
    return 0;
}
