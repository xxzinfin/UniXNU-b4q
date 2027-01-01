#include "launch.h"
#include <WindowSize.h>
#include <PackedRamdisk.h>
#include "darwin.inc"

// B4QMAC01, 64-byte header, 1024-byte command line and six 8-byte-padded bodies.
// Input artifacts stay in DarwinBoot format. No iOS segment rebasing or file writes.
enum { MACH, ADT, DISK, TRUST, GPU, ROOT, PARTS };
typedef struct { const UINT8 *p; UINTN n; } Blob;
static int split(const UINT8 *p,size_t n,Blob part[PARTS]) {
    const UINT64 caps[]={256,16,256,16,64,128};
    if(n<1088 || memcmp(p,"B4QMAC01",8) || U64(p+8)!=n) return 0;
    const char *cmd=(const char *)p+64;
    if(!memchr(cmd,0,1024)) return 0;
    if(strcmp(cmd,"-v keepsyms=1 cpus=1 use_contiguous_hint=0")) return 0;
    size_t cursor=1088;
    for(unsigned i=0;i<PARTS;i++) {
        UINT64 len=U64(p+16+i*8);
        if(len>(caps[i]<<20) || cursor>n || len>n-cursor) return 0;
        part[i]=(Blob){len?p+cursor:NULL,len};
        cursor+=ALIGN_VALUE(len,8);
    }
    return cursor==n && part[MACH].n && part[ADT].n && part[TRUST].n;
}
static void setpair(UINT8 *p,UINT64 address,UINT64 n) {
    memcpy(p,&address,8); memcpy(p+8,&n,8);
}
// AdtNode already proved all property offsets, string terminators and node bounds.
// UniXNU emits /chosen first. Deliberately reject other layouts during bring-up.
static int board_adt(Blob tree,UINT64 pa,UINT64 ram) {
    size_t off=0;
    int compatible=0,chosen=0,base=0,size=0;
    for(int depth=0;depth<=1;depth++) {
        if(off+8>tree.n || (!depth && U32(tree.p+off+4)==0)) return 0;
        UINT32 count=U32(tree.p+off);
        off+=8;
        while(count--) {
            const char *key=(const char *)tree.p+off;
            UINT32 len=U32(tree.p+off+32);
            const UINT8 *val=tree.p+off+36;
            off+=36+ALIGN_VALUE((UINT64)len,4);
            if(!depth && !strcmp(key,"compatible")) {
                size_t pos=0;
                while(pos<len) {
                    const char *v=(const char *)val+pos;
                    size_t n=strnlen(v,len-pos);
                    if(n==len-pos) return 0;
                    if(!strcmp(v,"samsung,b4q")) compatible++;
                    pos+=n+1;
                }
            }
            if(!depth) continue;
            if(!strcmp(key,"name") && len==7 && !memcmp(val,"chosen",7)) chosen++;
            if(!strcmp(key,"dram-base")) {
                if(len!=8 || U64(val)!=pa) return 0;
                base++;
            }
            if(!strcmp(key,"dram-size")) {
                if(len!=8 || U64(val)!=ram) return 0;
                size++;
            }
            if(!strcmp(key,"darwinboot-memory-outside")) return 0;
        }
    }
    return compatible==1 && chosen==1 && base==1 && size==1;
}
// v4 offline transport for the captured single-fragment vendor_boot layout.
// Do not search untrusted ramdisks for magic. The 15-byte project prefix
// puts the MAC header on an 8-byte boundary after this exact vendor fragment.
static int v4_payload(const UINT8 **payload,size_t *length) {
    const size_t vendor=21529929, start=vendor+15;
    const UINT8 *p=*payload;
    size_t n=*length;
    if(n<start+1088+20 || memcmp(p+vendor,"B4Q4F01\0\0\0\0\0\0\0",15) ||
       memcmp(p+n-12,"#BOOTCONFIG\n",12)) return 0;
    UINT32 bytes,sum,check=0;
    memcpy(&bytes,p+n-20,4);
    memcpy(&sum,p+n-16,4);
    if(!bytes || bytes>32768 || bytes>n-20-start-1088) return 0;
    size_t end=n-20-bytes;
    for(size_t i=end;i<n-20;i++) check+=p[i];
    if(check!=sum || U64(p+start+8)!=end-start) return 0;
    *payload=p+start;
    *length=end-start;
    return 1;
}
const char *prepare(const Board *b,const void *f,const uint8_t *in,size_t size,
                    Result *out,void *dest,size_t available) {
    Blob part[PARTS]; KERNEL k; LAYOUT l;
    if(size!=b->payload_size) return "FORMAT";
    if(size>=8 && memcmp(in,"B4QMAC01",8) && !v4_payload(&in,&size)) return "FORMAT";
    if(!split(in,size,part)) return "FORMAT";
    if(ParseKernel(part[MACH].p,part[MACH].n,&k) || (k.Base & 0x3fff)) return "MACHO";
    Blob dt=part[ADT],tc=part[TRUST],rd=part[DISK],gpu=part[GPU],root=part[ROOT];
    UINTN off=0,slot[PARTS],excluded=MAX_UINTN,capacity=0,inputs=MAX_UINTN;
    UINT64 window=0,floor=0; BOOLEAN packed=FALSE,keep=FALSE;
    for(int i=0;i<PARTS;i++) slot[i]=MAX_UINTN;
    if(!AdtNode(dt.p,dt.n,&off,0,3,&slot[DISK],&slot[TRUST],&slot[GPU],&slot[ROOT],
        &window,&floor,&keep,&excluded,&capacity,&inputs) || off!=dt.n ||
        !AdtWindowConsistent(floor,excluded)) return "ADT";
    // Direct loading uses only a single contiguous, owned span. No EFI map reclamation.
    if(inputs!=MAX_UINTN || excluded!=MAX_UINTN || floor) return "EFI_MAP_REQUIRED";
    if(!window) window=WINDOW_SIZE;
    for(int i=DISK;i<PARTS;i++) {
        if((slot[i]!=MAX_UINTN)!=(part[i].n!=0)) return "SIDECAR";
        if(part[i].n && !IsZeroBuffer(dt.p+slot[i],16)) return "STALE_MAP";
    }
    if(!ValidTrustCaches(tc.p,tc.n)) return "TRUST";
    if(gpu.n && (gpu.n<24 || memcmp(gpu.p,"NGPUADD2",8) || U64(gpu.p+16)!=gpu.n)) return "GPU";
    if(!root.n) return "ROOT_REQUIRED";
    if(root.n && (root.n<32 || memcmp(root.p,"VROOTB01",8) || U64(root.p+8)!=1 ||
        !U64(root.p+16) || U64(root.p+16)>16 || U64(root.p+24)!=root.n)) return "ROOT";
    UINTN expanded;
    if(!RamdiskLayout(rd.p,rd.n,&expanded,&packed) || (keep&&!packed)) return "RAMDISK";
    UINT64 diskbytes=keep?rd.n:ALIGN_VALUE(expanded,SIZE_16KB);
    UINT64 pa=b->floor+(k.Base&(BLOCK_SIZE-1));
    if(pa<floor || k.Base>MAX_UINT64-window || !window_clear(b,f,(Span){pa,window})) return "WINDOW";
    if(!board_adt(dt,pa,window)) return "ADT_BOARD";
    PlaceImage(pa,&k,dt.n,diskbytes,tc.n,gpu.n,root.n,&l);
    if(l.Used>window-BLOCK_SIZE || l.Used>available) return "SPACE";
    DARWIN_BOOT_ARGS *a=&out->args;
    memset(out,0,sizeof(*out));
    a->Revision=2; a->Version=2; a->VirtualBase=k.Base; a->PhysicalBase=pa;
    a->MemorySize=window; a->MemorySizeActual=window; a->TopOfKernelData=pa+l.Used;
    a->DeviceTree=k.Base+(l.Tree-pa); a->DeviceTreeLength=dt.n;
    a->Video[0]=b->framebuffer.start; a->Video[1]=1; a->Video[2]=4320;
    a->Video[3]=1080; a->Video[4]=2640; a->Video[5]=32;
    memcpy(a->CommandLine,in+64,strlen((const char *)in+64)+1);
    out->arg_pa=l.Args; out->entry_pa=pa+(k.Entry-k.Base); out->bytes=l.Used;
    if(!dest) return NULL; // Plan only. No writes to the target window.
    UINT8 *base=dest, *tree=base+(l.Tree-pa);
    memset(base,0,l.Used);
    for(UINTN i=0;i<k.Count;i++) {
        SEGMENT *s=&k.Segments[i];
        memcpy(base+(s->Address-k.Base),part[MACH].p+s->FileOffset,s->FileSize);
    }
    memcpy(base+(l.Args-pa),a,sizeof(*a));
    memcpy(tree,dt.p,dt.n);
    UINT64 addrs[PARTS]={0,0,l.Ramdisk,l.TrustCache,l.Addon,l.Policy};
    for(int i=DISK;i<PARTS;i++) if(part[i].n) {
        UINT8 *to=base+(addrs[i]-pa);
        if(i==DISK && !keep) CopyRamdisk(to,rd.p,rd.n,packed);
        else memcpy(to,part[i].p,part[i].n);
        setpair(tree+slot[i],addrs[i],i==DISK?diskbytes:part[i].n);
    }
    return NULL;
}
