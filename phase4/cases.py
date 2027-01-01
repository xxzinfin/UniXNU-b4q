"""SM8475 high bank plan tests on Mac and real AArch64 handoff tests on QEMU."""
import subprocess as sp
from test import OUT, UP, ROOT, run, make, qemu, make_adt, pack, P

def replace(seq,index,value):
    changed=seq.copy()
    changed[index]=value
    return changed

def change(blob,offset,data):
    return blob[:offset]+data+blob[offset+len(data):]

def prop(adt,key):
    return adt.index(key.encode()+b'\0')+36

def host_tests(parts):
    n=0
    dt=make_adt(OUT,0xfffffff007004000)
    parts=replace(parts,1,dt)
    original=pack(parts)
    ref=(ROOT/'phase4/b4q-reference.dts').read_text()
    def check(want,data=original,dts=ref,truncate=False):
        nonlocal n
        dts=dts.replace('0x90004000',hex(0x90000000+len(data)))
        f=OUT/'case.dtb'
        sp.run(['dtc','-I','dts','-O','dtb','-o',f,'-'],input=dts.encode(),check=True)
        if truncate: f.write_bytes(f.read_bytes()[:-11])
        path=OUT/'case.initrd'
        path.write_bytes(data)
        r=sp.run([OUT/'host',f,path],text=True,capture_output=True,timeout=8)
        expected='REJECT '+want if want else 'b4q plan:'
        assert r.returncode==int(bool(want)) and r.stdout.startswith(expected),(expected,r.stdout,r.stderr)
        if not n:
            print(r.stdout.strip())
            assert 'base=0x841004000 entry=0x841005000 x0=0x84100c000' in r.stdout
            assert 'window=0xc0000000' in r.stdout
            (OUT/'b4q-reference.dtb').write_bytes(f.read_bytes())
            (OUT/'b4q-synthetic.initrd').write_bytes(data)
        n+=1
    check(None)
    check('FDT',truncate=True)
    check('BOARD',dts=ref.replace('samsung,b4q','xiaomi,yudi'))
    check('VIDEO',dts=ref.replace('0x2b00000','0x4000'))
    check('INITRD_RANGE',dts=ref.replace('0x90000000','0x80080000').replace('0x90004000','0x80088000'))
    check('WINDOW',dts=ref.replace('0x42d00000','0x8000').replace('<9 0x3d300000','<8 0x45000000'))
    check('WINDOW',dts=ref.replace('/dts-v1/;','/dts-v1/;\n/memreserve/ 0x841040000 0x4000;'))
    check('WINDOW',dts=ref.replace('<8 0 1 0x80000000>','<8 0 0 0x80000000>'))
    check('WINDOW',dts=ref.replace('<0 0x90000000>','<8 0x50000000>').replace('<0 0x90004000>',f'<8 {0x50000000+len(original):#x}>'))
    check('FORMAT',original[:-1])
    check('FORMAT',change(original,0,b'SWEETXNU'))
    check('FORMAT',change(original,16,P('<Q',2**64-1)))
    check('FORMAT',change(original,64,b'z'*1024))
    check('FORMAT',pack(parts,cmd=b'cpus=8'))
    check('MACHO',pack(replace(parts,0,parts[0][:28])))
    for case in ['bad-subtype','bad-command','bad-overlap','bad-entry']:
        check('MACHO',pack(replace(parts,0,(OUT/'synthetic'/f'{case}.macho').read_bytes())))
    check('ADT',pack(replace(parts,1,dt[:-4])))
    check('ADT_BOARD',pack(replace(parts,1,dt.replace(b'samsung,b4q',b'otherxx,abc'))))
    check('ADT_BOARD',pack(replace(parts,1,change(dt,prop(dt,'dram-base'),bytes(8)))))
    check('STALE_MAP',pack(replace(parts,1,change(dt,prop(dt,'TrustCache'),b'X'))))
    check('TRUST',pack(replace(parts,3,bytes(56))))
    check('SIDECAR',pack(replace(parts,4,b'')))
    check('ROOT',pack(replace(parts,5,bytes(32))))
    check('GPU',pack(replace(parts,4,bytes(24))))
    check('RAMDISK',pack(replace(parts,2,b'DBRDISK1')))
    packed=P('<8sIIQQQQ',b'DBRDISK1',1,4096,8192,1,0,4096)+bytes(4096)
    check(None,pack(replace(parts,2,packed)))
    packed_dt=make_adt(OUT,0xfffffff007004000,packed=True)
    check(None,pack(replace(replace(parts,1,packed_dt),2,packed)))
    (OUT/'b4q-early.adt').write_bytes(dt)
    print(f'PASS {n} native checks (ASan + UBSan): 64-bit DRAM, reservations, ADT, bounds, sidecars and packed disks')

def main():
    run('python3',UP/'test-kernel-parser.py')
    parts=make()
    print('PASS UniXNU macOS 27.3 26C5035r ADT: 8 CPU IDs, PSCI, GICv3, timer and 256-byte seed')
    host_tests(parts)
    qemu(pack(replace(parts,0,(OUT/'synthetic/bad-entry.macho').read_bytes())),b'MACHO')
    qemu(pack(replace(parts,3,bytes(56))),b'TRUST')
    qemu(pack(replace(parts,1,change(parts[1],prop(parts[1],'darwinboot-memory-size'),P('<Q',0x40000000)))),b'WINDOW')
    qemu(pack(parts),b'PASS B4Q')
if __name__=='__main__': main()
