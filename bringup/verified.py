"""Run the pinned VerifiedRoot suite with this Mac's freestanding arm64e target."""
from pathlib import Path
import sys,tempfile,json,os,subprocess as sp
os.environ['PATH']='/opt/homebrew/opt/openssl@3/bin:/opt/homebrew/bin:/usr/bin:/bin'
test=Path('sources/VerifiedRoot/tests/check.py').resolve()
s=test.read_text()
assert s.count("'iphoneos'")==1
s=s.replace("'xcrun', 'clang', '-target'","'/opt/homebrew/opt/llvm/bin/clang', '-target'").replace("'-isysroot', sdk,", "'-nostdlibinc',").replace("'iphoneos'","'macosx'").replace('arm64-apple-ios17.0','arm64e-apple-ios27.0').replace('native_arm64_ios17_cross_compile','arm64e_ios27_freestanding')
out=Path('build/bringup')
with tempfile.TemporaryDirectory(dir=out) as d:
    sys.argv=[str(test),'--output',d,'--openssl-prefix','/opt/homebrew/opt/openssl@3']
    env={'__file__':str(test),'__name__':'__main__'}
    exec(compile(s,str(test),'exec'),env)
    import uuid,ctypes
    src=out/'scratch.dmg'
    workspace=Path(d)
    # Ephemeral test identity. Do not create deployment keys or an installable manifest.
    with src.open('rb') as f:
        f.seek(72)
        ident=uuid.UUID(bytes=f.read(16))
        f.seek(0)
        env['manifest'].make(f,src.stat().st_size,workspace/'keys/owner.pem',workspace/'keys/owner-public.pem',ident,1,workspace/'apfs')
    envelope=(workspace/'apfs/manifest.bin').read_bytes()
    view=env['View']()
    native=env['native']
    assert native.vr_host_open(envelope,len(envelope),env['key'],1,ctypes.byref(view))==0
    assert view.image_bytes==src.stat().st_size and bytes(view.volume_uuid)==ident.bytes
    with src.open('rb') as f:
        for i in range(view.block_count):
            block=f.read(4096)
            assert native.vr_host_block(ctypes.byref(view),i,block,len(block))==0
    assert native.vr_host_block(ctypes.byref(view),0,bytes(4096),4096)!=0
    print('PASS VerifiedRoot APFS scratch image',view.block_count,'blocks, wrong block rejected')
    (out/'verified.json').write_bytes((workspace/'checks.json').read_bytes())
    (out/'verified-root.o').write_bytes((workspace/'verified-root-arm64.o').read_bytes())
