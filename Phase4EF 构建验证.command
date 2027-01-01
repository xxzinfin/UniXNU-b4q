#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE
umask 077
mkdir -p build/4ef
{
    date '+%Y-%m-%d %H:%M:%S %z'
    echo 'Offline 4E/F replay. No ADB or firmware deployment.'
    bash 'Phase4 启动交接验证.command'
    bash phase4/ef/compile.sh
    python3 -Bu phase4/live/memory.py
    python3 -Bu phase4/ef/test_ef.py
    if [[ -f build/4ef/platform/IOPlatformExpert.cpo.json ]]; then
        UNIXNU_XNU_ARCH=arm64e UNIXNU_IOS_VERSION=27.0 PYTHONPATH=sources/UniXNU-core/scripts python3 -B - <<'PY'
from pathlib import Path
import subprocess,kernel_target
for name in ('ArmDTPlatform','ArmCpu','firehose_kernel'):
    archive=Path('build/4ef/platform/lib'+name+'.a')
    obj='firehose_buffer.o' if name=='firehose_kernel' else name+'.o'
    data=subprocess.check_output(['llvm-ar','p',archive,obj])
    kernel_target.check_object(data,name)
    print('PASS cached driver/support archive target',archive.name)
PY
    fi
} 2>&1 | tee build/4ef/check.log
