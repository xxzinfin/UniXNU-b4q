#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE
umask 077
mkdir -p build/bringup
{
    date '+%Y-%m-%d %H:%M:%S %z'
    echo 'Local simulation and parser tests. No phone connected by this command.'
    bash bringup/check.sh "$@"
} 2>&1 | tee build/bringup/check.log
