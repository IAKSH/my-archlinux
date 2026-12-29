#!/usr/bin/env bash
# 电池状态（JSON）。仅在存在电池设备时由 exec-if 触发，台式机自动隐藏。
dir=$(echo /sys/class/power_supply/BAT* 2>/dev/null | tr ' ' '\n' | sed -n '1p')
[ -n "$dir" ] && [ -e "$dir/capacity" ] || exit 1

cap=$(cat "$dir/capacity" 2>/dev/null || echo 0)
status=$(cat "$dir/status" 2>/dev/null || echo Unknown)

[ "$cap" -lt 0 ] && cap=0
[ "$cap" -gt 100 ] && cap=100

if [ "$status" = "Charging" ] || [ "$status" = "Full" ]; then
    base_cls="charging"
elif [ "$cap" -le 20 ]; then
    base_cls="critical"
else
    base_cls="normal"
fi

if [ -e "/tmp/waybar-hardware-collapsed-$(id -u)" ]; then
    cls="[\"$base_cls\", \"collapsed\"]"
else
    cls="[\"$base_cls\"]"
fi

printf '{"text":"%s%%","class":%s,"tooltip":"电量 %s%% · 状态 %s"}\n' \
    "$cap" "$cls" "$cap" "$status"
