#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH PYTHONHOME
mkdir -p build
{
    date '+%Y-%m-%d %H:%M:%S %z'
    echo '仅运行离线测试，不连接手机。'
    xcrun --show-sdk-version
    python3 --version
    tools/test_board.sh
    python3 -B checks/test_probe.py -v
    python3 -Bu tools/test_macos.py
    ./'Phase4 启动交接验证.command'
    echo '离线验证通过。没有生成可刷入的系统镜像。'
} 2>&1 | tee build/check.log
