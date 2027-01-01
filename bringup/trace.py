from pathlib import Path
import re,bisect
out=Path('build/bringup')
def report():
    sym={}
    for line in (out/'symbols.txt').read_text().splitlines():
        if re.match(r'^[0-9a-f]{16} \S ',line):
            a,t,n=line.split(maxsplit=2)
            sym[int(a,16)]=n
    addr=sorted(sym)
    def name(pc):
        if 0x51004000<=pc<0x61004000:pc+=0xfffffff007004000-0x51004000
        if pc<0xfffffff007004000 or pc>addr[-1]:return '-'
        a=addr[bisect.bisect_right(addr,pc)-1]
        return sym[a]+'+'+hex(pc-a)
    log=(out/'xnu.trace').read_text(errors='replace')
    pcs=[int(v,16) for v in re.findall(r'^0x([a-f0-9]+):',log,re.M)]
    stages=[]
    for pc in pcs:
        s=name(pc).split('+')[0]
        if s!='-' and (not stages or stages[-1]!=s): stages.append(s)
    (out/'functions.txt').write_text('\n'.join(stages)+'\n')
    print('Trace end',hex(pcs[-1]),name(pcs[-1]),'translation blocks by symbol',len(stages))
    for line in log.splitlines():
        if line.startswith('...with ELR'): print('Fault near',name(int(line.split()[-1],16)))
        if line.startswith('Taking exception') or line.startswith(('...with ELR','...with ESR','...with FAR')): print(line[:110])
    return stages
if __name__=='__main__':report()
