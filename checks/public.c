/* Offline only. No device handles, mapped registers or real block devices. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "efi.h"

static unsigned calls;
static EFI_STATUS EFIAPI read_block(EFI_BLOCK_IO_PROTOCOL *io, UINT32 id,
                                    EFI_LBA lba, UINTN size, VOID *p) {
    assert(io->Media->MediaId == id && size == 4096 && lba < 128);
    ++calls;
    memset(p, (int)lba, size);
    return 0;
}

static void storage(void) {
    EFI_BLOCK_IO_MEDIA media = {.MediaId=5, .MediaPresent=1, .BlockSize=4096,
                                .IoAlign=4096, .LastBlock=127};
    EFI_BLOCK_IO_PROTOCOL io = {.Media=&media, .ReadBlocks=read_block};
    _Alignas(4096) static uint8_t block[4096];
    uint8_t dst[8192];
    B4QEfi e = {0};
    B4QWindow window = {126,2};
    media.LogicalPartition=1;
    assert(!b4q_efi_open(&e,&io,block,sizeof block));
    media.LogicalPartition=0;
    assert(b4q_efi_open(&e,&io,block,sizeof block));
    assert(b4q_read10(&window,0,2,dst,sizeof dst,b4q_efi_read,&e));
    assert(dst[0]==126 && dst[4095]==126 && dst[4096]==127 && dst[8191]==127);
    assert(!b4q_read10(&window,1,2,dst,sizeof dst,b4q_efi_read,&e));
    assert(!b4q_read10(&window,0,2,dst,4096,b4q_efi_read,&e));
    ++media.MediaId;
    assert(!b4q_read10(&window,0,1,dst,sizeof dst,b4q_efi_read,&e));
    assert(!e.io && calls==2);
    puts("PASS UFS READ(10) and EFI media change, bounds and alignment");
}

static void touch(void) {
    B4QTouch t = {0};
    B4QPoint points[10];
    uint8_t events[10*16] = {0};
    b4q_inner_open(&t,1);
    uint32_t seq=t.generation;
    for (unsigned i=0;i<10;++i) {
        events[i*16]=(uint8_t)(0x40 | (i<<2));
        events[i*16+7]=(uint8_t)(9-i);
    }
    assert(b4q_decode(&t,seq,events,sizeof events,points,9)<0 && t.active==0);
    assert(b4q_decode(&t,seq,events,sizeof events,points,10)==10);
    assert(b4q_inner_open(&t,0)==1023);
    b4q_inner_open(&t,1);
    assert(b4q_decode(&t,seq,events,sizeof events,points,10)<0 && t.active==0);
    puts("PASS STM ten contacts, atomic failure, fold cancellation and stale events");
}

int main(void) {
    B4QBoard board={1,0x1d84000,0x3d00000,0x07030002,0x3da0000,
                    0x3d68000,0xa80000,0x49,51};
    assert(b4q_diagnostics(&board));
    board.irq++;
    assert(!b4q_diagnostics(&board));
    storage();
    touch();
    B4QGpuStats g={0};
    uint64_t bytes=(1080u*2640*4+16383u)&~16383u;
    assert(!b4q_gpu_rehearse(0x07040001,bytes,&g));
    assert(!b4q_gpu_rehearse(0x07030002,bytes-4096,&g));
    for (int i=0;i<3;i++) {
        assert(b4q_gpu_rehearse(0x07030002,bytes,&g));
        assert(g.leaves==bytes/4096 && g.packets==1);
    }
    printf("PASS A730 simulated mapping, %u leaves, PM4 NOP, teardown x3\n",g.leaves);
    return 0;
}
