#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
b=build/4ef
u=$PWD/sources/UniXNU-core
w=$(mktemp -d /private/tmp/b4q-sdk.XXXXXX)
echo "$w" > "$b/sdkdir"
tar -xzf "$b/downloads/xnu.tar.gz" --strip-components 1 -C "$w"
cp -R sources/XNU-8796/TrustCache "$w/EXTERNAL_HEADERS/"
for patch in bcm2837-machine-config local-availability kernel-sdk-root apple-only-cpu-tunables non-apple-cache-monitor native-pac-keys no-apple-cpu-counters native-arm-pan arm64-bcm2837-16k-option public-entitlements-header public-entitlements-v2-header source-machine-layer apple-only-core-type public-pmap-sart public-pmap-without-monitor public-missing-definitions optional-kernel-support-archive armvirt-platform-personality external-archive-dependencies; do
    git -C "$w" apply "$u/patches/xnu-12377/$patch.patch"
done
git -C "$w" apply "$u/profiles/os/macos-27.3-26C5035r/patches/xnu-12377/macos-machine-config.patch"
git -C "$w" apply "$u/profiles/os/macos-27.3-26C5035r/patches/xnu-12377/macos-target-kernel.patch"
export KERNEL_SDKROOT="$w/.deps/sdk"
export XNU_AVAILABILITY_PL="$KERNEL_SDKROOT/usr/local/libexec/availability.pl"
mkdir -p "$w/.deps/AvailabilityVersions"
tar -xzf "$b/downloads/AvailabilityVersions.tar.gz" --strip-components 1 -C "$w/.deps/AvailabilityVersions"
make -C "$w/.deps/AvailabilityVersions" install -j4 OBJROOT="$w/.deps/obj" SYMROOT="$w/.deps/obj" DSTROOT="$KERNEL_SDKROOT" CMAKE="$(command -v cmake)" NINJA="$(command -v ninja)"
priv="$KERNEL_SDKROOT/System/Library/Frameworks/Kernel.framework/Versions/A/PrivateHeaders"
mkdir -p "$KERNEL_SDKROOT/usr/local/include/os" "$priv/platform"
cp -R sources/libplatform/include/ sources/libplatform/private/ "$KERNEL_SDKROOT/usr/local/include/"
cp -R sources/libplatform/private/platform/ "$priv/platform/"
for file in sources/libdispatch/os/*.h; do
    unifdef -DKERNEL=1 -DOS_FIREHOSE_SPI=1 -DOS_VOUCHER_ACTIVITY_SPI_TYPES=1 -UOS_VOUCHER_ACTIVITY_SPI "$file" > "$KERNEL_SDKROOT/usr/local/include/os/${file##*/}" || test $? -eq 1
done
llvm=/opt/homebrew/opt/llvm
clang++ -std=c++17 -O1 -I"$llvm/include" sources/iig-port/iig.cpp -L"$llvm/lib" -Wl,-rpath,"$llvm/lib" -lclang -o "$w/.deps/iig"
make -C "$w" installhdrs IIG="$w/.deps/iig" SDKROOT=macosx ARCH_CONFIGS=ARM64 MACHINE_CONFIGS=BCM2837 KERNEL_CONFIGS=DEVELOPMENT \
    RC_DARWIN_KERNEL_VERSION=25.5.0 RC_ProjectSourceVersion=12377.121.6 \
    MAKEJOBS=-j4 OBJROOT="$w/BUILD/obj" SYMROOT="$w/BUILD/sym" DSTROOT="$KERNEL_SDKROOT" \
    PLATFORM=MacOSX MIGCOM=/Library/Developer/CommandLineTools/usr/libexec/migcom \
    MEMORY_SIZE=8589934592 SYSCTL_HW_PHYSICALCPU=4 SYSCTL_HW_LOGICALCPU=4 BUILD_DSYM=0
mkdir -p "$b/sdk"
cp -Rf "$KERNEL_SDKROOT/" "$b/sdk/"
echo 'PASS XNU 12377.121.6 kernel headers (MacOSX bootstrap)'
