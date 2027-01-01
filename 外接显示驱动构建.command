#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
unset PYTHONOPTIMIZE PYTHONPATH PYTHONHOME CPATH C_INCLUDE_PATH
mkdir -p build/dp
{
  python3 -B external-display/verify.py
  python3 -B external-display/prepare.py
  python3 -Bu external-display/compile.py
  python3 -B external-display/compare.py
} 2>&1 | tee build/dp/build.log
