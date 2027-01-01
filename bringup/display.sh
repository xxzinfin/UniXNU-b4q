#!/bin/bash
set -euo pipefail
b=build/phase4
o=build/bringup
shim=sources/ios-b4q/shim
# Keep the normal Phase 4 diagnostic and its no-jump board target identical.
sed '/log_uart("B4Q EL1/i\
    extern void display(const Board*,const Result*); display(\&b,\&result);
' phase4/entry.c > "$o/entry.c"
grep -q 'display(&b,&result)' "$o/entry.c"
for f in "$o/entry.c" bringup/display.c "$shim/console.c"; do
    clang --target=aarch64-none-elf -O2 -ffreestanding -fno-builtin -fno-pic -fno-jump-tables -mno-outline-atomics -mgeneral-regs-only -mstrict-align -fno-stack-protector -ffunction-sections -fdata-sections -Wall -Wextra -Werror -Iphase4/bare -Iphase4/include -Iphase4 -I"$b" -Isources/DarwinBoot/DarwinBootPkg/Driver -I"$shim" -DQEMU_VIRT -c "$f" -o "$o/$(basename "$f").o"
done
ld.lld -static -T phase4/layout.ld --gc-sections --build-id=none -N "$b"/{start.S,board.c,runtime.c,launch.c,strcmp.c,Entry.S,fdt.c,fdt_ro.c,fdt_addresses.c,fdt_check.c}.o "$o"/{entry,console,display}.c.o -o "$o/display.elf"
test -z "$(llvm-nm -u "$o/display.elf")"
llvm-objcopy -O binary "$o/display.elf" "$o/display.bin"
