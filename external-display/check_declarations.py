"""Compare local declaration fingerprints, never link or inject module metadata."""
from pathlib import Path
import os,re,subprocess as sp
from runpy import run_path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import abi_inventory as evidence
C=run_path('external-display/compile.py')
d=Path('build/dp/checks')
genksyms=d/'host/genksyms'
new=evidence.b-evidence.a
assert len(new)==19
def inspect(pair):
    group,p=pair
    obj=C['out']/group/(p.stem+'.o')
    rows=sp.check_output([C['llvm']/'llvm-nm','-u',obj],text=True)
    used=new & {line.split()[1] for line in rows.splitlines() if line.split()[0]=='U'}
    if not used:return {}
    # Evaluate the local view of each declaration without changing C sources.
    # Pointer targets can be opaque at this point, unlike in the provider's TU.
    cpp=sp.check_output(C['command'](pair)+['-E','-D__GENKSYMS__',p])
    prompt=cpp+b'\n'+b''.join(b'__GENKSYMS_EXPORT_SYMBOL('+x.encode()+b');\n' for x in sorted(used))
    result=sp.run([genksyms],input=prompt,capture_output=True)
    if result.returncode:raise RuntimeError((p,result.stderr[-300:]))
    calculated={name:int(h,16) for name,h in re.findall(rb'__crc_([a-zA-Z0-9_]+) = (0x[0-9a-fA-F]+);',result.stdout)}
    return {n:('not resolved' if n.encode() not in calculated else
               'match' if calculated[n.encode()]==evidence.sources[n][1] else 'differs') for n in used}
data=defaultdict(dict)
pairs=[pair for pair in C['targets']() if pair[0]=='B' and pair[1].parent!=C['mgr'].parent]
with ThreadPoolExecutor(max_workers=4) as pool:
    for pair,result in zip(pairs,pool.map(inspect,pairs)):
        for n,status in result.items():data[n][pair[1].name]=status
assert set(data)==new
lines=['# B 组新增接口的声明检查','',
'逐一读取实际引用这 19 个接口的 C 文件，在预处理结果的内存副本中用 genksyms 计算声明指纹，并与本机提供方模块或内核的记录比较。没有改变文件或把版本值写入实验模块。','',
'调用方看到的结构体定义、条件编译和声明范围可能与提供方不同。差异是排查线索，单凭这一步不能判定某个接口兼容或不兼容。最终应由匹配的提供方源码与 Kbuild 验证。','',
'| 接口 | 与原机记录一致的引用文件数 | 需要复核的源文件 |','|---|---:|---|']
for n,results in sorted(data.items()):
    count=sum(v=='match' for v in results.values())
    different=[key+' ('+val+')' for key,val in results.items() if val!='match']
    print(n,count,'/',len(results),', '.join(different))
    lines.append(f'| {n} | {count} / {len(results)} | {", ".join(different) or "—"} |')
lines+=['', '[原机记录来源](providers.md) · [实验模块对外导出](exports.md)']
(d/'declarations.md').write_text('\n'.join(lines)+'\n')
