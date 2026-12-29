#!/usr/bin/env bash
# 清除当前通知和 mako 历史记录（不重启 mako）
set -euo pipefail

# 清除当前显示的通知，且不写入历史
makoctl dismiss --all --no-history >/dev/null 2>&1 || true

# 逐条从历史恢复后立即丢弃，清空历史缓冲
for _ in $(seq 1 100); do
    count=$(makoctl history -j 2>/dev/null | python3 -c '
import sys, json
try:
    print(len(json.load(sys.stdin)))
except Exception:
    print(0)
' 2>/dev/null || echo 0)
    [ "$count" -gt 0 ] || break
    makoctl restore >/dev/null 2>&1 || break
    makoctl dismiss --no-history >/dev/null 2>&1 || true
done

pkill -RTMIN+9 -x waybar 2>/dev/null || true
