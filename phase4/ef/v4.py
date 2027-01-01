"""Android boot v4 fixtures. No device access, boot signature, AVB footer or flash tool."""
from struct import unpack_from,pack
import subprocess as sp

def align(n): return (n+4095)&~4095

def unpack(b):
    if len(b)<4096 or b[:8]!=b'ANDROID!' or unpack_from('<I',b,40)!=(4,):
        raise ValueError('expected Android boot v4')
    kernel,ramdisk,_,hdr=unpack_from('<4I',b,8)
    sig,=unpack_from('<I',b,1580)
    off=4096+align(kernel)
    if hdr!=1584 or not kernel or not ramdisk or off+align(ramdisk)+align(sig)>len(b):
        raise ValueError('invalid boot section lengths')
    return b[4096:4096+kernel],b[off:off+ramdisk]

def boot_image(k,r):
    if k[56:60]!=b'ARMd' or 4096+align(len(k))+align(len(r))>96<<20:
        raise ValueError('kernel format or partition size')
    h=pack('<8s4I16xI',b'ANDROID!',len(k),len(r),0,1584,4)
    return h.ljust(4096,b'\0')+k.ljust(align(len(k)),b'\0')+r.ljust(align(len(r)),b'\0')

def wrap(vendor,generic):
    cfg=b'b4q.offline = 1\n'
    return vendor+generic+cfg+pack('<II12s',len(cfg),sum(cfg),b'#BOOTCONFIG\n')

def inspect(d):
    sp.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=d,check=True)
    k,r=unpack((d/'boot.raw').read_bytes())
    assert k[56:60]==b'ARMd'
    v=(d/'vendor_boot.raw').read_bytes()
    assert unpack_from('<8sII',v)==(b'VNDRBOOT',4,4096)
    n,=unpack_from('<I',v,24)
    h,size,_,table,count,entry,config=unpack_from('<IIQIIII',v,2096)
    assert h==2128 and n==21529929 and count==1 and entry==table==108
    start=4096+align(n)
    end=start+size
    assert start+align(size)+align(table)+align(config)<=len(v)
    assert unpack_from('<III',v,start+align(size))==(n,0,1)
    trees=0
    while start<end:
        magic,length=unpack_from('>II',v,start)
        assert magic==0xd00dfeed and 40<=length<=end-start
        start+=length
        trees+=1
    b=(d/'dtbo.raw').read_bytes()
    magic,total,h,e,c,off,page,version=unpack_from('>8I',b)
    assert magic==0xd7b7ab1e and 32==h==e==off and off+c*e<=total<=len(b)
    for i in range(c):
        size,pos=unpack_from('>II',b,off+i*e)
        assert pos>=off+c*e and 40<=size<=total-pos and unpack_from('>II',b,pos)==(0xd00dfeed,size)
    print(f'PASS boot v4 kernel={len(k)} ramdisk={len(r)} vendor={n} DTBs={trees} overlays={c}')
    return n
