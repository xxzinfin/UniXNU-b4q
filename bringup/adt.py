from patch_yudi_adt import parse_adt,serialize_adt
import struct
def adapt(blob,virtual):
    t=parse_adt(blob)
    gic=t.find('/arm-io/intc')
    timer=t.find('/arm-io/timer')
    def get(n,key):
        return next(v for k,_,v in n.properties if k==key)
    handle=get(gic,'phandle')
    assert handle==get(timer,'interrupt-parent') and len(handle)==4 and any(handle)
    gic.set_property('AAPL,phandle',handle)
    gic.set_property('#address-cells',bytes(4))
    if virtual:
        from patch_yudi_adt import AdtNode
        # QEMU TCG advances by instruction count. Budget extra time for the boot CPU.
        assert not t.find('/machine-timeouts')
        t.children.append(AdtNode([('name',0,b'machine-timeouts\0'),('global-scale',0,struct.pack('<I',100))]))
        t.find('/arm-io').set_property('ranges',struct.pack('<QQQ',0,0x8000000,0x2000000))
        gic.set_property('reg',struct.pack('<QQQQ',0,0x10000,0xa0000,0xf60000))
        gic.set_property('redistributor-stride',struct.pack('<Q',0x20000))
        t.find('/psci').set_property('method',b'hvc\0')
        for node in [timer,t.find('/cpus'),*t.find('/cpus').children]:
            for k,_,v in node.properties[:]:
                if k in ('timebase-frequency','clock-frequency') and v==struct.pack('<I',19200000):
                    node.set_property(k,struct.pack('<I',62500000))
    out=serialize_adt(t)
    assert len(out)<16384 and get(parse_adt(out).find('/arm-io/intc'),'AAPL,phandle')==handle
    return out
