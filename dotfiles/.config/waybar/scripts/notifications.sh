#!/usr/bin/env bash
# 通知中心指示器：统计当前通知 + mako 历史记录，并展示在 Waybar 中
exec python3 - <<'PY'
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


summaries = []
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
        summary = field(entry, "summary")
        if summary:
            summaries.append(str(summary))

count = len(summaries)
text = "<span rise='-1.2pt'></span>"
if count > 0:
    cls = "has-notifications"
    tooltip = "\n".join(summaries) + "\n---\n左键：查看通知\n右键：清除记录"
else:
    cls = "none"
    tooltip = "无通知\n---\n左键：查看通知\n右键：清除记录"

print(json.dumps({"text": text, "class": cls, "tooltip": tooltip}, ensure_ascii=False))
PY
