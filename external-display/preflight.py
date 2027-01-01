"""Read-only local review of captured partitions and experimental objects."""
from pathlib import Path
import os,struct,subprocess as sp,hashlib,re,tarfile,zipfile,sys
os.chdir(Path(__file__).resolve().parents[1])
if not __debug__: raise SystemExit('Run without -O')
snap=Path('private/external-display/snapshot-20270102-021415')
dp=Path('build/dp')
llvm=Path('/opt/homebrew/opt/llvm/bin')
def hashfile(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
lines=(snap/'SHA256SUMS').read_text().splitlines()
records={name:sha for sha,name in (line.split() for line in lines)}
assert len(records)==len(lines)==11
for f,h in records.items():
    assert hashfile(snap/f)==h,f
print('PASS: 11 local files match SHA-256 recorded at capture')
restore=Path('private/Odin-restore-b4q')
archive,=restore.glob('*.tar')
assert hashfile(archive)==(restore/'SHA256.txt').read_text().split()[0]
with tarfile.open(archive) as tar:
    assert tar.getnames()==['boot.img']
    assert hashlib.sha256(tar.extractfile('boot.img').read()).hexdigest()==records['boot.raw']
with zipfile.ZipFile('private/Flip4-Odin-RESTORE-ONLY.zip') as z:
    assert z.testzip() is None
    member,=[n for n in z.namelist() if n.endswith(archive.name)]
    assert hashlib.sha256(z.read(member)).hexdigest()==hashfile(archive)
print('PASS: restore-only archive matches boot partition only')
b=(snap/'vendor_boot.raw').read_bytes()
assert struct.unpack_from('<8sII',b)==(b'VNDRBOOT',4,4096)
size=struct.unpack_from('<I',b,24)[0]
buf=sp.check_output(['lz4','-dc'],input=b[4096:4096+size])
def cpio(name):
    return sp.check_output(['/usr/bin/tar','-xOf','-','lib/modules/'+name],input=buf)
def load_info(load,dep):
    names=[Path(x.strip()).name for x in load.decode().splitlines() if x.strip() and not x.startswith('#')]
    deps={Path(n).name:[Path(x).name for x in d.split()] for n,d in (line.split(':',1) for line in dep.decode().splitlines() if ':' in line)}
    visited=set()
    todo=names.copy()
    while todo:
        name=todo.pop()
        if name in visited:continue
        visited.add(name)
        todo.extend(deps.get(name,[]))
    assert len(names)>50 and len(deps)>50
    print('load entries / dependencies / unmatched',len(names),len(visited),len(visited-deps.keys()))
    return names,visited
normal=load_info(cpio('modules.load'),cpio('modules.dep'))
recovery=load_info(cpio('modules.load.recovery'),cpio('modules.dep'))
vendor=load_info((snap/'modules.load').read_bytes(),(snap/'modules.dep').read_bytes())
def status(pair,n):
    names,seen=pair
    return '直接列出' if n in names else ('间接依赖' if n in seen else '未列出')
rows=[]
# GNU note descriptors read from /sys/module/<name>/notes/.note.gnu.build-id on this phone.
live={'msm_drm':'a983e399c6319bbdf04d8fc86fa32df67b52fc97','usb_typec_manager':'753e33dded7350431d0ae9e85c402127b8628a97'}
def elf(p):
    output=sp.check_output([llvm/'llvm-readelf','-SW','-p','.modinfo','-n',p],text=True)
    syms=sp.check_output([llvm/'llvm-nm','--defined-only',p],text=True)
    return output,{'vermagic':'vermagic=' in output,'__versions':' __versions ' in output,'__this_module':' __this_module\n' in syms,'__cfi_check':' __cfi_check\n' in syms}
for name,note in live.items():
    n=name+'.ko'
    assert hashlib.sha256(cpio(n)).hexdigest()==records[n]
    meta,stock=elf(snap/n)
    assert 'Build ID: '+note in meta and all(stock.values())
    _,candidate=elf(dp/'B'/(name+'.aggregate.o'))
    missing=[k for k in stock if not candidate[k]]
    print(n,[status(x,n) for x in (normal,recovery,vendor)],'missing',missing)
    rows.append('| '+n+' | '+' | '.join(status(x,n) for x in (normal,recovery,vendor))+' | '+', '.join(missing)+' |')
report=['# Z Flip4 外接显示刷写前检查','','**暂停刷写。当前 B 组仅有离线链接对象。** 本次未写入手机分区、未重启、未卸载驱动。','',
'本次记录仅适用于启动型号 SM-F721N、引导版本 F721NKSS3FXE5、系统与 vendor 版本 F7210ZCS5FXE5 的这台设备。','',
'## 驱动来源和构建差异','',
'| 模块 | vendor_boot 普通启动 | vendor_boot 恢复清单 | vendor_dlkm | B 组相对原模块缺少的项目 |',
'|---|---|---|---|---|',*rows,'',
'两处模块副本的 SHA-256 一致，均与正在运行的模块 Build ID 相符。表中按加载清单和 modules.dep 静态展开，未追踪启动时的文件打开事件。不能仅凭相同的内容推断实际读取路径。','',
'## 备份范围','',
'已逐项比对 boot、vendor_boot、dtbo、recovery、vbmeta、vbmeta_system、vendor_dlkm、两份驱动和两份加载信息。vendor_dlkm 是当前映射的逻辑分区。没有备份用户数据或整个 super 分区。','',
'现有 Odin 恢复包只含本机当前的 boot.img，已校验 ZIP、tar 和内部镜像。没有实测恢复。该包不含 DP 实验驱动，也不能恢复 vendor_dlkm。','',
'## 继续条件','',
'需要与当前内核匹配的 B4Q 厂商构建环境、模块版本信息、按原有 CFI 和 KMI 配置完成的模块、适用于实际改动分区的部署与恢复方案。未确认前不应修改内外屏共用驱动。','',
'[校验清单](../../'+str(snap)+'/SHA256SUMS) · [备份来源](../../'+str(snap)+'/sources.txt) · [驱动构建报告](summary.md)']
(dp/'preflight.md').write_text('\n'.join(report)+'\n')
print('HOLD: no deployable driver package. No phone access by this check.')
