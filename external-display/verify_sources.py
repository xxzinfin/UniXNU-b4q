"""Verify the reference archives without running any downloaded Linux binaries."""
from pathlib import Path
import hashlib,os,re,tarfile,xml.etree.ElementTree as ET
os.chdir(Path(__file__).resolve().parents[1])
if not __debug__: raise SystemExit('Run without -O')
src=Path('sources/b4q-source-check')
hdr=Path('build/dp/headers/include/generated')
ack='f40707abde2eb5cd21cf8848f33aefb7e394ad1a'
rev='54220fd601050b350b2af7adc913089ebf0e7aed'
llvmsha='c935d99d7cf2016289302412d708641d52d2f7ee'
def blob_sha(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
with tarfile.open(src/f'clang-r416183b-{rev}.tar.gz','r|gz') as t:
    entries={}
    for entry in t:
        name=entry.name.partition('/')[2]
        if name in ('AndroidVersion.txt','manifest_7284624.xml','bin/clang-12','bin/lld','bin/llvm-ar') and entry.isfile():
            entries[name]=t.extractfile(entry).read()
    assert t.pax_headers.get('comment')==rev,t.pax_headers.get('comment')
assert blob_sha(entries['AndroidVersion.txt'])=='76b2048751fe7c55ebe3c713036dc1382d628d34'
assert blob_sha(entries['manifest_7284624.xml'])=='41b501575f6db19a9361b0d62d62fe19ef62f47e'
info=ET.fromstring(entries['manifest_7284624.xml'])
assert info.find("project[@name='toolchain/llvm-project']").get('revision')==llvmsha
assert entries['AndroidVersion.txt'].decode().splitlines()==['12.0.5','based on r416183b']
original=(hdr/'compile.h').read_text()
assert all(key in original for key in ['7284624','r416183b','clang version 12.0.5',llvmsha])
for filename in ('bin/clang-12','bin/lld','bin/llvm-ar'):
    b=entries[filename]
    assert b[:6]==b'\x7fELF\x02\x01' and b[18:20]==b'\x3e\x00',filename
with tarfile.open(src/f'kernel-{ack}.tar.gz','r|gz') as t:
    first=t.next()
    assert t.pax_headers.get('comment')==ack
kcfg=(src/'ack-files/build.config.common').read_text()
assert 'KMI_GENERATION=9' in kcfg and 'clang-r416183b' in kcfg
assert 'SUBLEVEL = 198\n' in (src/'ack-files/Makefile').read_text()
assert '5.10.198-android12-9-' in (hdr/'utsrelease.h').read_text()
print('PASS: Android common 5.10.198 / KMI 9, Clang 12.0.5 r416183b / 7284624 / LLVM project revision. Linux x86-64 executables were not run.')
