"""Audit only. Read module version records, never create Kbuild inputs or load code."""
from pathlib import Path
from collections import defaultdict,Counter
import os, subprocess as sp, hashlib, struct, re, gzip
os.chdir(Path(__file__).resolve().parents[1])
if not __debug__: raise SystemExit('Run without -O')
cap=Path('private/external-display')
snap=cap/'snapshot-20270102-021415'
out=Path('build/dp/checks')
out.mkdir(parents=True,exist_ok=True)
def sections(buf):
    assert buf[:6]==b'\x7fELF\x02\x01' and buf[16:20]==b'\1\0\xb7\0'
    pos=struct.unpack_from('<Q',buf,40)[0]
    stride,n,i=struct.unpack_from('<HHH',buf,58)
    assert stride==64 and 0<i<n and pos+n*stride<=len(buf)
    def data(j):
        start,size=struct.unpack_from('<QQ',buf,pos+j*stride+24)
        assert start+size<=len(buf)
        return buf[start:start+size]
    names=data(i)
    for j in range(n):
        key=struct.unpack_from('<I',buf,pos+j*stride)[0]
        name=names[key:names.index(b'\0',key)].decode()
        if name in ['__versions','.modinfo']:yield name,data(j)
def read_modules(buf):
    off=0
    while off<len(buf) and buf[off:off+6] in [b'070701',b'070702']:
        size=int(buf[off+54:off+62],16)
        n=int(buf[off+94:off+102],16)
        name=buf[off+110:off+109+n].decode()
        start=(off+110+n+3)&~3
        off=(start+size+3)&~3
        if name=='TRAILER!!!':break
        if name.endswith('.ko'):
            assert size and start+size<=len(buf)
            yield Path(name).name,buf[start:start+size]
expected={s.split()[1]:s.split()[0] for s in (snap/'SHA256SUMS').read_text().splitlines()}
v=(snap/'vendor_boot.raw').read_bytes()
assert hashlib.sha256(v).hexdigest()==expected['vendor_boot.raw']
assert struct.unpack_from('<8sII',v)==(b'VNDRBOOT',4,4096)
data=sp.check_output(['lz4','-dc'],input=v[4096:4096+struct.unpack_from('<I',v,24)[0]])
mods=dict(read_modules(data))
assert len(mods)==442,len(mods)
for name in ('msm_drm.ko','usb_typec_manager.ko'):
    assert hashlib.sha256(mods[name]).hexdigest()==expected[name]
del data,v
versions=defaultdict(lambda:defaultdict(set))
magic=Counter()
for name,elf in mods.items():
    sec=dict(sections(elf))
    m=next(x for x in sec['.modinfo'].split(b'\0') if x.startswith(b'vermagic='))
    magic[m.decode()]+=1
    for crc,s in struct.iter_unpack('<Q56s',sec['__versions']):
        symbol=s.split(b'\0',1)[0].decode()
        assert 0<=crc<=0xffffffff and symbol
        versions[symbol][crc].add(name)
print('stock',len(mods),'vermagic counts',magic)
conflicts={s for s in versions if len(versions[s])>1}
print('unique interfaces',len(versions),'conflicting records',len(conflicts))
assert len(magic)==1 and not conflicts
def imports(group,module):
    p=Path('build/dp')/group/(module+'.aggregate.o')
    rows=sp.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','-u',p],text=True)
    return {l.split()[-1] for l in rows.splitlines() if l.split()[0]=='U'}-{'__this_module'}
a,b=[imports(g,'msm_drm') for g in 'AB']
c=imports('B','usb_typec_manager')
providers={s.split()[0]:s.partition(' ')[2].strip(' []') or 'GKI' for s in (cap/'exports.txt').read_text().splitlines()}
summary=[]
for title,refs in [('msm_drm',b),('usb_typec_manager',c),('new',b-a),('total',b|c)]:
    missing=sorted(refs-versions.keys())
    summary.append((title,len(refs),len(refs)-len(missing),missing))
    print(title,len(refs),'without stock import records:',missing[:30])
rows=['symbol\tprovider\tgroup\tstock_consumers\tsample']
for symbol in sorted(b|c):
    consumers=sorted(next(iter(versions.get(symbol,{}).values()),set()))
    rows.append('\t'.join([symbol,providers[symbol],'DP-added' if symbol in b-a else 'shared-or-manager',str(len(consumers)),','.join(consumers[:2])]))
(out/'abi-evidence.tsv').write_text('\n'.join(rows)+'\n')
report=['# Flip4 驱动接口来源核对','',
'样本来自本机 vendor_boot 的 442 个原有模块，逐一读取 ELF 中的 __versions。两份目标模块的 SHA-256 已与 vendor_dlkm 备份核对。所有样本的 vermagic 一致，共发现 %d 个不同的接口名，同名版本记录冲突数为 %d。'%(len(versions),len(conflicts)),'',
'| B 组范围 | 引用名 | 有原机版本记录 | 样本中缺少记录的接口 |','|---|---:|---:|---|']
for name,total,found,missing in summary:
    report.append('| %s | %s | %s | %s |'%(name,total,found,', '.join(missing) or '无'))
report+=['','去除 __this_module，按外部强引用去重。接口名有版本记录，仅表示原有消费者可供对照。B 组是部分链接对象，本身没有完整的 __versions，不能据此断言 ABI 通过。没有把原有模块的记录写入实验驱动。','',
'| 新增接口 | 提供方 | 原机样本中引用它的模块数 |','|---|---|---:|']
for symbol in sorted(b-a):
    report.append('| %s | %s | %d |'%(symbol,providers[symbol],len(next(iter(versions.get(symbol,{}).values()),set()))))
report.append('\n[从内核和提供方补查其余 5 个接口](providers.md) · [全部引用及样本](abi-evidence.tsv)')
(out/'abi.md').write_text('\n'.join(report)+'\n')

from interface_sources import kernel_records,provider_records
builtins,overlap=kernel_records(snap,expected,providers,versions)
refs=b|c
exported=provider_records(mods,providers,refs,versions)
sources={}
for sym in sorted(refs):
    if sym in builtins:sources[sym]=('boot',builtins[sym])
    elif sym in exported:sources[sym]=(('dwc3-msm' if providers[sym]=='dwc3_msm' else providers[sym])+'.ko',exported[sym])
    elif sym in versions:sources[sym]=('consumer only',next(iter(versions[sym])))
    if sym in versions and sym in sources:assert sources[sym][1] in versions[sym]
print('records by source',Counter(x[0].endswith('.ko') and 'module' or x[0] for x in sources.values()))
print('without reference',sorted(refs-sources.keys()))
print('new evidence',[(s,sources.get(s,('?',))[0]) for s in sorted((b-a)-versions.keys())])
head=['# 原机接口版本记录的第二次核对','',
      '先从 442 个原机模块读取消费者记录，再读取同一台设备备份的 boot 中的内核导出版本表，以及提供方模块的版本记录。全程离线，未制作替代版本表或改写手机。','',
      f'原机内核导出的 {len(builtins)} 个名字与采集清单一致。其中 {overlap} 个也出现在原机模块的导入表里，这些接口的版本全部一致。','',
      '| 范围 | 接口数 | 原机消费者有记录 | 另有提供方记录或两者都有 | 至少有一个来源 |',
      '|---|---:|---:|---:|---:|']
for key,group in [('B 组全部',refs),('B 组新增',b-a)]:
    head.append(f'| {key} | {len(group)} | {len(group & versions.keys())} | {len(group & (builtins.keys()|exported.keys()))} | {len(group & sources.keys())} |')
head+=['','## 上一步缺少的五个接口','','| 接口 | 版本记录来源 |','|---|---|']
for sym in sorted(refs-versions.keys()):
    head.append(f'| {sym} | {sources.get(sym,("未找到",))[0]} |')
head+=['','原机记录用于对照。只有在同一套真实构建配置下生成候选模块，才能检查其导入表、CFI 及实际兼容性。此处没有将原机记录写入候选模块。','',
      '[第一轮样本核对](abi.md) · [导出版本对照](exports.md)']
(out/'providers.md').write_text('\n'.join(head)+'\n')
