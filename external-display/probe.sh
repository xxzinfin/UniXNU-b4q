#!/system/bin/sh
# B4Q read-only USB/DRM observer. All output confined to a temporary directory.
umask 077
export PATH=/system/bin:/vendor/bin
cd "$1" || exit 1
[ "$(getprop ro.product.device)" = b4q ] || exit 2
readval() {
    [ -r "$2" ] || return 0
    v=
    IFS= read -r v < "$2" || [ -n "$v" ] || return 0
    printf '%s=%s;' "$1" "$v"
}
sample() {
    for key in data_role power_role power_operation_mode; do
        readval "$key" "/sys/class/typec/port0/$key"
    done
    [ ! -d /sys/class/typec/port0-partner ] || printf 'partner=1;'
    for dir in /sys/class/typec/port0.* /sys/class/typec/port0-partner.*; do
        readval "${dir##*/}.svid" "$dir/svid"
        readval "${dir##*/}.active" "$dir/active"
    done
    for key in state usbpd_type cc_pin_status; do
        readval "$key" "/sys/class/sec/ccic/$key"
    done
    for key in support otg_speed gadget_speed; do
        readval "$key" "/sys/class/usb_notify/usb_control/$key"
    done
    readval accessory /sys/class/sec/switch/attached_dev
    for dir in /sys/class/drm/card*-*; do
        readval "${dir##*/}" "$dir/status"
        case "$dir" in *-DP-*|*-HDMI-*) readval enabled "$dir/enabled"; readval mode "$dir/modes";; esac
    done
}
events() {
    dmesg | awk -v since="$start" '
    { t=$1=="[" ? $2 : substr($1,2); sub(/\]$/, "", t); if ((t+0)<since) next
      s=tolower($0)
      if (s ~ /(b4qdp|dp_display|dp_altmode|dp_aux|dp_link|dp_hpd|dp_configur|dp_pin|dp_status|secdp|displayport|alt_mode|alternate.mode|usbdp|dp.connect|dp.support|svid|discover.mode|vdm_process|vdm_response|dp_bridge|dp_encoder|typec_manager.*(dp|alt)|pdic.*(altmode|vdm|hpd)|drm.*(dpcd|edid))/ && s !~ /(ic_alt_mode=|print_reg_log|serial|imei|edid dump|[0-9a-f]{16})/) print substr($0,1,240)
    }' | tail -400 > events.tmp
    # The device kernel ring buffer can roll over within seconds.
    awk '!seen[$0]++' events events.tmp | head -3000 > archive.tmp
    mv archive.tmp events
    rm -f events.tmp
}
read start rest </proc/uptime
echo "start=$start" > changes
: > events
last=-
i=0
while [ "$i" -lt 300 ] && [ ! -f finish ]; do
    read now rest </proc/uptime
    state=$(sample 2>/dev/null)
    if [ "$state" != "$last" ]; then
        echo "$now $state" >> changes
        last="$state"
    fi
    if [ $((i%4)) -eq 0 ]; then events; echo "$now" > heartbeat; fi
    i=$((i+1))
    sleep 1
done
events
echo "done" >> changes
