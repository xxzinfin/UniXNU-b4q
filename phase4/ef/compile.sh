#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH=/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
b=build/4ef
x=sources/xnu-full/pexpert
inc=$b/headers
test "$(git hash-object "$x/gen/device_tree.c")" = 8483f8cda1c24c4c3b224843a26bddf3e61ce92f
test "$(git hash-object "$x/pexpert/device_tree.h")" = b35d4d15c21404c00b52ba6691ab13e7c989c3eb
mkdir -p "$inc/pexpert/arm"
for h in pexpert/{protos,boot,arm/consistent_debug,arm/protos} mach/{mach_types,vm_types,machine/vm_types} kern/{debug,kern_types,kalloc} libkern/kernel_mach_header os/overflow sys/{types,appleapiopts}; do
    mkdir -p "$inc/$(dirname "$h")"
    echo '/* Standalone PE build. Interfaces provided by env.h. */' > "$inc/$h.h"
done
cmp sources/XNU-12377/pexpert/pexpert/arm64/boot.h "$x/pexpert/arm64/boot.h"
flags=(-Oz -ffreestanding -fno-stack-protector -fno-builtin -fno-jump-tables -fno-pic -mno-outline-atomics -mgeneral-regs-only -mstrict-align -ffunction-sections -fdata-sections -Iphase4/bare -I"$inc" -I"$x" -include phase4/ef/env.h)
clang --target=arm64e-apple-ios27.0 "${flags[@]}" -c "$x/gen/device_tree.c" -o "$b/device_tree.arm64e.o"
objs=()
for src in "$x/gen/device_tree.c" phase4/ef/early.c phase4/runtime.c checks/strcmp.c; do
    o=$b/$(basename "$src").o
    clang --target=aarch64-none-elf "${flags[@]}" -c "$src" -o "$o"
    objs+=("$o")
done
ld.lld -T phase4/ef/early.ld --gc-sections --build-id=none -static "${objs[@]}" -o "$b/early.elf"
test -z "$(llvm-nm -u "$b/early.elf")"
llvm-nm "$b/early.elf" > "$b/early.symbols"
grep -E ' T (early|SecureDTInit|SecureDTLookupEntry|SecureDTGetProperty)$' "$b/early.symbols"
llvm-objcopy -O binary "$b/early.elf" "$b/early.bin"
llvm-objcopy -O binary build/phase4/b4q-plan.elf "$b/b4q-plan.bin"
file "$b/device_tree.arm64e.o"
