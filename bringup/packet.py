import struct,sys
from pathlib import Path
sys.path.insert(0,'phase4')
from pack import pack
def extend(payload,k):
    lengths=struct.unpack_from('<6Q',payload,16)
    pos=1088
    parts=[]
    for size in lengths:
        parts.append(payload[pos:pos+size])
        pos+=(size+7)&~7
    assert parts[0]==k and pack(parts)==payload
    b=Path('build/bringup')
    import b4q_profile  # Adds pinned ADT parser imports.
    from adt import adapt
    parts[1]=adapt(parts[1],False)
    assert len(parts[1])<16384
    p=Path('private/bringup')
    meta=b''.join((p/(dev+ext)).read_bytes() for dev in ('sda','sde') for ext in ('.header','.entries'))
    assert len(meta)==24576
    with (b/'scratch.dmg').open('rb') as f:nx=f.read(4096)
    return pack(parts),meta+nx
