#!/usr/bin/env bash
# 切换硬件信息折叠状态：默认展开，点击图标后收起；只刷新模块内容，不重启 Waybar
set -euo pipefail

state="/tmp/waybar-hardware-collapsed-$(id -u)"

if [ -e "$state" ]; then
    rm -f "$state"
else
    : > "$state"
fi

pkill -RTMIN+9 -x waybar 2>/dev/null || true
