#!/bin/bash
# Replay the real IOPlatformExpert compilation record with the pinned UniXNU driver builder.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export UNIXNU_XNU_ARCH=arm64e UNIXNU_IOS_VERSION=27.0 ZERO_AR_DATE=1
b=build/4ef
w=$(cat "$b/sdkdir")
t="$w/.deps/driver-build"
r=DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT/IOPlatformExpert.cpo.json
mkdir -p "$t/.cache" "$t/scripts" "$t/drivers" "$t/build/xnu/ios-obj/$(dirname "$r")"
cp sources/UniXNU-core/scripts/{build-arm-driver,kernel_target}.py "$t/scripts/"
# This diagnostic option is unavailable on Apple Clang 17. Keep -Werror.
sed -i '' "s/'-Wno-unnecessary-virtual-specifier', //g" "$t/scripts/build-arm-driver.py"
cp sources/UniXNU-core/components.toml "$t/"
cp "$w/BUILD/kernel-macosx/$r" "$t/build/xnu/ios-obj/$r"
if [ ! -e "$t/.cache/xnu-work" ]; then ln -s "$w" "$t/.cache/xnu-work"; fi
for name in ArmDTPlatform ArmCpu; do
    mkdir -p "$t/drivers/$name"
    cp sources/"$name"/*.cpp "$t/drivers/$name/"
    if [ "$name" = ArmCpu ]; then cp sources/ArmCpu/*.h "$t/drivers/ArmCpu/"; fi
    if [ "$name" = ArmCpu ]; then python3 -B phase4/ef/early_cpu.py "$t/drivers/ArmCpu/ArmCpu.cpp"; fi
    python3 -B "$t/scripts/build-arm-driver.py" "$name"
done
mkdir -p "$b/platform"
cp "$t/build/armdt-platform/"{libArmDTPlatform.a,ArmDTPlatform.o} "$t/build/armcpu/"{libArmCpu.a,ArmCpu.o} "$b/platform/"
cp "$t/build/xnu/ios-obj/$r" "$b/platform/"
