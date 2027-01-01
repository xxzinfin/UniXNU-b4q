"""Audit the public B4Q USB controller definition with genksyms. No module built."""
import os, subprocess as sp, re
from pathlib import Path
from runpy import run_path
os.chdir(Path(__file__).resolve().parents[1])
if not __debug__: raise SystemExit('Run without -O')
C=run_path('external-display/compile.py')
d=Path('build/dp/checks')
root=Path('sources/b4q-source-check/b4q-usb')
src=root/'drivers/usb/dwc3/dwc3-msm-core.c'
args=[C['clang'],'-E','-D__GENKSYMS__','-I'+str(root/'include'),'-I'+str(root/'drivers/usb/host'),*C['flags'],'-DKBUILD_MODNAME="dwc3_msm"','-DKBUILD_BASENAME="dwc3_msm_core"','-D__KBUILD_MODNAME=kmod_dwc3_msm',src]
proc=sp.run(args,capture_output=True)
if proc.returncode:raise SystemExit(proc.stderr.decode()[-650:])
sig=sp.check_output([d/'host/genksyms'],input=proc.stdout).decode()
calc={n:int(v,16) for n,v in re.findall(r'__crc_([a-zA-Z0-9_]+) = (0x[0-9a-fA-F]+);',sig)}
rows=sp.check_output([C['llvm']/'llvm-nm','private/external-display/dwc3-msm.ko'],text=True)
stock={n:int(v,16) for v,n in re.findall(r'(?m)^([0-9a-f]+) A __crc_([a-zA-Z0-9_]+)$',rows)}
target='dwc3_msm_set_dp_mode_for_ss'
assert target in stock and target in calc
match={n for n in stock.keys() & calc.keys() if stock[n]==calc[n]}
print('DWC3',target,'matched',target in match,'source',len(calc),'whole module',len(stock),'common',len(stock.keys()&calc.keys()),'match',len(match))
print('differing shared exports',sorted((stock.keys()&calc.keys())-match))
(d/'dwc3-core.tsv').write_text('symbol\tresult\n'+''.join(n+'\t'+('match' if n in match else ('differs' if n in stock else 'extra'))+'\n' for n in sorted(calc)))
