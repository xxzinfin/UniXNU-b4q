"""Place a MAC payload after the loader stack, inside the Image bounds."""
from pathlib import Path
import struct,subprocess as sp

def embed(folder,old,name,data):
    assert name in ('qemu','b4q-plan')
    asm=folder/'embed.S'
    binary=folder/(name+'-embedded.bin')
    obj=folder/'embed.o'
    elf=binary.with_suffix('.elf')
    (folder/'embed.dat').write_bytes(data)
    asm.write_text('.section .payload,"a"\n.incbin "build/4ef/embed.dat"\n')
    sp.run(['clang','--target=aarch64-none-elf','-c',asm,'-o',obj],check=True)
    files=['start.S','board.c','runtime.c','launch.c','strcmp.c','Entry.S','fdt.c','fdt_ro.c',
           'fdt_addresses.c','fdt_check.c',name]
    sp.run(['ld.lld','-static','-T','phase4/layout.ld','--gc-sections','--build-id=none','-N',
            *(old/(f+'.o') for f in files),obj,'-o',elf],check=True)
    symbols=sp.check_output(['llvm-nm',elf],text=True)
    assert (' DarwinEnter\n' in symbols)==(name=='qemu')
    assert not sp.check_output(['llvm-nm','-u',elf])
    sp.run(['llvm-objcopy','-O','binary',elf,binary],check=True)
    image=binary.read_bytes()
    offset=int(next(line.split()[0] for line in symbols.splitlines() if line.endswith(' _payload')),16)
    assert struct.unpack_from('<Q',image,16)[0]==len(image)
    assert offset<0x40000 and image[offset:]==data
    print('PASS embedded',name,'loader bytes',offset,'payload bytes',len(data))
    return binary
