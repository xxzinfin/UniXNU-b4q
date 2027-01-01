#!/bin/bash
# Compile the platform bootstrap against XNU itself. This intentionally lacks a
# prelink stage, private Apple system inputs, and any signing/deployment steps.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
w=$(cat build/4ef/sdkdir)
test -x "$w/.deps/iig"
export KERNEL_SDKROOT="$w/.deps/sdk"
export XNU_AVAILABILITY_PL="$KERNEL_SDKROOT/usr/local/libexec/availability.pl"
u=$PWD/sources/UniXNU-core
sdk=${1:-iphoneos}
if [ "$sdk" = macosx ]; then
    cmp -s "$u/scripts/linux/TargetConditionals.h" "$KERNEL_SDKROOT/usr/local/include/TargetConditionals.h" || cp "$u/scripts/linux/TargetConditionals.h" "$KERNEL_SDKROOT/usr/local/include/"
else
    xcrun --sdk iphoneos --show-sdk-path
fi
libs=$KERNEL_SDKROOT/usr/local/lib/kernel
extra=()
if [[ "${2:-}" = link ]]; then
    cp build/4ef/platform/lib{ArmDTPlatform,ArmCpu}.a "$libs/"
    extra+=("XNU_EXTERNAL_KERNEL_ARCHIVES=$libs/libArmDTPlatform.a $libs/libArmCpu.a")
    extra+=("LD_KERNEL_ARCHIVES=-L$libs -lfirehose_kernel -Wl,-force_load,$libs/libArmDTPlatform.a -Wl,-force_load,$libs/libArmCpu.a")
fi
make -C "$w" build ${extra[@]+"${extra[@]}"} SDKROOT="$sdk" PLATFORM=iPhoneOS ARCH_CONFIGS=ARM64 MACHINE_CONFIGS=BCM2837 KERNEL_CONFIGS=DEVELOPMENT \
    ARCH_STRING_FOR_CURRENT_MACHINE_CONFIG=arm64e LARGE_MEMORY_DEFINE=-UARM_LARGE_MEMORY \
    ARM64_LINK_ADDR=0xfffffff007004000 ARM64_PLKSEG_ADDR=0xfffffff004004000 \
    DEPLOYMENT_TARGET_FLAGS="-miphoneos-version-min=27.0 -DXNU_TARGET_OS_OSX" \
    DEPLOYMENT_LINKER_FLAGS="-Wl,-ios_version_min,27.0" \
    RC_DARWIN_KERNEL_VERSION=25.5.0 RC_ProjectSourceVersion=12377.121.6 \
    MAKEJOBS=-j4 OBJROOT="$w/BUILD/kernel-$sdk" SYMROOT="$w/BUILD/sym-$sdk" DSTROOT="$w/BUILD/dst-$sdk" \
    IIG="$w/.deps/iig" MIGCOM=/Library/Developer/CommandLineTools/usr/libexec/migcom \
    MEMORY_SIZE=8589934592 SYSCTL_HW_PHYSICALCPU=4 SYSCTL_HW_LOGICALCPU=4 BUILD_DSYM=0 BUILD_WERROR=0 BUILD_LTO=0 BOUND_CHECKS=0 \
    CFLAGS_EXTRA="-DXNU_ARM64_16K_PAGES=1 -Wno-everything" start.o_SFLAGS_ADD=-DXNU_NATIVE_ARCH_TIMER=1
