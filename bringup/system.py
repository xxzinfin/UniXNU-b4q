"""Inventory local, extracted system inputs against the unmodified UniXNU macOS profile."""
from pathlib import Path
import hashlib,json,sys,tomllib
sys.path.insert(0,'sources/XnuPrelink')
from kc_image import Image
profile=tomllib.loads(Path('sources/UniXNU-core/profiles/os/macos-27.3-26C5035r/profile.toml').read_text())
target=profile['ipsw']
pre=profile['kernel']['prelink']
directory=Path('private/system')/target['build']
wanted=['com.apple.security.AppleImage4','com.apple.driver.AppleMobileFileIntegrity','com.apple.filesystems.apfs',
        'com.apple.iokit.IOStorageFamily','com.apple.iokit.IOSurface','com.apple.iokit.IOGPUFamily']
assert set(wanted)<=set(pre['roots'])
hashes={'kernelcache.decompressed':pre['kernelcache_sha256']}
for n in ('os','systemos','app'):hashes[n+'.img']=profile['root'][n+'_image_sha256']
report=dict(target=target['build'],product=target['product'],components=target['fetch'],
            prelink_roots=len(pre['roots']),required_subset=wanted,local_files={},boot_verified=False)
for name,expected in hashes.items():
    path=directory/name
    status='absent'
    if path.is_file():
        with path.open('rb') as f:status='matched' if hashlib.file_digest(f,'sha256').hexdigest()==expected else 'mismatch'
        if name=='kernelcache.decompressed' and status=='matched':
            image=Image(path.read_bytes())
            report['missing_subset']=sorted(set(wanted)-set(image.entries))
    report['local_files'][name]=status
(Path('build/bringup/system.json')).write_text(json.dumps(report,indent=2)+'\n')
print('System inputs',target['product'],target['build'],report['local_files'])
if 'mismatch' in report['local_files'].values() or report.get('missing_subset'):raise SystemExit('Unexpected system inputs')
