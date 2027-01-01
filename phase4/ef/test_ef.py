"""Replay the captured board offline. Only generated inputs are executed in QEMU."""
import os,sys,struct,subprocess as sp,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test import ROOT,OUT,qemu,make,make_adt,pack
from embed import embed
from v4 import inspect,wrap,boot_image,unpack
B=ROOT/'build/4ef'
D=ROOT/'private/4ef'

def main():
    parts=make()
    k=bytearray(parts[0])
    code=(B/'early.bin').read_bytes()
    assert 0<len(code)<=4096
    k[4096:]=code.ljust(4096,b'\0')
    parts[0]=bytes(k)
    (B/'secure-dt-test.macho').write_bytes(k)
    qemu(pack(parts),b'PASS XNU SecureDT')
    v=inspect(D)
    generic=b'B4Q4F01'.ljust(15,b'\0')+pack(parts)
    test=boot_image((OUT/'qemu.bin').read_bytes(),generic)
    (B/'qemu-v4.fixture').write_bytes(test)
    kernel,rd=unpack(test)
    assert kernel==(OUT/'qemu.bin').read_bytes() and rd==generic
    initrd=wrap(bytes(v),rd)
    qemu(initrd,b'PASS XNU SecureDT')
    qemu(initrd[:-16]+bytes(4)+initrd[-12:],b'FORMAT')
    qemu(initrd[1:],b'FORMAT')
    qemu(bytes(4096),b'PASS XNU SecureDT',embed(B,OUT,'qemu',pack(parts)))
    # Use the actual linked XNU only for the Mac loader's bounded memory copy.
    # Do not execute the kernel or the payload's test-only accessory files.
    sp.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=B/'kernel',check=True)
    parts[0]=(B/'kernel/mach.development.bcm2837').read_bytes()
    assert struct.unpack_from('<4I',parts[0])[:2]==(0xfeedfacf,0x100000c)
    assert len(parts[0])>10<<20
    parts[1]=make_adt(B,0xfffffff007004000)
    generic=b'B4Q4F01'.ljust(15,b'\0')+pack(parts)
    image=embed(B,OUT,'b4q-plan',pack(parts)).read_bytes()
    # Preserve the observed length, never copy the user's Android ramdisk.
    dummy=bytes(1815145)
    candidate=boot_image(image,dummy)
    assert unpack(candidate)==(image,dummy)
    (B/'b4q-plan-v4.fixture').write_bytes(candidate)
    # Actual vendor fragment is used in a private host buffer only.
    with (D/'vendor_boot.raw').open('rb') as f:
        f.seek(4096)
        data=wrap(f.read(v),generic)
    print(f'4F host-only v4 test, real XNU={len(parts[0])}, combined initrd={len(data)}')
    replay(data,image[-len(pack(parts)):])

def replay(data,embedded):
    from unixnu.devicetree import read_fdt,number
    tree=read_fdt((D/'live.raw').read_bytes())
    def at(path):
        x=tree
        for name in path.split('/'):
            x=next(c for c in x.children if c.name==name)
        return x
    assert [number(at(f'cpus/cpu@{i<<8:x}').cells('reg')) for i in range(8)]==[i<<8 for i in range(8)]
    assert at('soc/psci').strings('method')==['smc']
    g=at('soc/interrupt-controller@17100000')
    assert g.cells('reg')==[0x17100000,65536,0x17180000,0x200000]
    assert number(g.cells('redistributor-stride'))==0x40000
    timer=at('soc/timer')
    assert timer.scalar('clock-frequency')==19200000 and timer.cells('interrupts')[6:9]==[1,11,0xff08]
    assert at('soc/qcom,kgsl-3d0@3d00000').scalar('qcom,chipid')==0x7030002
    assert at('reserved-memory/splash_region').cells('reg')==[0,0xb8000000,0,0x2b00000]
    print('PASS captured CPU IDs, PSCI, GICv3, 19.2MHz PPI 11 (raw 0xff08), Adreno 0x07030002, splash')
    blockers=[]
    for n in at('reserved-memory').children:
        if not n.enabled() or 'reg' in n.properties: continue
        ranges=n.properties.get('alloc-ranges',b'')
        if not ranges or any(pa<0x901004000 and pa+size>0x841004000 for pa,size in struct.iter_unpack('>QQ',ranges)):
            blockers.append(n.name)
    print('Dynamic allocation ranges intersecting candidate window:',', '.join(blockers))
    assert set(blockers)=={'va_md_mem_region','demura_heap_region','rbin'}
    with tempfile.TemporaryDirectory(dir=D) as tmp:
        f=Path(tmp)/'replay.dtb'
        p=Path(tmp)/'replay.initrd'
        p.write_bytes(data)
        f.write_bytes((D/'live.raw').read_bytes())
        def put(path,key,*words):
            sp.run(['fdtput','-t','x',f,path,key,*[hex(w) for w in words]],check=True)
        def check(want,inside=False):
            args=['--plan-only' if inside=='plan' else '--embedded'] if inside else []
            r=sp.run([OUT/'host',f,p,*args],capture_output=True,text=True,timeout=15)
            assert r.returncode==int(bool(want)) and r.stdout.startswith('REJECT '+want if want else 'b4q plan:'),(want,r.stdout,r.stderr[:500])
            print('Host replay',('guarded plan' if inside=='plan' else 'strict'),r.stdout.strip())
        # Untouched capture has an Android ramdisk length, not this payload.
        check('FORMAT')
        lo=number(at('chosen').cells('linux,initrd-start'))
        # Growing the ramdisk from the captured Android base crosses splash.
        assert lo+len(data)>0xb8000000
        put('/chosen','linux,initrd-end',0,lo+len(data))
        check('VIDEO')
        # Replay the embedded image on the unchanged capture, no guessed new initrd PA.
        f.write_bytes((D/'live.raw').read_bytes())
        p.write_bytes(embedded)
        check('WINDOW',True)
        check(None,'plan')
        for node,key,words in [('rbin','size',[0,0x34000000]),('demura_heap_region','alignment',[0,0x800000]),
                ('va_md_mem_region','alloc-ranges',[8,0x50000000,0,0x32000000]),
                ('rbin','reg',[8,0x50000000,0,0x32000000])]:
            put('/reserved-memory/'+node,key,*words)
            check('WINDOW','plan')
            f.write_bytes((D/'live.raw').read_bytes())
        put('/','qcom,board-id',0x10008,11)
        check('BOARD',True)
    print('PASS offline 4E/4F. B4Q plan passed. Strict physical path remains blocked. No device boot.')

if __name__=="__main__": main()
