// Read-only view of the primary GPT and APFS NX superblock. No MMIO or I/O here.
// This board uses 4 KiB logical blocks (ios-b4q/shim/ufs.c).
#include <stdint.h>
#include <stddef.h>
static uint64_t le(const uint8_t *p, unsigned n) {
    uint64_t x=0;
    while(n) x=(x<<8)|p[--n];
    return x;
}
static uint32_t crc(const uint8_t *p, unsigned n, int header) {
    uint32_t c=~0u;
    for(unsigned i=0;i<n;++i) {
        c^=header && i>=16 && i<20?0:p[i];
        for(unsigned b=0;b<8;++b) c=(c>>1)^((0-(c&1))&0xedb88320u);
    }
    return ~c;
}
static int used(const uint8_t *e) { return le(e,8)||le(e+8,8); }
int b4q_partition(const uint8_t *h,size_t len,uint64_t blocks,unsigned index,
                  const char *name,uint64_t *start,uint64_t *count) {
    if(!h || len<4096 || !start || !count || !name || blocks<16 ||
       le(h,8)!=0x5452415020494645ULL || le(h+8,4)!=65536 ||
       le(h+12,4)!=92 || le(h+16,4)!=crc(h,92,1) || le(h+20,4) ||
       le(h+24,8)!=1 || le(h+32,8)!=blocks-1 || le(h+72,8)!=2) return 0;
    uint64_t lo=le(h+40,8),hi=le(h+48,8);
    unsigned n=(unsigned)le(h+80,4);
    if(!index || index>n || n>128 || le(h+84,4)!=128 || len-4096<128*n ||
       lo<2+(n+31)/32 || hi<lo || hi>=blocks-1-(n+31)/32 ||
       crc(h+4096,n*128,0)!=le(h+88,4)) return 0;
    const uint8_t *entries=h+4096, *selected=entries+128*(index-1);
    if(!used(selected))return 0;
    for(unsigned i=0;i<n;++i) {
        const uint8_t *e=entries+128*i;
        if(!used(e))continue;
        uint64_t a=le(e+32,8),b=le(e+40,8);
        if(a<lo || b<a || b>hi)return 0;
        for(unsigned j=0;j<i;++j) {
            const uint8_t *q=entries+128*j;
            if(used(q) && a<=le(q+40,8) && le(q+32,8)<=b)return 0;
        }
    }
    unsigned k=0;
    for(;k<36 && name[k];++k)if(le(selected+56+2*k,2)!=(unsigned char)name[k])return 0;
    if(!k || k==36 || le(selected+56+2*k,2))return 0;
    *start=le(selected+32,8);
    *count=le(selected+40,8)-*start+1;
    return 1;
}
int b4q_nx(const uint8_t *p,size_t n,uint64_t size) {
    if(!p || n<4096 || le(p+32,4)!=0x4253584e || le(p+36,4)!=4096 ||
       le(p+8,8)!=1 || !le(p+16,8) || le(p+24,2)!=1 || size%4096 ||
       le(p+40,8)!=size/4096 || !size)return 0;
    const uint64_t mod=0xffffffffu;
    uint64_t a=0,b=0;
    for(unsigned i=8;i<4096;i+=4){ a+=le(p+i,4); b+=a; }
    uint64_t l=mod-(a+b)%mod, r=mod-(a+l)%mod;
    return le(p,4)==l && le(p+4,4)==r;
}
