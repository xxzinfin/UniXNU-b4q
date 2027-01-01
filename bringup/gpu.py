"""Build real arm64e objects against the Phase 4E XNU compilation database."""
from pathlib import Path
import os,sys,subprocess as sp,json
root=Path.cwd()
os.environ.update(UNIXNU_XNU_ARCH='arm64e',UNIXNU_IOS_VERSION='27.0',ZERO_AR_DATE='1')
sys.path.insert(0,str(root/'sources/UniXNU-core/scripts'))
import kernel_target
base=root/'build/4ef'
sdk=Path((base/'sdkdir').read_text().strip())
recipe=sdk/'.deps/driver-build/build/armcpu/compile-command.json'
if not recipe.is_file():
    raise SystemExit('Rebuild Phase4E first (temporary SDK missing)')
cwd=json.loads((base/'platform/IOPlatformExpert.cpo.json').read_text().strip().rstrip(','))['directory']
args=json.loads(recipe.read_text())
assert args[1]=='-xc++' and args[2].endswith('/ArmCpu.cpp') and args[3]=='-o'
assert not set(args).intersection(['-MF','-MT','-MJ','-MD'])
out=root/'build/bringup/gpu'
out.mkdir(exist_ok=True)
core=root/'build/A730-reference/kernel'
package=root/'sources/xiaomi-pad6max-macos/package'
pm4=root/'sources/AdrenoPM4'
def build(src):
    obj=out/(src.stem+'.o')
    cmd=[args[0],args[1],str(src),'-o',str(obj),*args[5:]]
    if src.suffix=='.c':
        cmd=[a.replace('-xc++','-xc').replace('-std=gnu++2b','-std=gnu17').replace('--driver-mode=g++','--driver-mode=gcc') for a in cmd if a not in ('-fsized-deallocation','-fno-c++-static-destructors','-fno-rtti','-fapple-kext','-fno-threadsafe-statics')]
    cmd += ['-I'+str(d) for d in (core,core/'ArmSmmu4K',package,pm4)]
    sp.run(cmd,check=True,cwd=cwd)
    kernel_target.check_object(obj.read_bytes(),src.name)
    return obj
for group,files in [('TurnipCore',sorted(core.glob('*.cpp'))+sorted((core/'ArmSmmu4K').glob('*.c'))+[pm4/'AdrenoPM4.c']),('YudiReference',[package/'YudiTurnipA730.cpp'])]:
    objs=[build(p) for p in files]
    archive=out/('lib'+group+'.a')
    if archive.exists():archive.unlink()
    sp.run(['llvm-ar','rcsD',archive,*objs],check=True)
    print('PASS',archive.name,len(objs),'arm64e objects')
