"""Offline ARM64 object comparison. These objects are not kernel modules."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,subprocess as sp,sys,re
base=Path(__file__).resolve().parents[1]
os.chdir(base)
out=Path('build/dp')
src=out/'src'
v=src/'vendor/qcom/opensource/display-drivers'
m=v/'msm'
mgr=src/'kernel_platform/msm-kernel/drivers/usb/typec/manager/usb_typec_manager_notifier.c'
hdr=out/'headers'
llvm=Path('/opt/homebrew/opt/llvm/bin')
clang=llvm/'clang'
resource=Path(sp.check_output([clang,'-print-resource-dir'],text=True).strip())/'include'
includes=[hdr/x for x in ['arch/arm64/include','arch/arm64/include/generated','include','arch/arm64/include/uapi','arch/arm64/include/generated/uapi','include/uapi','include/generated/uapi']]
includes.extend([Path('sources/b4q-dp-headers/include'),Path('sources/b4q-dp-headers/drivers/clk/qcom'),Path('sources/b4q-dp-headers/include/uapi'),v,v/'include',v/'include/linux',v/'rotator',m,m/'dp',m/'dsi',m/'sde',m/'samsung',v/'include/uapi/display'])
flags=['--target=aarch64-linux-gnu','-nostdinc','-isystem',str(resource),'-std=gnu89','-ffreestanding','-fno-builtin','-fno-strict-aliasing','-mgeneral-regs-only','-march=armv8.2-a','-mno-outline-atomics','-fstack-protector-strong','-ffixed-x18','-fsanitize=shadow-call-stack','-fno-pic','-fno-asynchronous-unwind-tables','-O2','-D__KERNEL__','-DMODULE','-D__LINUX_ARM_ARCH__=8','-include','linux/kconfig.h','-include','linux/compiler_types.h','-include','external-display/vendor.h','-Wno-address-of-packed-member','-Wno-gnu-variable-sized-type-not-at-end','-Wno-unknown-warning-option','-Wno-unused-command-line-argument','-Wno-pointer-sign','-Werror=implicit-function-declaration','-ferror-limit=6']
flags += ['-I'+str(out/'vendor-include')]+['-I'+str(x) for x in includes]
def command(pair):
    group,path=pair
    module='usb_typec_manager' if path.parent==mgr.parent else 'msm_drm'
    args=[clang,*flags,'-DKBUILD_MODNAME="'+module+'"','-DKBUILD_BASENAME="'+path.stem+'"','-D__KBUILD_MODNAME=kmod_'+module]
    if group=='B': args+=['-DCONFIG_SEC_DISPLAYPORT=1']
    if path.parent!=mgr.parent:
        args+=['-include',v/'config/gki_waipiodispconf.h','-DBUILD_TIMESTAMP="b4q-offline"']
        for name in ('PBA_BOOTING_DSI1/display_PBA_BOOTING_DSI1','panel_common_conf','B4_S6E36W3_AMB190ZB01/B4_S6E36W3_AMB190ZB01','B4_S6E3FAC_AMF670BS01/B4_S6E3FAC_AMF670BS01'):
            args+=['-include',m/'samsung'/(name+'.h')]
    return args

def build(pair):
    group,path=pair
    result=out/group/path.stem
    args=command(pair)+['-c',path,'-o',result.with_suffix('.o')]
    r=sp.run(args,capture_output=True,text=True)
    result.with_suffix('.log').write_text(r.stderr)
    if r.returncode:
        print(group,path.name,' | '.join(re.findall(r'error: (.*)',r.stderr)[:2])[:210] or r.stderr[-200:])
    return r.returncode==0
def targets():
    for g in ['A','B']:
        manager_objects=sp.check_output(['gmake','-s','-f','external-display/objects.mk','print-manager'],text=True,env={'PATH':os.environ['PATH']}).split()
        assert len(manager_objects)==2
        for name in manager_objects:
            yield g,mgr.parent/Path(name).with_suffix('.c')
        extra=['CONFIG_SEC_DISPLAYPORT=y'] if g=='B' else []
        names=sp.check_output(['gmake','-s','-f','external-display/objects.mk','print-objects',*extra],text=True,env={'PATH':os.environ['PATH']}).split()
        files=[m/Path(n).with_suffix('.c') for n in names]
        assert len(set(p.stem for p in files))==len(files) and len(files)>110
        (out/g/'objects.txt').write_text(''.join(str(p)+'\n' for p in files))
        for p in files:
            yield g,p
if __name__=='__main__':
    tasks=list(targets())
    with ThreadPoolExecutor(6) as pool:
        results=list(pool.map(build,tasks))
    print('ARM64 objects:',sum(results),'/',len(results))
    if not all(results):sys.exit(1)
    for g in ['A','B']:
        for module in ('msm_drm','usb_typec_manager'):
            files=[out/g/(p.stem+'.o') for group,p in tasks if group==g and (p.parent==mgr.parent)==(module=='usb_typec_manager')]
            sp.run(['ld.lld','-r','-o',out/g/(module+'.aggregate.o'),*files],check=True)
            print(g,'linked',len(files),'objects into relocatable',module+'.aggregate.o')
