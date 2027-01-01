#!/bin/bash
set -euo pipefail
b=build/bringup
shasum -a 256 -c bringup/sources.sha256
python3 -Bu bringup/storage.py
python3 -Bu bringup/verified.py
bash bringup/peripherals.sh
bash bringup/scanout.sh
/usr/bin/clang -std=c11 -O2 -Wall -Wextra -Werror sources/AdrenoPM4/{test_pm4,AdrenoPM4}.c -o "$b/test_pm4"
"$b/test_pm4"
python3 -Bu bringup/gpu.py
bash phase4/live/build.sh --bringup
bash bringup/display.sh
python3 -Bu bringup/system.py
python3 -Bu bringup/provider.py
python3 -Bu bringup/xnu.py --provider
