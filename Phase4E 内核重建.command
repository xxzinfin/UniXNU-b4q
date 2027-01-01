#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE
b=build/4ef
shasum -a 256 -c phase4/ef/inputs.sha256
run_step() {
    local log="$b/$1.log"
    shift
    echo "Running $*"
    if ! bash "$@" > "$log" 2>&1; then tail -24 "$log"; exit 1; fi
    tail -1 "$log"
}
run_step headers phase4/ef/headers.sh
mkdir -p "$b/platform"
run_step support phase4/ef/support.sh
# Create compile records for the external drivers before the final link.
run_step bootstrap phase4/ef/kernel-check.sh macosx
run_step native-drivers phase4/ef/native-drivers.sh
run_step link phase4/ef/kernel-check.sh macosx link
bash phase4/ef/export.sh
bash 'Phase4EF 构建验证.command'
