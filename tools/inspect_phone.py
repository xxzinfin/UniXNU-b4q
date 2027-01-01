"""Read a short allowlist over USB ADB. No root, no device writes or unique IDs."""
import json, os, re, subprocess, sys
from datetime import datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ADB = '/opt/homebrew/bin/adb'
PROPS = ('ro.product.device', 'ro.product.model', 'ro.product.vendor.device',
         'ro.soc.model', 'ro.board.platform', 'ro.build.version.release',
         'ro.build.version.oneui', 'ro.build.version.security_patch', 'ro.bootloader',
         'ro.boot.flash.locked', 'ro.boot.vbmeta.device_state', 'ro.boot.verifiedbootstate',
         'ro.boot.slot_suffix', 'ro.product.first_api_level')
class Stop(Exception): pass

def usb(*args):
    r = subprocess.run([ADB,'-d',*args],capture_output=True,timeout=12)
    if r.returncode: raise Stop('请确认只连接了一台 USB 调试设备，已解锁屏幕并授权这台 Mac。')
    return r.stdout.decode('utf-8',errors='replace').strip()

def collect(run):
    if run('get-state')!='device': raise Stop('未找到已授权的 USB 设备。')
    # Use one shell for the allowlisted commands so the target cannot change mid-read.
    script = ['getprop '+p for p in PROPS] + [
        'wm size', 'cat /sys/class/kgsl/kgsl-3d0/gpu_model',
        'cat /sys/class/kgsl/kgsl-3d0/chipid','getconf PAGE_SIZE',
        'grep ^MemTotal: /proc/meminfo', 'ls -1 /dev/block/by-name']
    sep='__B4Q_FIELD__'
    cmd=(' ; echo '+sep+' ; ').join('('+q+') 2>/dev/null' for q in script)+' ; :'
    parts=[s.strip() for s in run('shell',cmd).split(sep)]
    if len(parts)!=len(script): raise Stop('输出格式异常，未保存。')
    props=dict(zip(PROPS,parts))
    if 'b4q' not in (props['ro.product.device'],props['ro.product.vendor.device']) or not re.fullmatch('SM-F721[A-Z0-9]*(?:/DS)?',props['ro.product.model']):
        raise Stop('型号或代号无法确认为 SM-F721 系列 b4q，未保存。')
    if any(len(v)>96 or '\n' in v for v in props.values()): raise Stop('设备属性异常，未保存。')
    screen,gpu,chip,page,mem,partitions=parts[len(PROPS):]
    # Pinned Yudi reference from sources.lock, also available in a plain checkout.
    config=ROOT/'sources/xiaomi-pad6max-macos/configs/yudi-adreno730-hw.json'
    ref=json.loads(config.read_text())['chip_id'] if config.is_file() else '0x07030002'
    chip_match=None
    if re.fullmatch('0x[0-9a-fA-F]+|[0-9]+',chip):
        chip_match=int(chip,16 if chip.startswith('0x') else 10)==int(ref,16)
    wanted={'boot','recovery','init_boot','dtb','dtbo','vbmeta','vendor_boot','super','userdata'}
    labels=sorted(x for x in partitions.splitlines() if re.sub('_[ab]$','',x.lower()) in wanted)
    return dict(properties=props,screen=screen[:120],gpu=gpu[:80],chip_id=chip[:36],
                yudi_reference_id=ref,reference_match=chip_match,android_page_size=page[:12],
                mem_total=mem[:50],visible_partition_labels=labels,
                note='空值表示未读到。参考 ID 相同也不能证明驱动可用。Android 页大小不决定 XNU 页大小。')

def main():
    os.umask(0o077)
    try:
        result=collect(usb)
        out=ROOT/'private'/datetime.now().strftime('b4q-%Y%m%d-%H%M%S-%f.json')
        out.parent.mkdir(mode=0o700,exist_ok=True)
        with out.open('x') as f: json.dump(result,f,ensure_ascii=False,indent=2)
        print('只读检查完成，报告仅保存在本机',out)
    except (Stop,subprocess.TimeoutExpired,OSError) as e:
        print('检查停止。',e if isinstance(e,Stop) else '请检查本地 ADB、项目文件及 USB 连接。')
        return 1
    return 0

if __name__=='__main__': sys.exit(main())
