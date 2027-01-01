// Host-only memory model. Never use physical addresses or access hardware.
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "console.h"
#include "fdt.h"
_Static_assert(FB_W == 1080 && FB_H == 2640 && FB_STRIDE == 4320, "check b4q reference");
enum { N = FB_STRIDE / 4 * FB_H };
static uint32_t fb[N+2];
static uint32_t seen[N];
int main(int argc, char **argv) {
    assert(argc == 2);
    FILE *in = fopen(argv[1],"rb");
    assert(in);
    uint32_t tree[4096] = {0};
    assert(fread(tree,1,sizeof(tree),in)>40 && feof(in));
    fclose(in);
    uint64_t value=0;
    assert(fdt_chosen_u64((uintptr_t)tree,"demo32",&value) && value==0x1234);
    assert(fdt_chosen_u64((uintptr_t)tree,"demo64",&value) && value==0x123456789ULL);
    assert(!fdt_chosen_u64((uintptr_t)tree,"missing",&value));
    puts("PASS  Synthetic DTB /chosen 32-bit, 64-bit and missing fields");
    fb[0]=fb[N+1]=0x11223344;
    con_fb=fb+1;
    con_clear(BLUE);
    for (int i=0;i<N;i++) assert(con_fb[i]==BLUE);
    con_str("B4Q","HOST TEST");
    int ink=0;
    for(int i=0;i<N;i++) ink+=con_fb[i]!=BLUE;
    assert(ink>0 && fb[0]==0x11223344 && fb[N+1]==0x11223344);
    printf("PASS  Reference console in RAM, %dx%d, stride %d, %d text pixels\n",FB_W,FB_H,FB_STRIDE,ink);
    // Candidate mapping of a landscape buffer to clockwise portrait scanout.
    for (int y=0;y<FB_W;y++) for(int x=0;x<FB_H;x++) {
        size_t offset=(size_t)x*(FB_STRIDE/4)+(FB_W-1-y);
        assert(offset<N && !seen[offset]);
        seen[offset]=1;
    }
    for (int i=0;i<N;i++) assert(seen[i]);
    printf("PASS  Landscape mapping, %d pixels, %zu bytes/frame (CPU model only)\n",N,N*sizeof(uint32_t));
}
