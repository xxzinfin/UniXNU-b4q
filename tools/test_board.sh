#!/bin/bash
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
cd "$(dirname "$0")/.."
s=sources/ios-b4q/shim
t=/opt/homebrew/opt/llvm/bin
b=build/board
mkdir -p "$b"
test "$(git -C "$s" rev-parse HEAD)" = "$(awk '$1=="ios-b4q" {print $2}' sources.lock)"
git -C "$s" diff --exit-code HEAD -- .
dtc -I dts -O dtb checks/fixture.dts -o "$b/fixture.dtb"
/usr/bin/clang -O1 -Wall -Wextra -I "$s" checks/panel.c "$s/console.c" "$s/fdt.c" -o "$b/host-check"
"$b/host-check" "$b/fixture.dtb"
objects=()
"$t/clang" --target=aarch64-none-elf -O2 -ffreestanding -fno-builtin -mgeneral-regs-only -mstrict-align -fno-stack-protector -c checks/strcmp.c -o "$b/strcmp.o"
for f in start.S shim.c console.c mmu.c fdt.c loader.c ufs.c; do
    obj="$b/${f%.*}.o"
    "$t/clang" --target=aarch64-none-elf -O2 -ffreestanding -fno-pic -fno-jump-tables -mno-outline-atomics -mgeneral-regs-only -mstrict-align -fno-stack-protector -Wall -Wextra -c "$s/$f" -o "$obj"
    objects+=("$obj")
done
objects+=("$b/strcmp.o")
"$t/llvm-readelf" -r "${objects[@]:1}" > "$b/relocations.txt"
if grep -q ABS64 "$b/relocations.txt"; then echo 'Unexpected absolute relocation'; exit 1; fi
ld.lld -static -T "$s/shim.ld" --build-id=none -N "${objects[@]}" -o "$b/reference-only.elf"
"$t/llvm-readelf" -h "$b/reference-only.elf" > "$b/elf.txt"
grep AArch64 "$b/elf.txt"
test -z "$("$t/llvm-nm" -u "$b/reference-only.elf")"
echo "PASS  b4q reference shim linked for AArch64. No unresolved symbols or C ABS64 relocations."
echo 'Host checks only. No XNU, no macOS image, no device I/O.'
