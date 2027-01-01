#!/bin/bash
# Follow the single-source libfirehose_kernel recipe in UniXNU scripts/build-firehose.sh.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
b=build/4ef
w=$(cat "$b/sdkdir")
s=$w/.deps/sdk
d=sources/libdispatch
h=$s/System/Library/Frameworks/Kernel.framework
l=$s/usr/local/lib/kernel
mkdir -p "$l" "$s/usr/local/include/kernel/os"
cp sources/UniXNU-core/scripts/linux/TargetConditionals.h "$s/usr/local/include/"
clang -target arm64e-apple-ios27.0 -isysroot "$s" -std=gnu11 -Os -g -mkernel -nostdinc -Wno-packed \
    -DKERNEL=1 -DDISPATCH_USE_DTRACE=0 -DOS_ATOMIC_CONFIG_MEMORY_ORDER_DEPENDENCY=1 \
    -DOS_ATOMIC_CONFIG_STARVATION_FREE_ONLY=0 -I"$d" -I"$h/PrivateHeaders" -I"$h/Headers" \
    -I"$s/usr/local/include/os" -I"$s/usr/local/include/firehose" -I"$s/usr/include" \
    -I"$s/usr/local/include" -I"$w/EXTERNAL_HEADERS" -isystem "$(clang -print-resource-dir)/include" \
    -c "$d/src/firehose/firehose_buffer.c" -o "$b/firehose_buffer.o"
xcrun libtool -static -o "$l/libfirehose_kernel.a" "$b/firehose_buffer.o"
cp "$l/libfirehose_kernel.a" "$b/platform/"
cp "$s/usr/local/include/os/firehose_buffer_private.h" "$s/usr/local/include/kernel/os/"
file "$b/firehose_buffer.o"
