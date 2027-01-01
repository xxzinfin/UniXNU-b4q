#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
b=build/4ef
w=$(cat "$b/sdkdir")
d="$w/BUILD/kernel-macosx/DEVELOPMENT_ARM64_BCM2837"
mkdir -p "$b/kernel"
cp "$d"/mach.development.bcm2837{,.unstripped.noctf} "$d/link.filelist" "$b/kernel/"
cd "$b/kernel"
k=mach.development.bcm2837.unstripped.noctf
file "$k"
nm -u "$k" > undefined.txt
test ! -s undefined.txt
nm "$k" > symbols.txt
for sym in _armcpu_registered _SecureDTInit ArmDTPlatform _start_first_cpu; do grep -m1 "$sym" symbols.txt; done
shasum -a 256 mach.development.bcm2837* > SHA256SUMS
