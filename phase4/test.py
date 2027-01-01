"""Build generated inputs only. Never pass a user-supplied executable to QEMU."""
from pathlib import Path
import os,struct,subprocess as sp,selectors,time
from b4q_profile import make_adt
from pack import pack, FILES, from_stage
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
OUT=ROOT/'build/phase4'
UP=ROOT/'sources/DarwinBoot/Test'
P=struct.pack
def run(*argv):
    sp.run(argv,check=True,timeout=30)
def make():
    run('python3',UP/'make-fixtures.py',OUT/'synthetic')
    folder=OUT/'synthetic'
    dt=make_adt(OUT,0xfffffff007004000,sim=True)
    defines=['-DADT_LENGTH='+str(len(dt))]
    for name,k in zip(('DISK','TRUST','GPU','ROOT'),('RAMDisk','TrustCache','GpuAddon','RootPolicies')):
        defines.append(f'-D{name}_SLOT='+str(dt.index(k.encode()+b'\x00')+36))
    run('clang','--target=aarch64-none-elf','-c',*defines,'phase4/probe.S','-o',OUT/'probe.o')
    run('ld.lld','-Ttext=0xfffffff007005000','-e','_start',OUT/'probe.o','-o',OUT/'probe.elf')
    run('llvm-objcopy','-O','binary',OUT/'probe.elf',OUT/'probe.bin')
    code=(OUT/'probe.bin').read_bytes()
    assert len(code)<4096
    k=bytearray((folder/'kernel.macho').read_bytes())
    k[4096:]=code.ljust(4096,b'\0')
    struct.pack_into('<I',k,8,0x80000002)
    parts=[bytes(k),dt,(folder/'ramdisk.bin').read_bytes(),(folder/'kernel.macho.trustcache').read_bytes(),
           P('<8sQQ',b'NGPUADD2',0,24),P('<8sQQQ',b'VROOTB01',1,1,32)]
    stage=OUT/'synthetic-stage'
    stage.mkdir(exist_ok=True)
    for name,data in zip(FILES,parts): (stage/name).write_bytes(data)
    assert from_stage(stage)==pack(parts)
    return parts

def qemu(data,want,loader=None):
    image=OUT/'test.initrd'
    image.write_bytes(data)
    cmd=['qemu-system-aarch64','-machine','virt,virtualization=off,secure=off','-accel','tcg',
         '-cpu','cortex-a76','-m','768M','-smp','1','-nographic','-nic','none','-monitor','none',
         '-serial','stdio','-no-reboot','-kernel',loader or OUT/'qemu.bin','-dtb',OUT/'qemu.dtb','-initrd',image]
    with sp.Popen(cmd,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT) as proc, selectors.DefaultSelector() as sel:
        buf=b''
        try:
            sel.register(proc.stdout,selectors.EVENT_READ)
            until=time.monotonic()+7
            while time.monotonic()<until and sel.select(max(0,until-time.monotonic())):
                chunk=os.read(proc.stdout.fileno(),4096)
                if not chunk: break
                buf+=chunk
                if buf.endswith(b'\n') and not buf.endswith(b'DarwinEnter\n'): break
        finally:
            if proc.poll() is None: proc.terminate()
            try: proc.wait(timeout=2)
            except sp.TimeoutExpired: proc.kill();proc.wait()
        print('QEMU:',buf.decode(errors='replace').strip())
        assert want in buf and b'FAIL' not in buf and ((b'DarwinEnter' in buf)==want.startswith(b'PASS')),buf

if __name__=='__main__':
    parts=make()
    qemu(pack(parts),b'PASS B4Q')
