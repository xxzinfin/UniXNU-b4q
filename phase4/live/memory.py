"""Validate the current Android reservation map. Never assign hardware ownership."""
import re,sys,struct,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'sources/UniXNU-core/scripts'))
from unixnu.devicetree import read_fdt,number
M=1<<20
window=(0x841004000,0x901004000)
guard=(0x902000000,0x980000000)
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def spans(blob):
    return [(lo,lo+n) for lo,n in struct.iter_unpack('>QQ',blob)]
def covers(big,small): return big[0]<=small[0]<small[1]<=big[1]
def overlap(a,b): return a[0]<b[1] and b[0]<a[1]
def check(raw,debug,iomem):
    t=read_fdt(raw)
    nodes={n.name:n for n in t.children}
    pools={n.name:n for n in nodes['reserved-memory'].children if n.enabled()}
    require(t.strings('model')==['Samsung B4Q PROJECT (board-id,10)'],'wrong model')
    mem=spans(nodes['memory'].properties['reg'])
    require(any(covers(b,(window[0],guard[1])) for b in mem),'DDR bank changed')
    reserved=[(int(a,16),int(b,16)+1) for a,b in re.findall(r'\d+: 0x([0-9a-f]+)\.\.0x([0-9a-f]+)',debug)]
    linux=[(int(a,16),int(b,16)+1) for a,b in re.findall(r'([0-9a-f]+)-([0-9a-f]+) : reserved',iomem)]
    require(reserved and linux and all(a<b for a,b in reserved+linux),'missing or damaged memory tables')
    cma={}
    for name,p,count in re.findall(r'^CMA cma-(\S+) (\d+) (\d+)$',debug,re.M):
        s=int(p)<<12
        cma[name]=(s,s+(int(count)<<12))
    require(len(cma)==14 and sum(b-a for a,b in cma.values())==476*M,'incomplete CMA list')
    for a in [*cma.values(),*reserved,*linux]:
        require(not overlap(window,a),'candidate overlaps active reservation')
    for n in pools.values():
        for a in spans(n.properties.get('reg',b'')):
            require(not overlap(window,a),'candidate overlaps '+n.name)
    for label,node,start in [('demura_heap','demura_heap_region',0x94a800000),('va_md_mem_r','va_md_mem_region',0x94d000000)]:
        r=cma[label]
        require(r==(start,start+number(pools[node].cells('size'))) and any(covers(b,r) for b in reserved),'CMA placement changed')
    n=pools['rbin']
    size=number(n.cells('size'))
    align=number(n.cells('alignment'))
    require((size,align,number(n.cells('expand_size')))==(800*M,32*M,1024*M),'unexpected rbin layout')
    # Conditional inference only. If the active contiguous rbin is inside retained
    # memblock reservations and outside CMA, determine all possible positions.
    candidates=set()
    for a,b in reserved:
        for lo,hi in spans(n.properties['alloc-ranges']):
            for start in range((max(lo,a)+align-1)&-align,min(hi,b)-size+1,align):
                r=start,start+size
                if any(covers(m,r) for m in mem) and not any(overlap(r,c) for c in cma.values()):
                    candidates.add(r)
    require(len(candidates)==1 and all(covers(guard,r) for r in candidates),'rbin placement not unique or out of guard')
    require(any(covers(b,next(iter(candidates))) for b in linux),'rbin candidate absent from iomem')
    return dict(memblock_ranges=len(reserved),cma_pools=len(cma),demura=hex(cma['demura_heap'][0]),
        va_md=hex(cma['va_md_mem_r'][0]),inferred_rbin=hex(next(iter(candidates))[0]),
        excluded_tail=list(map(hex,guard)),window=list(map(hex,window)),physical_ownership_verified=False)
if __name__=='__main__':
    folder=ROOT/'private/4f-live'
    raw=(ROOT/'private/4ef/live.raw').read_bytes()
    d=(folder/'debug.txt').read_text()
    i=(folder/'iomem.txt').read_text()
    result=check(raw,d,i)
    for bad in [d+'\n 43: 0x0000000841004000..0x0000000841007fff\n',d.replace('9742336','9742335'),'',d.replace('097fffffff','097ffffffe')]:
        try: check(raw,bad,i)
        except RuntimeError: continue
        raise RuntimeError('accepted changed reservation')
    print(json.dumps(result,indent=2))
    print('PASS current Android reservations, four negative controls')
