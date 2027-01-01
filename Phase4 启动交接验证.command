#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE
mkdir -p build/phase4
{
    date '+%Y-%m-%d %H:%M:%S %z'
    echo 'Phase 4 offline. Synthetic ARM64 Mach-O only. No phone or OS image.'
    bash phase4/build.sh
    python3 -Bu phase4/cases.py
    echo 'PASS Phase 4 host checks and QEMU fixture. Device boot unverified.'
} 2>&1 | tee build/phase4/check.log
