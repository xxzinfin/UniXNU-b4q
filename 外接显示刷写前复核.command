#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
unset PYTHONOPTIMIZE PYTHONPATH PYTHONHOME
python3 -B external-display/preflight.py
