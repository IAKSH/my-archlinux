#!/usr/bin/env bash
# 屏幕亮度（JSON）。仅在存在背光设备时由 exec-if 触发，台式机自动隐藏。
dir=$(echo /sys/class/backlight/* 2>/dev/null | tr ' ' '\n' | sed -n '1p')
[ -n "$dir" ] || exit 1

cur=$(cat "$dir/brightness" 2>/dev/null || echo 0)
max=$(cat "$dir/max_brightness" 2>/dev/null || echo 1)
[ "$max" -le 0 ] && max=1

pct=$(( cur * 100 / max ))
[ "$pct" -lt 0 ] && pct=0
[ "$pct" -gt 100 ] && pct=100

state="/tmp/waybar-hardware-collapsed-$(id -u)"
if [ -e "$state" ]; then
    cls='["screen", "collapsed"]'
else
    cls='["screen"]'
fi

printf '{"text":"%s%%","class":%s,"tooltip":"屏幕亮度 %s%%"}\n' \
    "$pct" "$cls" "$pct"
