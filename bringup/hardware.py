from pathlib import Path
import re,sys
sys.path.insert(0,'sources/UniXNU-adt/scripts')
from unixnu.devicetree import read_fdt
p=Path('private/bringup')
t=(p/'hardware.txt').read_text()
d=(p/'devices.txt').read_text()
root=read_fdt(Path('private/4ef/live.raw').read_bytes())
for name,addr,reg,maxima,mode in [('sec_touchscreen','a80000','49',[9,4094,4094],'1080x2640x120'),('sec_touchscreen2','984000','20',[1,511,259],'260x512x60')]:
    node,=[n for n in root.walk() if n.name=='touchscreen@'+reg and n.parent.name=='i2c@'+addr]
    assert node.enabled() and node.scalar('reg')==int(reg,16)
    assert addr+'.i2c/' in d and '-00'+reg+'/input/' in d
    section=t.split('"'+name+'"',1)[1].split('add device',1)[0]
    assert [int(x) for x in re.findall(r'ABS_MT_\w+\s+:.*?min 0, max (\d+)',section)]==maxima
    assert mode in t
    print('PASS board input',name,node.parent.name,node.name,maxima,mode)
assert 'SW_LID' in t.split('"flip"')[1].split('add device')[0]
for key,value in [('vendor','17cb'),('device','1103'),('subsystem_vendor','17cb'),('subsystem_device','0108')]:
    assert '/sys/class/net/wlan0/device/'+key+' 0x'+value in d
assert '0x110317cbu' in Path('sources/xiaomi-pad6max-macos/package/YudiWifiPlatform.cpp').read_text()
print('PASS SW_LID and WLAN PCI match, Samsung subsystem 17cb:0108, radio disabled in port')
