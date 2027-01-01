#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE
umask 077
mkdir -p build/live
bash phase4/live/build.sh
python3 -Bu phase4/live/run.py 2>&1 | tee build/live/phone-$(date +%Y%m%d-%H%M%S).log
