#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
b=build/phase4
d=sources/DarwinBoot/DarwinBootPkg/Driver
f=sources/dtc/libfdt
mkdir -p "$b"
python3 -B phase4/extract.py
inc=(-Iphase4/include -I"$b" -I"$d" -I"$f")
flags=(--target=aarch64-none-elf -O2 -ffreestanding -fno-builtin -fno-pic -fno-jump-tables -mno-outline-atomics -mgeneral-regs-only -mstrict-align -fno-stack-protector -ffunction-sections -fdata-sections -Wall -Wextra -Werror -Iphase4/bare "${inc[@]}")
# boot.h needs no declarations from the two unrelated kernel-private includes.
test "$(git hash-object sources/XNU-12377/pexpert/pexpert/arm64/boot.h)" = 61cd9e7936c62b31f45e07b677c82c7fb76d89aa
mkdir -p "$b/pexpert/arm"
for header in consistent_debug protos; do echo '/* ABI check only */' > "$b/pexpert/arm/$header.h"; done
clang "${flags[@]}" -Isources/XNU-12377/pexpert -fsyntax-only phase4/abi.c
echo 'PASS XNU 12377.121.6 arm64 boot_args ABI: 1152 bytes, all fields and video slots'
objs=()
for file in phase4/{start.S,board.c,runtime.c,launch.c} checks/strcmp.c "$d/Entry.S" "$f"/{fdt,fdt_ro,fdt_addresses,fdt_check}.c; do
    name=$(basename "$file")
    out="$b/$name.o"
    clang "${flags[@]}" -c "$file" -o "$out"
    objs+=("$out")
done
for target in b4q-plan qemu; do
    opt=(-UQEMU_VIRT)
    if [[ "$target" == qemu ]]; then opt=(-DQEMU_VIRT); fi
    clang "${flags[@]}" "${opt[@]}" -c phase4/entry.c -o "$b/$target.o"
    ld.lld -static -T phase4/layout.ld --gc-sections --build-id=none -N "${objs[@]}" "$b/$target.o" -o "$b/$target.elf"
    test -z "$(llvm-nm -u "$b/$target.elf")"
    llvm-readelf -r "$b/$target.o" "${objs[@]:1}" > "$b/$target.reloc"
    if grep -q 'ABS64' "$b/$target.reloc"; then echo 'Unexpected absolute address'; exit 1; fi
done
llvm-objcopy -O binary "$b/qemu.elf" "$b/qemu.bin"
llvm-nm "$b/b4q-plan.elf" > "$b/b4q-plan.symbols"
if grep -E 'DarwinEnter|test_ufs|ufs_write' "$b/b4q-plan.symbols"; then exit 1; fi
echo 'PASS AArch64 ELF x2: b4q-plan (no jump), QEMU (DarwinEnter)'
clang -Wl,-dead_strip -g -O1 -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=all \
    "${inc[@]}" phase4/{board,launch,host}.c "$f"/{fdt,fdt_ro,fdt_addresses,fdt_check}.c -o "$b/host"
for variant in qemu b4q-reference; do
    dtc -I dts -O dtb -o "$b/$variant.dtb" "phase4/$variant.dts"
done
