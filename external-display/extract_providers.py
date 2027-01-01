"""Select only provider source and local headers from the pinned Android Common archive."""
from pathlib import Path, PurePosixPath
import os,hashlib,tarfile,re
os.chdir(Path(__file__).resolve().parents[1])
inputs=Path('sources/b4q-source-check')
src=inputs/'provider-sources'
commit='f40707abde2eb5cd21cf8848f33aefb7e394ad1a'
archive=inputs/('kernel-'+commit+'.tar.gz')
with archive.open('rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!='481f2203481810024de60b29e8121cc564b330cbfa4a65b326401a5dff7b1344':
        raise SystemExit('Unverified Android kernel archive')
refs={s.split('\t')[0] for s in Path('build/dp/checks/abi-evidence.tsv').read_text().splitlines() if '\tGKI\tDP-added\t' in s}
pattern=re.compile(rb'EXPORT_SYMBOL(?:_GPL)?\s*\(\s*(\w+)\s*\)')
prefix='android_kernel_samsung_sm8475-'+commit+'/'
found={}
pinned={str(p.relative_to(inputs/'ack-files')):p for p in (inputs/'ack-files').rglob('*') if p.is_file()}
vendor=[]
with tarfile.open(archive,'r|gz') as t:
    for entry in t:
        if not entry.isfile() or not entry.name.startswith(prefix):continue
        path=entry.name[len(prefix):]
        if any(n in path for n in ['usb_typec_manager_notifier.c','msm/dp/dp_display.c','b4q_defconfig','B4_S6E3FAC','Module.symvers']):vendor.append(path)
        if path in pinned:
            assert t.extractfile(entry).read()==pinned.pop(path).read_bytes(),path
            continue
        if not path.startswith(('drivers/gpu/drm/','drivers/base/','fs/','kernel/','lib/','include/','arch/arm64/include/','arch/arm/')):continue
        if path.endswith('.h'):
            if str(PurePosixPath(path).parent) not in ('drivers/base','drivers/base/power','drivers/gpu/drm','fs','fs/proc','kernel','kernel/time','lib'):continue
            data=t.extractfile(entry).read()
        elif path.endswith('.c'):
            data=t.extractfile(entry).read()
            subset={s.decode() for s in pattern.findall(data)} & refs
            if path=='kernel/params.c' and b'param_ops_##' in data:
                subset.add('param_ops_int')
            if not subset:continue
            for sym in subset:found[sym]=path
        else:continue
        assert '..' not in PurePosixPath(path).parts and not path.startswith('/')
        dest=src/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
print('checked archive, unconfirmed files',pinned,'vendor hits',vendor[:8])
assert not pinned
print('provider files',len(found),'missing',refs-found.keys())
(src/'providers.tsv').write_text(''.join(n+'\t'+path+'\n' for n,path in sorted(found.items())))
