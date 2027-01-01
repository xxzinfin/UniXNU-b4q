from pathlib import Path
import re,hashlib,subprocess as sp,ctypes as c,struct,zlib,sys
sys.path.insert(0,'sources/UniXNU-adt/scripts')
from unixnu.devicetree import read_fdt
root=Path('private/bringup')
out=Path('build/bringup')
text='\n'.join((root/file).read_text() for file in ['hardware.txt','devices.txt','blocks.txt'])
def get(pattern):return re.search(pattern,text,re.M)[1]
sp.run(['/usr/bin/clang','-O2','-Wall','-Wextra','-Werror','-dynamiclib','bringup/blocks.c','-o',out/'blocks.dylib'],check=True)
lib=c.CDLL(str(out/'blocks.dylib'))
u=c.c_uint64
lib.b4q_partition.argtypes=[c.c_void_p,c.c_size_t,u,c.c_uint,c.c_char_p,c.POINTER(u),c.POINTER(u)]
lib.b4q_nx.argtypes=[c.c_void_p,c.c_size_t,u]
tree=read_fdt(Path('private/4ef/live.raw').read_bytes())
nodes={v.name:v for v in tree.walk()}
assert nodes['ufshc@1d84000'].enabled()
for dev,parts in [('sda',{22:'vbmeta_system',25:'boot',26:'recovery',27:'vendor_boot',36:'dtbo'}),('sde',{20:'vbmeta'})]:
    raw=(root/(dev+'.header')).read_bytes()+(root/(dev+'.entries')).read_bytes()
    sectors=int(get('^/sys/block/'+dev+r' 4096 (\d+)$'))
    assert sectors%8==0
    def lookup(data,number,label):
        a,b=u(),u()
        if lib.b4q_partition(data,len(data),sectors//8,number,label.encode(),c.byref(a),c.byref(b)):
            return a.value*8,b.value*8
    for num,label in parts.items():
        node=dev+str(num)
        assert get(r'\b'+label+r' -> /dev/block/(sd\w\d+)$')==node
        pair=lookup(raw,num,label)
        path='/sys/block/'+dev+'/'+node
        if num==22:sysfs=tuple(int(get(path+'/'+k+r' (\d+)')) for k in ('start','size'))
        else:sysfs=tuple(map(int,get(path+r' (\d+ \d+)$').split()))
        assert pair==sysfs,(label,pair,sysfs)
        d=Path('private')/('4ef' if label in ('boot','vendor_boot','dtbo') else '4f-live')
        img=d/(label+'.raw')
        assert img.stat().st_size==pair[1]*512
        hashes={n:h for h,n in [l.split() for l in (d/'SHA256SUMS').read_text().splitlines()]}
        with img.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==hashes[img.name]
        assert not lookup(raw,num,'wrong') and not lookup(raw[:4097],num,label)
        print('PASS GPT + sysfs + backup',node,label,img.stat().st_size)
    for i in (16,4100):
        bad=bytearray(raw);bad[i]^=1
        assert not lookup(bytes(bad),num,label)
    # Two overlapping valid entries, recomputing both CRCs.
    bad=bytearray(raw);bad[4096:4224]=bad[4096+128*(num-1):4096+128*num]
    struct.pack_into('<I',bad,88,zlib.crc32(bad[4096:4096+128*struct.unpack_from('<I',raw,80)[0]]))
    bad[16:20]=bytes(4)
    struct.pack_into('<I',bad,16,zlib.crc32(bad[:92]))
    assert not lookup(bytes(bad),num,label)
img=out/'scratch.dmg'
if not img.exists():
    sp.run(['hdiutil','create','-size','128m','-fs','APFS','-volname','B4Q-Scratch','-layout','NONE',img],check=True)
size=img.stat().st_size
with img.open('rb') as f:p=f.read(4096)
assert lib.b4q_nx(p,len(p),size) and not lib.b4q_nx(p,4095,size)
assert not lib.b4q_nx(p[:-1]+bytes([p[-1]^1]),4096,size) and not lib.b4q_nx(p,len(p),size+4096)
print('PASS APFS scratch NXSB, Fletcher64, size and corruption checks')
