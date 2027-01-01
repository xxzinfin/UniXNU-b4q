#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
unset PYTHONOPTIMIZE PYTHONPATH PYTHONHOME
mkdir -p build/external-display
{
  bash -n external-display/probe.sh
  python3 -B external-display/verify.py
} 2>&1 | tee build/external-display/check.log
