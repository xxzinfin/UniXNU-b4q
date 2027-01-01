#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONHOME PYTHONPATH PYTHONOPTIMIZE
umask 077
bash phase4/live/build.sh --bringup
python3 -Bu phase4/live/run.py --bringup 2>&1 | tee "build/bringup/live/phone-$(date +%Y%m%d-%H%M%S).log"
