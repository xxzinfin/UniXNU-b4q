"""Compare genksyms output with the stock exports, without emitting symbol versions for a module build."""
from pathlib import Path
from runpy import run_path
from concurrent.futures import ThreadPoolExecutor
import re, subprocess as sp, os
os.chdir(Path(__file__).resolve().parents[1])
if not __debug__: raise SystemExit('Run without -O')
C=run_path('external-display/compile.py')
d=Path('build/dp/checks')
host=d/'host'
host.mkdir(parents=True,exist_ok=True)
src=Path('sources/b4q-source-check/ack-files/scripts/genksyms')
tool=host/'genksyms'
sp.run(['bison','-d','-o',host/'parse.tab.c',src/'parse.y'],check=True)
sp.run(['flex','-o',host/'lex.lex.c',src/'lex.l'],check=True)
sp.run(['/usr/bin/clang','-DYYDEBUG=1','-I'+str(src),'-I'+str(host),'-O2',host/'lex.lex.c',host/'parse.tab.c',src/'genksyms.c','-o',tool],check=True)
def probe(pair):
    g,p=pair
    module='usb_typec_manager' if p.parent==C['mgr'].parent else 'msm_drm'
    srcbytes=sp.check_output(C['command'](pair)+['-E','-D__GENKSYMS__',p])
    raw=sp.check_output([tool],input=srcbytes).decode()
    return (g,module,p.stem,{name:int(val,16) for name,val in re.findall(r'__crc_([a-zA-Z0-9_]+) = (0x[0-9a-fA-F]+);',raw)})
def stock(m):
    rows=sp.check_output([C['llvm']/'llvm-nm',Path('private/external-display')/(m+'.ko')],text=True)
    return {name:int(num,16) for num,name in re.findall(r'(?m)^([0-9a-f]+) A __crc_([a-zA-Z0-9_]+)$',rows)}
seen={}
owners={}
with ThreadPoolExecutor(5) as pool:
    for g,mod,unit,records in pool.map(probe,list(C['targets']())):
        bucket=seen.setdefault((g,mod),{})
        for name,val in records.items():
            assert bucket.get(name,val)==val,(g,mod,unit,name)
            bucket[name]=val
            owners[g,mod,name]=unit
rows=['group\tmodule\tinterface\ttranslation_unit\tresult']
report=['# B4Q 导出接口版本核对','','使用 Android 5.10.198 的 genksyms，从 A 与 B 组的 C 源码、手机头文件和实验配置独立计算接口版本。以两份原机驱动实际导出的记录为参照。本次仅核对接口，不构建、修改或加载任何手机模块。','','| 组 | 模块 | 原机导出 | 匹配 | 同名版本不同 | 缺少 | 额外 |','|---|---|---:|---:|---:|---:|---:|']
for (g,m),new in sorted(seen.items()):
    orig=stock(m)
    assert orig and new
    eq={n for n,v in new.items() if orig.get(n)==v}
    diff=(orig.keys()&new.keys())-eq
    lost=orig.keys()-new.keys()
    added=new.keys()-orig.keys()
    print(g,m,'stock',len(orig),'match',len(eq),'different',len(diff),'missing',len(lost),'extra',len(added))
    report.append(f'| {g} | {m} | {len(orig)} | {len(eq)} | {len(diff)} | {len(lost)} | {len(added)} |')
    for name in sorted(orig.keys()|new.keys()):
        status='match' if name in eq else 'different' if name in diff else 'missing' if name in lost else 'extra'
        rows.append('\t'.join([g,m,name,owners.get((g,m,name),'-'),status]))
for m in ['msm_drm','usb_typec_manager']:
    a,b=seen['A',m],seen['B',m]
    report+=['',f'{m} 的 A 与 B 组之间有 {len([x for x in a.keys() | b.keys() if a.get(x)!=b.get(x)])} 个导出记录不同。']
report+=['','结果只覆盖模块对外提供的接口。一致也不能代替内核及其他依赖的导入版本校验、CFI、完整 Kbuild、硬件适配或启动验证。','',
'[逐项结果](export-audit.tsv) · [原机接口记录](abi.md)']
(d/'export-audit.tsv').write_text('\n'.join(rows)+'\n')
(d/'exports.md').write_text('\n'.join(report)+'\n')
