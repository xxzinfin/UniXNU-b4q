"""Generate a b4q early-boot ADT with UniXNU's macOS profile and verify it independently."""
import struct,sys,tomllib,subprocess as sp
from pathlib import Path

root=Path(__file__).resolve().parents[1]
uni=root/'sources/UniXNU-adt'
for line in (root/'phase4/adt-files.lock').read_text().splitlines():
    sha,path=line.split()
    if sp.check_output(['git','hash-object',uni/path],text=True).strip()!=sha:
        raise RuntimeError('Changed UniXNU file: '+path)
sys.path.insert(0,str(uni/'scripts'))
sys.path.insert(0,str(root/'sources/xiaomi-pad6max-macos/scripts'))
from unixnu.devicetree import generate
from patch_yudi_adt import parse_adt

def hardware(base,size):
    # Expose no storage or GPU driver match until those devices are verified.
    s=(root/'phase4/b4q-early.dts.in').read_text()
    nodes=[]
    for i,name in enumerate(['a510']*4+['a710']*3+['x2']):
        nodes.append(f'''        cpu@{i<<8:x} {{
            device_type = "cpu";
            compatible = "arm,cortex-{name}", "qcom,kryo";
            reg = <0 {i<<8:#x}>;
            enable-method = "psci";
            unixnu,cluster-type = "{'E' if i<4 else 'P'}";
        }};''')
    return s.replace('@CPUS@','\n'.join(nodes)).replace('@ADDR@',f'{base:x}').replace(
        '@REG@',f'{base>>32:#x} {base&0xffffffff:#x} {size>>32:#x} {size&0xffffffff:#x}')

def make_adt(out,va,sim=False,packed=False):
    size=0x10000000 if sim else 0xc0000000
    base=(0x50000000 if sim else 0x840000000)+(va%0x2000000)
    prefix='qemu-early' if sim else 'b4q-early'
    dts=out/(prefix+'.dts')
    dts.write_text(hardware(base,size))
    dtb=dts.with_suffix('.dtb')
    sp.run(['dtc','-I','dts','-O','dtb','-o',dtb,dts],check=True)
    cfg=tomllib.loads((uni/'profiles/os/macos-27.3-26C5035r/profile.toml').read_text())
    assert cfg['os']['xnu_version']=='12377.121.6'
    cfg['payload']['dram_size']=size
    cfg['payload']['adt'].update(chip_id='6050',owned_memory_size=size,packed_data_ramdisk=packed)
    # This seed belongs only to the offline fixture. Never use a phone identifier.
    dt=generate(dtb,cfg,unique_chip_id='b4a0000000000001',data=True,trust=True,addon=True,root_policies=True)
    t=parse_adt(dt)
    def props(path):
        return {k:v for k,_,v in t.find(path).properties}
    def get(path,key,fmt):
        return struct.unpack('<'+fmt,props(path)[key])
    assert b'samsung,b4q' in props('/')['compatible'].split(b'\0')
    assert get('/chosen','dram-base','Q')==(base,)
    assert get('/chosen','darwinboot-memory-size','Q')==(size,)
    assert len(props('/chosen')['random-seed'])==256
    assert [get('/cpus/cpu'+str(i),'reg','I')[0] for i in range(8)]==[i<<8 for i in range(8)]
    assert props('/psci')['method']==b'smc\0'
    _,io,_=get('/arm-io','ranges','QQQ')
    gic,sz,red,rs=get('/arm-io/intc','reg','QQQQ')
    assert (io+gic,sz,io+red,rs)==(0x17100000,65536,0x17180000,0x200000)
    assert get('/arm-io/intc','redistributor-stride','Q')==(0x40000,)
    assert get('/arm-io/timer','clock-frequency','I')==(19200000,)
    assert get('/arm-io/timer','interrupts','III')==(1,11,4)
    assert len(dt)<0x4000
    (out/(prefix+'.adt')).write_bytes(dt)
    return dt
