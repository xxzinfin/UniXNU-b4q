#!/bin/bash
set -eu
b=build/bringup
python3 bringup/hardware.py
inc=-Isources/xiaomi-pad6max-macos/package
for t in psci_idle sleep; do
    /usr/bin/clang -O1 -Wall -Werror "sources/ArmCpu/tests/armcpu_${t}_host.c" -o "$b/$t"
    "$b/$t"
done
clang -g -O1 -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=all "$inc" -DHOST bringup/panel{,_test}.c -o "$b/panel"
"$b/panel"
for f in panel blocks; do
    clang -target arm64e-apple-ios27.0 -ffreestanding -nostdlibinc -O2 -Wall -Wextra -Werror "$inc" -c "bringup/$f.c" -o "$b/$f.o"
done
llvm-ar rcsD "$b/libB4Q.a" "$b"/{blocks,panel,verified-root}.o
echo 'PASS panel contacts, stale events, power, WLAN scheduling and arm64e library'
