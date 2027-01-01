"""Offline adapter for a directory of UniXNU payloads. No disk image creation."""
import argparse
from pathlib import Path
import struct

ARGS=b"-v keepsyms=1 cpus=1 use_contiguous_hint=0"
FILES=('kernel.macho','kernel.macho.adt','scratch-data.img','kernel.macho.trustcache',
       'kernel.macho.gpuaddon','kernel.macho.vroot')
MAX_MIB=(256,16,256,16,64,128)

def pack(parts,cmd=ARGS):
    if len(parts)!=6 or len(cmd)>1023 or b'\0' in cmd:
        raise ValueError('Bad component count or command line')
    if any(len(p)>m*1024*1024 for p,m in zip(parts,MAX_MIB)):
        raise ValueError('Component too large')
    lengths=list(map(len,parts))
    total=1088+sum((n+7)&~7 for n in lengths)
    return struct.pack('<8s7Q1024s',b'B4QMAC01',total,*lengths,cmd)+b''.join(
        p+bytes(-len(p)%8) for p in parts)

def from_stage(directory):
    parts=[]
    for i,(name,limit) in enumerate(zip(FILES,MAX_MIB)):
        path=directory/name
        if i in (2,4) and not path.exists():
            parts.append(b'')
            continue
        if not path.is_file() or not 0<path.stat().st_size<=limit<<20:
            raise ValueError('Missing or invalid '+name)
        parts.append(path.read_bytes())
    return pack(parts)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('payloads',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    result=from_stage(args.payloads)
    with args.output.open('xb') as f: f.write(result)
