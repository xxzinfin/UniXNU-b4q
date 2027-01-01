#!/bin/bash
# Standalone local client. Does not use root, starts no network ADB server.
set -euo pipefail
cd "$(dirname "$0")/../sources/scrcpy/scrcpy-macos-aarch64-v5.2"
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
export ADB=/opt/homebrew/bin/adb
export SCRCPY_SERVER_PATH="$PWD/scrcpy-server"
unset ANDROID_SERIAL ADB_SERVER_SOCKET ANDROID_ADB_SERVER_ADDRESS ANDROID_ADB_SERVER_PORT
if ! shasum -a 256 -c --quiet <<'SUMS'
93905a5daf1f66a895fedc89bebf206a2a9d0accdd91dec5e1dd9072939806a8  scrcpy
24c077cb675b72adfa759e9d46a561585201a999fba172e196de85c71aae7e56  scrcpy-server
SUMS
then
    echo "scrcpy 5.2 校验失败，已停止。"; exit 1
fi
if [[ "$("$ADB" -d shell -T getprop ro.product.device 2>/dev/null || true)" != b4q ]]; then
    echo "请用 USB 数据线连接这台 Flip4，解锁并允许 USB 调试。只连接一台 ADB 手机。"; exit 1
fi
serial=$("$ADB" -d get-serialno)
if [[ "$("$ADB" -s "$serial" shell -T getprop ro.product.device)" != b4q ]]; then exit 1; fi
if ! "$ADB" -s "$serial" shell -T 'test ! -e /data/local/tmp/scrcpy-server.jar'; then
    echo "检测到已有 scrcpy 临时文件。请先关闭其他投屏窗口。"; exit 1
fi
opts=(--serial="$serial" --no-audio --no-clipboard-autosync --no-power-on --no-terminal-title --max-fps=60 --video-bit-rate=10M --video-codec=h264)
case "$1" in
    second)
        opts+=(--new-display=1920x1080/240 --window-title="Flip4 • 1080p 副屏" --window-width=1152)
        echo "创建独立副屏。若没有可操作的桌面，关闭后使用主屏镜像入口。"
        ;;
    mirror)
        opts+=(--display-id=0 --window-title="Flip4 • 主屏镜像" --max-size=1920)
        echo "将显示手机主屏。请留意屏幕中的个人内容。"
        ;;
    check)
        opts+=(--new-display=1920x1080/240 --no-control --render-driver=software --time-limit=6 --print-fps)
        export SDL_VIDEODRIVER=dummy SDL_VIDEO_DRIVER=dummy
        ;;
    *) exit 2 ;;
esac
echo "关闭窗口即可退出。声音保留在手机上。"
exec ./scrcpy "${opts[@]}"
