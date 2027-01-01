"""Adapt the pinned UniXNU provider build to the locally generated kernel SDK. Evaluation only."""
from pathlib import Path
import os,shutil,subprocess as sp,sys,json
root=Path.cwd()
base=root/'build/bringup/provider'
u=root/'sources/UniXNU-core'
src=root/'sources/corecrypto-2023'
w=Path((root/'build/4ef/sdkdir').read_text().strip())
d=w/'BUILD/kernel-macosx/DEVELOPMENT_ARM64_BCM2837'
sdk=w/'.deps/sdk'
os.environ.update(UNIXNU_XNU_ARCH='arm64e',UNIXNU_IOS_VERSION='27.0',ZERO_AR_DATE='1')
def link(dst,src):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists():dst.symlink_to(src)
    assert dst.resolve()==src.resolve()
link(base/'refer/corecrypto-2023',src)
link(base/'build/xnu/ios-obj'/d.name,d)
scripts=base/'scripts'
scripts.mkdir(exist_ok=True)
for name in ('pbxproj','kernel_target','xnu_symbols'):
    shutil.copyfile(u/'scripts'/(name+'.py'),scripts/(name+'.py'))
tool='build-corecrypto-14.py'
s=(u/'scripts'/tool).read_text()
s=s[:s.index('sdk = subprocess.check_output')]+f"sdk = {str(sdk)!r}\nframework = Path(sdk) / 'System/Library/Frameworks/Kernel.framework/Versions/A'\n"+s[s.index('command = ['):]
s=s.replace("'xcrun', '--sdk', 'iphoneos', 'clang'","'/usr/bin/clang'").replace("'-mkernel',","'-I'+sdk+'/usr/local/include', '-I'+sdk+'/usr/include','-mkernel',")
(scripts/tool).write_text(s)
for opt in [[],['--namespace']]:
    sp.run([sys.executable,scripts/tool,*opt],check=True)
