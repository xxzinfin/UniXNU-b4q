"""Run specific SM8475 host checks. Do not stage a device, install a driver or build boot images."""
from pathlib import Path
import sys, shutil, subprocess, unittest, tempfile
root=Path(__file__).resolve().parents[1]
sources=root/'sources'
pad=sources/'xiaomi-pad6max-macos'
ref=sources/'TurnipMetal-host'
build=root/'build'
build.mkdir(exist_ok=True)
def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()

for line in (root/'sources.lock').read_text().splitlines():
    name,rev,url=line.split()
    path=sources/name
    if path==ref:
        for item in (root/'host-files.lock').read_text().splitlines():
            sha,rel=item.split()
            if git('hash-object',str(path/rel))!=sha: sys.exit('Changed reference '+rel)
        print(name,rev,'(host subset, blob IDs checked)')
        continue
    if git('-C',str(path),'rev-parse','HEAD')!=rev or git('-C',str(path),'status','--porcelain','--untracked-files=no'):
        sys.exit(f'Unexpected source revision or modifications in {name}')
    print(f'{name}: {rev}')
header=sources/'GopFramebuffer/NativeDpuBackend.h'
if git('hash-object',str(header))!='2535a2ce6839f263cfa43e15ed39510b29c0714b':
    sys.exit('Wrong GopFramebuffer 526b52c header')
if not (shutil.which('clang') and shutil.which('clang++')): sys.exit('No Clang')
sys.path.insert(0,str(pad))
from tests import test_yudi_turnip_a730 as gpu
gpu.REF_TURNIP=ref # Upstream uses an absolute path on its CI host.
sm='tests.test_sm8475_drivers_and_perf.TestSm8475DriversAndPerf.'
adt='tests.test_boot_guards_and_adt.'
tests=[adt+'TestAdtPatcher.test_roundtrip_identity',adt+'TestBootImageGuards',
       sm+'test_dpu81_ubwc4_hardware_scanout_backend',
       sm+'test_stage149_a730_mosaic_fixes_pwrup_simd32_and_magic_regs',
       'tests.test_yudi_turnip_a730.YudiTurnipA730Tests.test_kernel_hooks_and_iosurface_bindings_present',
       'tests.test_yudi_turnip_a730.YudiTurnipA730Tests.test_patch_turnipmetal_a730_idempotent_and_host_cpp']
suite=unittest.defaultTestLoader.loadTestsFromNames(tests)
res=unittest.TextTestRunner(verbosity=2).run(suite)
if not res.wasSuccessful() or res.skipped or res.testsRun!=8: sys.exit('A730 preflight incomplete')
print('PASS  A730 patch reapplied cleanly. C++ command ring and fake GPU kernel tests finished.')
dpu=build/'dpu-cpu'
subprocess.run(['/opt/homebrew/opt/llvm/bin/clang++','-std=c++17','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all','-I',header.parent,
                pad/'tests/yudi_dpu81_backend_host_test.cpp','-o',dpu],check=True)
subprocess.run([dpu],check=True,timeout=10)
# Keep a patched, isolated developer source tree. Never edit the downloaded checkout.
dest=build/'A730-reference'
if not dest.exists():
    with tempfile.TemporaryDirectory(dir=build) as td:
        tmp=Path(td)/'A730-reference'
        shutil.copytree(ref,tmp,ignore=shutil.ignore_patterns('.git','inputs','build'))
        if gpu.tm_patch.patch_turnipmetal(tmp,'all')!=11: sys.exit('Patch count changed')
        tmp.rename(dest)
for rel in (*gpu.tm_patch.USERSPACE_REPLS,*gpu.tm_patch.KERNEL_REPLS):
    rule=(gpu.tm_patch.USERSPACE_REPLS|gpu.tm_patch.KERNEL_REPLS)[rel]
    if not all(new in (dest/rel).read_text() for old,new in rule):
        sys.exit('Check local A730 reference: '+rel)
print('PASS  A730 host reference subset ready. No driver bundle or phone image built.')
b4q=build/'dpu-b4q'
subprocess.run(['/opt/homebrew/opt/llvm/bin/clang++','-std=c++17','-O1','-fsanitize=address,undefined',
                '-fno-sanitize-recover=all','-I',header.parent,'-I',pad/'tests',
                root/'checks/b4q_dpu.cpp','-o',b4q],check=True)
subprocess.run([b4q],check=True,timeout=10)
