"""Compare *version records only* from this device. Do not generate or alter any modversions."""
import struct,hashlib,re,subprocess as sp
from pathlib import Path

def gki_names(kernel,expected):
    # ARM64 kernel_symbol is three PREL32 fields. Only inspect the exported
    # name field. Accept exactly one full table matching live __ksymtab names.
    i=kernel.index(b'\x00drm_mode_destroy\x00')+1
    def name_at(pos):
        if not (0<=pos<len(kernel)-12):return None
        start=pos+4+struct.unpack_from('<i',kernel,pos+4)[0]
        if not (0<start<len(kernel)):return None
        end=kernel.find(b'\x00',start,start+256)
        return kernel[start:end] if end!=-1 and kernel[start:end] in expected else None
    found=[]
    for n,(value,) in enumerate(struct.iter_unpack('<i',kernel)):
        if n*4+value!=i:continue
        first=n*4-4
        while name_at(first-12):first-=12
        names=[]
        p=first
        while name_at(p):
            names.append(name_at(p))
            p+=12
        if len(names)==len(expected) and set(names)==expected:
            found.append((names,p))
    assert len(found)==1,('unexpected export table layout',len(found))
    return found[0]

def kernel_records(snap,expected,providers,versions):
    image=(snap/'boot.raw').read_bytes()
    assert hashlib.sha256(image).hexdigest()==expected['boot.raw']
    size=struct.unpack_from('<I',image,8)[0]
    kernel=image[4096:4096+size]
    assert kernel[56:60]==b'ARMd'
    names,pos=gki_names(kernel,{n.encode() for n,v in providers.items() if v=='GKI'})
    # Same ordering in __ksymtab and __kcrctab in this device's vmlinux.lds.h.
    records={name.decode():x for name,x in zip(names,struct.unpack_from('<%dI'%len(names),kernel,pos))}
    overlap=records.keys() & versions.keys()
    assert len(overlap)>2000,len(overlap)
    conflicts={s for s in overlap if records[s] not in versions[s]}
    assert not conflicts,len(conflicts)
    return records,len(overlap)

def module_records(data,needed):
    sections=struct.unpack_from('<Q',data,40)[0]
    stride,n=struct.unpack_from('<HH',data,58)
    assert stride==64 and sections+n*stride<=len(data)
    def section(index):
        return struct.unpack_from('<IIQQQQIIQQ',data,sections+index*stride)
    result={}
    for index in range(n):
        sec=section(index)
        if sec[1]!=2:continue
        strings=section(sec[6])
        assert sec[-1]==24
        for off in range(sec[4],sec[4]+sec[5],24):
            name,info,_,shndx,value,_=struct.unpack_from('<IBBHQQ',data,off)
            if shndx!=0xfff1:continue  # SHN_ABS
            start=strings[4]+name
            if data[start:start+6]!=b'__crc_':continue
            symbol=data[start+6:data.index(b'\0',start+6)].decode()
            if symbol in needed:
                assert value<=0xffffffff
                result[symbol]=value
    return result

def provider_records(mods,providers,refs,versions):
    result={}
    for name,elf in mods.items():
        ident=name[:-3].replace('-','_')
        for symbol,version in module_records(elf,refs).items():
            if providers[symbol]!=ident:continue
            if symbol in versions:assert version in versions[symbol],symbol
            result[symbol]=version
    return result
