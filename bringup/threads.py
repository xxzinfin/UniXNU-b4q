"""Prepare an isolated, static arm64e QEMU test kernel for XNU's rebase_threaded_starts."""
import sys,subprocess as sp,struct,shlex
from pathlib import Path
sys.path.insert(0,'sources/XnuPrelink')
from kc_image import Image,LC_DYLD_CHAINED_FIXUPS
out=Path('build/bringup').resolve()
d=Path(Path('build/4ef/sdkdir').read_text().strip())/'BUILD/kernel-macosx/DEVELOPMENT_ARM64_BCM2837'
name='mach.development.bcm2837'
def args(suffix):
    return shlex.split((d/(name+'.link')/(name+suffix)).read_text())
def relink(provider=False):
    files=d/'link.filelist'
    extra=[]
    if provider:
        from bootstrap import register
        files=register(out,d)
        archive=out/'provider/build/corecrypto-2023/libcorecrypto_kernel_noasm-namespaced.a'
        if not archive.is_file():raise FileNotFoundError('Run bringup/provider.py first')
        extra.append(str(archive))

    table=out/'thread-starts'
    table.write_bytes(b'\xff'*4096)
    raw=out/'kernel-linked'
    sp.run(['/usr/bin/clang',*[a for a in args('.linkarguments') if a!='-Wl,-rename_segment,__LASTDATA_CONST,__LAST'],'-Wl,-ios_version_min,27.0',
            '-Wl,-sectcreate,__TEXT,__thread_starts,'+str(table),'-Wl,-sectalign,__TEXT,__thread_starts,4',
            '-Wl,-add_split_seg_info,-kernel','-Wl,-alias_list,all-alias.exp','-Wl,-sectcreate,__LINKINFO,__symbolsets,symbolsets.plist','-filelist',files,'version.o','lastkerneldataconst.o','lastkernelconstructor.o',
            *args('.linkarchives'),*extra,'-o',raw],cwd=d,check=True)
    data=bytearray(raw.read_bytes())
    k=Image(data)
    section,=[s for s in k.sections if s['name']=='__thread_starts' and s['segment']=='__TEXT']
    assert section['size']==4096 and section['va']%4==0 and k.base==0xfffffff007004000
    at=k.offset(section['va'],4096)
    fix=k.fixups()
    # Only an import-free, format 7 input is supported. Flatten into 4-byte-stride threads.
    cmd=k.command(LC_DYLD_CHAINED_FIXUPS)[0]
    off,length=struct.unpack_from('<II',data,cmd+8)
    starts=off+struct.unpack_from('<I',data,off+4)[0]
    for i in range(struct.unpack_from('<I',data,starts)[0]):
        n=struct.unpack_from('<I',data,starts+4+i*4)[0]
        if n: assert struct.unpack_from('<H',data,starts+n+6)[0]==7
    entries=[0]
    visited=set()
    for site,(target,auth,*_) in sorted(fix.items()):
        assert k.base<=target<k.base+0x10000000 and site%4==0
        p=k.offset(site,8)
        v=struct.unpack_from('<Q',data,p)[0]
        if site not in visited: entries.append(site-k.base)
        step=((v>>51)&2047)*4
        if step:
            assert site+step in fix and site+step not in visited and step>=8
            visited.add(site+step)
        # XNU signs authenticated entries itself. Plain threaded entries encode absolute addresses.
        if not auth:
            low=target & ((1<<43)-1)
            assert low | 0xfffff80000000000 == target
            v=(v & ~((1<<51)-1)) | low | ((target>>56)<<43)
            struct.pack_into('<Q',data,p,v)
    assert 1<len(entries)<1024 and len(visited)+len(entries)-1==len(fix)
    struct.pack_into('<%dI'%len(entries),data,at,*entries)
    # The old dyld table no longer describes the static image. Retire its linkedit command.
    end=32+struct.unpack_from('<I',data,20)[0]
    assert length>0 and cmd+16<=end and k.command(LC_DYLD_CHAINED_FIXUPS)[1]==16
    data[cmd:end]=data[cmd+16:end]+bytes(16)
    for pos,diff in [(16,1),(20,16)]:struct.pack_into('<I',data,pos,struct.unpack_from('<I',data,pos)[0]-diff)
    assert not Image(data).command(LC_DYLD_CHAINED_FIXUPS)
    (out/'kernel-static').write_bytes(data)
    with (out/'symbols.txt').open('w') as f:sp.run(['/usr/bin/nm',raw],stdout=f,check=True)
    print('PASS XnuPrelink',len(fix),'pointers,',sum(x[1] for x in fix.values()),'authenticated,',len(entries)-1,'thread starts')
    if provider:
        import os
        from pack import ARGS
        sp.run([sys.executable,'sources/UniXNU-core/scripts/seal-source-crypto-kernel.py',out/'kernel-static','--kernel-args',ARGS.decode()],
               env=dict(os.environ,UNIXNU_XNU_ARCH='arm64e',UNIXNU_IOS_VERSION='27.0'),check=True)
        return (out/'kernel-static').read_bytes()
    return data
if __name__=='__main__':relink()
