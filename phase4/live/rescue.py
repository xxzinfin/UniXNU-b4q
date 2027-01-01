"""Build a single-member recovery archive exclusively from the verified current boot."""
from pathlib import Path
import os,hashlib,tarfile,zipfile,struct,io,subprocess
os.umask(0o077)
root=Path(__file__).resolve().parents[2]
private=root/'private'
folder=private/'4f-live'
out=private/'Odin-restore-b4q'
out.mkdir(mode=0o700,exist_ok=True)
def check(ok):
    if not ok: raise RuntimeError('Snapshot mismatch. Stop.')
def sha(blob): return hashlib.sha256(blob).hexdigest()
device={Path(path).name:h for h,path in (line.split() for line in (folder/'device.sha256').read_text().splitlines())}
check(set(device)==set('boot vendor_boot recovery dtbo vbmeta vbmeta_system fdt'.split()))
for path in (private/'4ef',folder):
    for line in (path/'SHA256SUMS').read_text().splitlines():
        value,name=line.split()
        check(value==device['fdt' if name=='live.raw' else Path(name).stem]==sha((path/name).read_bytes()))
        print('verified',name)
boot=(private/'4ef/boot.raw').read_bytes()
check(sha(boot)=='4a87e4fbc20109390930ab580be75d42b710ff26435d831508eaee80b3527f5f')
check(len(boot)==96<<20 and boot[:8]==b'ANDROID!' and struct.unpack_from('<I',boot,40)==(4,) and boot[-64:-60]==b'AVBf')
name='AP_RESTORE_ONLY_b4q_F721NKSS3FXE5_boot.tar'
target=out/name
with tarfile.open(target,'w',format=tarfile.USTAR_FORMAT) as t:
    entry=tarfile.TarInfo('boot.img')
    entry.size=len(boot)
    entry.mode=0o644
    t.addfile(entry,io.BytesIO(boot))
with tarfile.open(target,'r:') as t:
    check(t.getnames()==['boot.img'] and t.extractfile('boot.img').read()==boot)
check(sha(subprocess.check_output(['/usr/bin/tar','-xOf',target,'boot.img']))==device['boot'])
digest=sha(target.read_bytes())
(out/'SHA256.txt').write_text(f'{digest}  {name}\n'+device['boot']+'  boot.img (inside archive)\n')
cmd=f"""@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; if ((Get-FileHash -LiteralPath '.\\{name}' -Algorithm SHA256).Hash -ne '{digest}') {{exit 1}}"
if errorlevel 1 goto bad
echo PASS - Recovery archive SHA-256 matches the Mac copy.
echo No USB communication or flashing was performed.
pause
exit /b 0
:bad
echo FAILED - STOP. Do not use this archive.
pause
exit /b 1
"""
(out/'VERIFY_ONLY.cmd').write_bytes(cmd.replace('\n','\r\n').encode('ascii'))
(out/'README.txt').write_text("""仅供本机恢复的 Android 启动分区备份
设备 b4q，Android 属性 SM-F7210，启动型号 SM-F721N，Bootloader F721NKSS3FXE5。
仅适用于此次备份的这台手机和同一固件环境。含当前已 Root 状态，禁止公开分发。
先把 ZIP 完整解压到 Windows 电脑，运行 VERIFY_ONLY.cmd 校验 tar。此脚本不连接手机、不运行 Odin。
如未显示 PASS，请停止。检查通过仅表示传输一致，无法证明设备能接受恢复写入。
AP_RESTORE_ONLY 开头的 tar 仅含本机原样 boot.img，不含 macOS、测试程序或其他分区。
它是 boot 单分区回退候选，不是完整三星固件。未实测 Odin 接受或刷写，暂勿点击 Start。
若后续确需恢复，先核对下载模式型号、启动版本、实际改动范围、供电、Windows 驱动和数据备份。
当前两个型号来源不同，不要按 Android 属性自行选择整套固件。不要启用重分区或清除数据。
""",encoding='utf-8-sig')
files=[name,'README.txt','VERIFY_ONLY.cmd','SHA256.txt']
archive=private/'Flip4-Odin-RESTORE-ONLY.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for x in files: z.write(out/x,x)
with zipfile.ZipFile(archive) as z:
    check(z.namelist()==files and z.testzip() is None and sha(z.read(name))==digest)
print('Verified one boot.img via tarfile and bsdtar, zip CRC + SHA256',digest)
