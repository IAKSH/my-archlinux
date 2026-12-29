#!/usr/bin/env bash
# 时间与日期（JSON）：栏内显示日期时间，tooltip 显示英文星期与时区
exec python3 - <<'PY'
import datetime
import json
import os

now = datetime.datetime.now().astimezone()
weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
weekday = weekdays[now.weekday()]

# 时区名称：优先 /etc/localtime 指向的 IANA 时区名
zone = ""
try:
    realtime = os.path.realpath("/etc/localtime")
    if "/zoneinfo/" in realtime:
        zone = realtime.split("/zoneinfo/", 1)[1]
except OSError:
    pass
if not zone:
    try:
        with open("/etc/timezone", "r", encoding="utf-8") as f:
            zone = f.read().strip()
    except OSError:
        pass
if not zone:
    zone = now.tzname() or "Local"

raw_offset = now.strftime("%z")
if len(raw_offset) == 5:
    offset = f"UTC{raw_offset[:3]}:{raw_offset[3:]}"
else:
    offset = raw_offset or "UTC"

text = now.strftime("%m/%d %H:%M")
tooltip = (
    f"{now.strftime('%Y/%m/%d')} {weekday}\n"
    f"时区：{zone} ({offset})\n"
    "---\n"
    "左键：打开时钟\n"
    "右键：打开日历"
)
print(json.dumps({"text": text, "tooltip": tooltip}, ensure_ascii=False))
PY
