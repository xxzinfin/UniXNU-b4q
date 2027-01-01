"""Trace only the locally built kernel on QEMU virt. No physical media or network."""
import os,subprocess as sp,sys,resource,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0,str(root/'phase4'))
from b4q_profile import make_adt
from pack import pack
out=Path('build/bringup')
phase=Path('build/phase4')
kernel=Path('build/4ef/kernel')
def limit():
    resource.setrlimit(resource.RLIMIT_FSIZE,(24<<20,24<<20))
def execute():
    sp.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=kernel,check=True)
    from threads import relink
    if sys.argv[1:] not in ([],['--provider']):raise SystemExit('Unsupported option')
    k=relink('--provider' in sys.argv)
    dt=make_adt(out,0xfffffff007004000,sim=True)
    from adt import adapt
    dt=adapt(dt,True)
    (out/"virt.adt").write_bytes(dt)
    (out/"board.adt").write_bytes(adapt(make_adt(out,0xfffffff007004000),False))
    parts=[k,dt]+[(phase/'synthetic-stage'/n).read_bytes() for n in ('scratch-data.img','kernel.macho.trustcache','kernel.macho.gpuaddon','kernel.macho.vroot')]
    image=out/'qemu-xnu.initrd'
    image.write_bytes(pack(parts))
    trace=out/'xnu.trace'
    cmd=['qemu-system-aarch64','-machine','virt,virtualization=off,secure=off,gic-version=3',
         '-icount','shift=0,sleep=off','-accel','tcg','-cpu','max','-m','768M','-smp','1','-nographic','-nic','none','-nodefaults','-monitor','none',
         '-serial','file:'+str(out/'uart.log'),'-no-reboot','-kernel',out/'display.bin','-dtb',phase/'qemu.dtb','-initrd',image,
         '-d','in_asm,int','-D',trace]
    from capture import snapshot,encode
    from trace import report
    cmd+=['-S','-qmp','stdio']
    with sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,preexec_fn=limit,bufsize=0) as p:
        try:
            snapshot(out,p)
            p.wait(timeout=5)
        finally:
            if p.poll() is None:p.kill()
    log=(out/'uart.log').read_bytes()
    assert p.returncode==0 and b'B4Q EL1: DarwinEnter' in log
    encode(out)
    stages=report()
    for name in ['__start','_arm_init','_SecureDTInit','_arm_vm_init','_kernel_bootstrap_thread','__ZN22IOPlatformExpertDevice17configureDefaultsEv']:
        assert name in stages,name
    print('PASS QEMU EL1 -> XNU -> kernel_bootstrap_thread -> IOPlatformExpertDevice')
    state=json.loads((out/'status.json').read_text())
    if '--provider' in sys.argv:
        for name in ['_source_corecrypto14_bootstrap','_fipspost_post_integrity','_trust_cache_runtime_init']:
            assert name in stages,name
        assert state['provider']==0
        print('PASS provider registration returned 0, reached trust_cache_runtime_init')
    if '_panic' in stages:
        print('INCOMPLETE: kernel panic:',state.get('panic_format','inspect functions.txt'))
        if '--provider' in sys.argv and 'image4 interface not available' not in state.get('panic_format',''):
            raise SystemExit('Unexpected panic')
    else:print('INCOMPLETE: simulation only, boot unverified')
if __name__=='__main__': execute()
