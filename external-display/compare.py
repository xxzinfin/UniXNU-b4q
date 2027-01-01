"""Offline object comparison, not an ABI check."""
from pathlib import Path
import os, subprocess as sp, hashlib, gzip
os.chdir(Path(__file__).resolve().parents[1])
if not __debug__: raise SystemExit('Run without -O')
out=Path('build/dp')
cap=Path('private/external-display')
llvm=Path('/opt/homebrew/opt/llvm/bin')
def run(*args):
    return sp.check_output(args,text=True).strip()
exports={s.split()[0]:s.partition(' ')[2].strip() or 'vmlinux' for s in (cap/'exports.txt').read_text().splitlines()}
release=(cap/'connector-tree.txt').read_text().splitlines()[0]
assert release in (out/'headers/include/generated/utsrelease.h').read_text()
config=gzip.decompress((cap/'config.gz').read_bytes()).decode()
assert all('CONFIG_'+x+'=y' in config for x in ('MODVERSIONS','CFI_CLANG','LTO_CLANG','SHADOW_CALL_STACK'))
report=['# Z Flip4 外接显示驱动对照构建','',
'本次只做离线编译、可重定位链接和静态检查。没有生成可安装的内核模块。','',
f'手机内核为 {release}。设备树的第七个显示接口为 DP，句柄为 0x507。平台驱动已绑定。原装 msm_pdev_probe 匹配到 DP 节点时跳过组件匹配，采样时未出现 DRM DP 接口。详见[实机依据](../../external-display/README.md)。','',
'## 对照结果','',
'两组都包含相同的日志补丁和兼容修改。只有 B 组打开 CONFIG_SEC_DISPLAYPORT。','',
'| 组别 | 驱动 | 编译单元 | 外部强引用 | 真机导出表缺项 | 编译警告 |',
'|---|---|---:|---:|---|---:|']
hashes=[]
imports={}
panels={'B4_S6E36W3_AMB190ZB01_panel','B4_S6E3FAC_AMF670BS01_panel'}
for g in 'AB':
    folder=out/g
    names={Path(p).stem for p in (folder/'objects.txt').read_text().splitlines()}
    assert panels <= names and len(names)==(149 if g=='A' else 153)
    assert {n for n in names if n.startswith('secdp_')}==({'secdp_logger','secdp_unit_test','secdp_bigdata','secdp_sysfs'} if g=='B' else set())
    for module,units in [('msm_drm',names),('usb_typec_manager',{'usb_typec_manager_notifier','usb_typec_manager_hwparam'})]:
        obj=folder/(module+'.aggregate.o')
        raw=obj.read_bytes()
        assert raw[:6]==b'\x7fELF\x02\x01' and raw[16:20]==b'\x01\x00\xb7\x00'
        hashes.append(hashlib.sha256(raw).hexdigest()+'  '+str(obj))
        syms=[r.split() for r in run(llvm/'llvm-nm',obj).splitlines() if r.strip()]
        strong={r[-1] for r in syms if r[-2]=='U'}
        assert all(r[-1].startswith('__crc_') for r in syms if r[-2]=='w')
        defined={r[-1] for r in syms if len(r)>2}
        imports[g,module]=strong
        missing=strong-exports.keys()
        assert missing<={'__this_module'},missing
        if module=='msm_drm':
            assert (b'disabled displayport!' in raw)==(g=='A')
            assert ('secdp_pdic_noti_cb' in defined)==(g=='B')
            assert ('manager_notifier_register' in strong)==(g=='B')
            assert ('altmode_register_client' in strong)==(g=='A')
            for tag in ('match index','bind rc','probe component','kms detected','kms connector','aux switch','aux tx_error','aux rx'):
                assert ('B4QDP '+tag).encode() in raw,tag
            assert (b'B4QDP glink pin' in raw)==(g=='A')
            for tag in ('pdic register','pdic link','pdic hpd'):
                assert (('B4QDP '+tag).encode() in raw)==(g=='B')
        else:
            assert '__ksymtab_manager_notifier_register' in defined and b'B4QDP manager' in raw
            assert (b'usb_host: no support DP' in raw)==(g=='A')
            assert (b'usb_host: support DP' in raw)==(g=='B')
        logs={n:(folder/(n+'.log')).read_text() for n in units}
        warnings=sum(x.count(': warning:') for x in logs.values())
        for name,log in logs.items():
            if name.startswith(('dp_','secdp_','usb_typec_manager')) or name in ('msm_drv','sde_kms'):
                assert ': warning:' not in log,name
        report.append(f'| {g} | {module} | {len(units)} | {len(strong)} | {", ".join(sorted(missing)) or "无"} | {warnings} |')
(out/'objects.sha256').write_text('\n'.join(hashes)+'\n')
added=imports['B','msm_drm']-imports['A','msm_drm']
assert not added-exports.keys()
assert exports['manager_notifier_register']=='[usb_typec_manager]'
assert exports['dwc3_msm_set_dp_mode_for_ss']=='[dwc3_msm]'
assert imports['A','usb_typec_manager']==imports['B','usb_typec_manager']
report+=['','A 组保留跳过 DP 的分支，使用通用 Alt Mode。B 组去掉该分支，增加三星 PDIC 回调。两组均包含内屏及小外屏，13 处日志按实际分支分别核对。','',
'## 接口核对','',f'B 组显示驱动新增 {len(added)} 个外部强引用，均在真机导出表中找到。Type-C 管理器的外部强引用集合没有变化。','',
'| B 组新增接口 | 真机提供方 |','|---|---|']
report.extend('| '+n+' | '+exports[n].strip('[]')+' |' for n in sorted(added))
report+=['','## 限制','',
'__this_module 由完整模块构建生成。弱引用 __crc_* 未计入表中。导出名称匹配不能证明 CRC、KMI 或签名兼容。两组 DP、Type-C、msm_drv 和 sde_kms 编译日志未出现警告。其他显示代码仍有警告，主要涉及格式字符串，详见各组的 .log 文件。','',
'本次使用 '+run(llvm/'clang','--version').splitlines()[0]+' 和真机导出的 GKI 头文件。参考厂商内核为 5.10.274，真机编译器为 Android Clang 12.0.5。实验补充了厂商宏和 DDR 属性读取函数，没有复现完整的 LTO、CFI、modpost 和签名。不能加载或刷入。','',
'真机仍需验证 DRM 注册、AUX 读取 DPCD 和 EDID、链路训练及显示器画面。','',
'[构建日志](build.log) · [四个链接产物的 SHA-256](objects.sha256) · [复跑脚本](../../外接显示驱动构建.command)']
(out/'summary.md').write_text('\n'.join(report)+'\n')
print('PASS A/B comparison, 13 trace sites, both panels,',len(added),'new imports found. Offline only.')
