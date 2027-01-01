"""Run a transient Android shell diagnostic on this b4q. No partition writes."""
from pathlib import Path
import sys,base64,hashlib,re,struct,subprocess as sp,os
from memory import ROOT,require,check
os.chdir(ROOT)
os.umask(0o077)
adb=['/opt/homebrew/bin/adb','-d']
def run(*args,**kwargs):
    return sp.run(adb+list(args),capture_output=True,timeout=60,check=True,**kwargs).stdout
def shell(cmd):
    return run('shell','-T',cmd).decode().strip()
require(shell('getprop ro.product.device')=='b4q','unexpected device')
require(shell('getprop ro.bootloader')=='F721NKSS3FXE5','unexpected bootloader')
require(shell('id -u')=='2000','shell must not be root')
raw=base64.b64decode(shell("su -c 'base64 /sys/firmware/fdt'"))
require(raw==Path('private/4ef/live.raw').read_bytes(),'FDT changed, refresh reservations first')
d=Path('private/4f-live')
iomem=shell("""su -c 'grep -Ei "System RAM|reserved|Kernel code|Kernel data" /proc/iomem'""")
require(iomem==(d/'iomem.txt').read_text().split('allocated_pages')[0].strip(),'boot memory map changed')
print(check(raw,(d/'debug.txt').read_text(),iomem))
elf=Path('build/live/b4q-check')
payload=Path('build/4ef/embed.dat').read_bytes()
k=Path('build/4ef/kernel/mach.development.bcm2837').read_bytes()
require(payload[:8]==b'B4QMAC01' and payload[1088:1088+len(k)]==k,'payload changed')
require(Path('build/4ef/b4q-plan-embedded.bin').read_bytes().endswith(payload),'loader changed')
tail=b''
if sys.argv[1:]==['--bringup']:
    sys.path.insert(0,str(ROOT/'bringup'))
    from packet import extend
    payload,tail=extend(payload,k)
    elf=Path('build/bringup/live/b4q-check')
elif sys.argv[1:]:
    raise SystemExit('Unknown option')
digest=hashlib.sha256(elf.read_bytes()).hexdigest()
folder=shell('mktemp -d /data/local/tmp/b4qcheck.XXXXXXXX')
require(re.fullmatch(r'/data/local/tmp/b4qcheck\.[A-Za-z0-9]{8}',folder),'bad temp path')
target=folder+'/check'
try:
    run('push',str(elf),target)
    require(shell('sha256sum '+target).split()[0]==digest,'ELF mismatch')
    shell('chmod 700 '+target)
    def execute(data,extra=b""):
        packet=struct.pack('<II',len(raw),len(data))+raw+data+extra
        result=sp.run(adb+['shell','-T',target],input=packet,capture_output=True,timeout=60)
        print(result.stdout.decode(errors='replace').strip())
        if result.stderr: print(result.stderr.decode(errors='replace')[:300])
        return result
    bad=execute(b'bad-input')
    require(bad.returncode==8 and bad.stdout.endswith(b'FORMAT\n'),'bad format negative control failed')
    print('PASS negative control')
    good=execute(payload,tail)
    require(good.returncode==0 and b'PASS XNU SecureDT on b4q' in good.stdout,'device probe failed')
    print('kernel SHA256',hashlib.sha256(k).hexdigest())
finally:
    shell('rm -f '+target+' && rmdir '+folder+' && test ! -e '+folder)
    print('Temporary shell diagnostic removed.')
