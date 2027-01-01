"""Compute versions from Android Common provider definitions, then compare with stock."""
from pathlib import Path
from runpy import run_path
from collections import defaultdict
import re,subprocess as sp
import abi_inventory as ev
C=run_path('external-display/compile.py')
src=Path('sources/b4q-source-check/provider-sources')
out=ev.out
tool=out/'host/genksyms'
files=defaultdict(set)
for row in (src/'providers.tsv').read_text().splitlines():
    n,path=row.split('\t')
    files[path].add(n)
flags=C['flags'][:C['flags'].index('external-display/vendor.h')-1]
flags.remove('-DMODULE')
flags+=['-I'+str(p) for p in C['includes'] if p.is_relative_to(C['hdr'])]
flags+=['-D__ANDROID_COMMON_KERNEL__','-D__GENKSYMS__','-DKBUILD_MODNAME="kernel"','-D__KBUILD_MODNAME=kmod_kernel','-DKBUILD_MODFILE="kernel"']
evidence={}
for path,targets in sorted(files.items()):
    unit=src/path
    proc=sp.run([C['clang'],*flags,'-DKBUILD_BASENAME="'+unit.stem+'"','-E',unit],capture_output=True)
    if proc.returncode: raise RuntimeError((path,proc.stderr.decode()[-650:]))
    r=sp.run([tool],input=proc.stdout,capture_output=True,check=True)
    calcs={s:int(h,16) for s,h in re.findall(r'__crc_([a-zA-Z0-9_]+) = (0x[0-9a-fA-F]+);',r.stdout.decode())}
    control=calcs.keys() & ev.builtins.keys()
    good={n for n in control if calcs[n]==ev.builtins[n]}
    print(path,'controls',len(good),'/',len(control),'missing',targets-calcs.keys(),'diff',targets-good)
    for n in targets:
        evidence[n]=(path,'吻合' if n in good else ('不一致' if n in calcs else '未能核对'),len(good),len(control))
rows=['# 提供方源码与实机接口核对','',
'从 Android Common 5.10.198 源码中定位新增内核接口的实现文件，使用实机 GKI 头文件和 Mac 本机 Clang 做预处理，由同版 genksyms 计算版本值。对照本机 boot 内的版本记录。每个文件也统计其他可核对的导出项，包含目标项本身。','',
'| 新增接口 | 提供方实现 | 目标版本 | 文件中全部可对照导出项的吻合数 |','|---|---|---|---:|']
for n in sorted(ev.b-ev.a):
    if ev.providers[n]!='GKI':continue
    file,state,count,total=evidence.get(n,('未定位','未能核对',0,0))
    rows.append(f'| {n} | {file} | {state} | {count} / {total} |')
rows+=['','其余两项来自三星 Type-C 管理器和 DWC3。管理器可直接核对[导出记录](exports.md)。DWC3 已单独[核对提供方接口](dwc3-core.tsv)。','',
'这项检查不能证明整套厂商源码、模块布局、CFI 和实际硬件可用。','',
'[通用源码提交](https://github.com/samsung-sm8475/android_kernel_samsung_sm8475/commit/f40707abde2eb5cd21cf8848f33aefb7e394ad1a) · [调用方声明对照](declarations.md)']
(out/'provider-check.md').write_text('\n'.join(rows)+'\n')
