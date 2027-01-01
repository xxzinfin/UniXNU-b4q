#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH=/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin
b=build/live
extra=()
if [[ "${1:-}" == --bringup ]]; then
    b=build/bringup/live
    mkdir -p "$b"
    extra=(-DB4Q_BRINGUP)
    for name in panel panel_test blocks; do
        clang --target=aarch64-none-elf -O2 -ffreestanding -fno-builtin -mstrict-align -mgeneral-regs-only -fno-stack-protector -Wall -Wextra -Werror -Isources/xiaomi-pad6max-macos/package -c "bringup/$name.c" -o "$b/$name.o"
    done
    ld.lld -r "$b"/{panel,panel_test,blocks}.o -o "$b/extra.o"
fi
mkdir -p "$b"
clang --target=aarch64-none-elf -O2 -ffreestanding -fno-builtin -fno-pic -fno-jump-tables -mgeneral-regs-only -mstrict-align -fno-stack-protector -Wall -Wextra -Werror \
  -Iphase4 -Iphase4/bare -Iphase4/include -Isources/DarwinBoot/DarwinBootPkg/Driver -Ibuild/4ef/headers -Isources/xnu-full/pexpert \
  ${extra[@]+"${extra[@]}"} -include phase4/ef/env.h -c phase4/live/phone.c -o "$b/phone.o"
if [[ "${1:-}" == --bringup ]]; then extra=("$b/extra.o"); fi
ld.lld -static -z noexecstack -z separate-code -z max-page-size=16384 -e _start --gc-sections \
  "$b/phone.o" ${extra[@]+"${extra[@]}"} build/4ef/device_tree.c.o build/phase4/{board.c,launch.c,runtime.c,strcmp.c,fdt.c,fdt_ro.c,fdt_addresses.c,fdt_check.c}.o -o "$b/b4q-check"
test -z "$(llvm-nm -u "$b/b4q-check")"
llvm-readelf -l "$b/b4q-check" >"$b/segments.txt"
if grep -E 'INTERP|RWE' "$b/segments.txt"; then exit 1; fi
file "$b/b4q-check"
