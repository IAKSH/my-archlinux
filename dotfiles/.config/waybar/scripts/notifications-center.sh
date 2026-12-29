#!/usr/bin/env bash
# 通知中心：以当前通知 + mako 历史作为列表，用 hyprlauncher(替代 fuzzel) 挑选展示
set -euo pipefail

history=$(python3 - <<'PY'
import json
import subprocess


def get_notifications(command):
    try:
        result = subprocess.run(
            ["makoctl", command, "-j"],
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if result.returncode != 0 or not result.stdout.strip():
        return []
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def field(entry, key, default=""):
    value = entry.get(key, default)
    # 兼容旧版 mako 的 {"data": "..."} 结构
    if isinstance(value, dict):
        value = value.get("data", default)
    return value if value not in (None, "") else default


lines = []
seen_ids = set()
for command in ("list", "history"):
    for entry in get_notifications(command):
        if not isinstance(entry, dict):
            continue
        nid = entry.get("id")
        if nid is not None:
            if nid in seen_ids:
                continue
            seen_ids.add(nid)
        app = field(entry, "app_name", "未知应用")
        summary = field(entry, "summary")
        if summary:
            lines.append(f"{app}：{summary}")

print("\n".join(lines), end="")
PY
)

[ -z "$history" ] && exit 0

printf '%s\n' "$history" | hyprlauncher --dmenu --quiet 2>/dev/null || true
