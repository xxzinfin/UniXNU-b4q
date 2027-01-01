"""Read-only snapshot of this phone's boot and DP module inputs. Never writes to the phone."""
import base64, hashlib, os, shlex, subprocess, tempfile, time
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
os.umask(0o077)
out=Path('private/external-display')/('snapshot-'+time.strftime('%Y%m%d-%H%M%S'))
guard=' && '.join(['test "$(getprop '+key+')" = '+val for key,val in (
 ('ro.product.device','b4q'),('ro.bootloader','F721NKSS3FXE5'),('ro.vendor.build.version.incremental','F7210ZCS5FXE5'),('ro.boot.em.model','SM-F721N'))])
guard+=' && test "$(uname -r)" = 5.10.198-android12-9-1522771-abF7210ZCS5FXE5'
def read(command):
    return subprocess.check_output(['adb','-d','shell','-T',guard+' && su -c '+shlex.quote(command)],timeout=180)
def sha(data):
    return hashlib.sha256(data).hexdigest()
paths={p:'/dev/block/by-name/'+p for p in ('boot','vendor_boot','dtbo','vbmeta','vbmeta_system','recovery')}
paths['vendor_dlkm']='/dev/block/mapper/vendor_dlkm'
for n in ('msm_drm.ko','usb_typec_manager.ko','modules.load','modules.dep'):
    paths[n]='/vendor_dlkm/lib/modules/'+n
sizes=dict(boot=100663296,vendor_boot=100663296,dtbo=16777216,vbmeta=131072,vbmeta_system=65536,recovery=104857600,vendor_dlkm=68272128)
sums={p:h for h,p in (x.split() for x in read('sha256sum '+' '.join(paths.values())).decode().splitlines())}
if sums[paths['boot']]!='4a87e4fbc20109390930ab580be75d42b710ff26435d831508eaee80b3527f5f':
    raise SystemExit('Boot image differs from device snapshot')
out.mkdir(mode=0o700)
print(out,flush=True)
for n,p in paths.items():
    if n in ('boot','vendor_boot','dtbo'):
        data=(Path('private/4ef')/(n+'.raw')).read_bytes()
    elif n.endswith('.ko'):
        data=(Path('private/external-display')/n).read_bytes()
    else:
        data=base64.b64decode(read('base64 '+p))
    if sha(data)!=sums[p] or (n in sizes and len(data)!=sizes[n]):
        raise SystemExit('Size/hash mismatch for '+n)
    dest=out/(n+'.raw' if n in sizes else n)
    with dest.open('xb') as f:f.write(data)
    if sha(dest.read_bytes())!=sums[p]:raise SystemExit('Local mismatch for '+n)
    with (out/'SHA256SUMS').open('a') as f:f.write(sums[p]+'  '+dest.name+'\n')
    print('PASS',n,len(data),flush=True)
(out/'sources.txt').write_text(''.join(n+' '+p+'\n' for n,p in paths.items()))
print('Verified current backup. No restore attempt.')
