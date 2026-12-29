#!/usr/bin/env python3
"""Waybar 硬件监控脚本。

用法：hardware.py <cpu|gpu|vram|ram>
输出 Waybar 自定义模块的 JSON。
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import time


def read_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def to_float(value):
    try:
        return float(str(value).split()[0])
    except (TypeError, ValueError, IndexError):
        return None


COLLAPSE_STATE = f"/tmp/waybar-hardware-collapsed-{os.getuid()}"


def emit(text, tooltip, cls=""):
    data = {"text": text, "tooltip": tooltip}
    if os.path.exists(COLLAPSE_STATE):
        cls = f"{cls} collapsed".strip()
    if cls:
        data["class"] = cls
    print(json.dumps(data, ensure_ascii=False))


def usage_bar(percent, width=4):
    percent = max(0.0, min(100.0, percent))
    filled = int(round(percent / 100 * width))
    return "█" * filled + "░" * (width - filled)


def fmt_freq_mhz(mhz):
    if mhz is None:
        return "--"
    if mhz >= 1000:
        return f"{mhz / 1000:.1f}GHz"
    return f"{mhz:.0f}MHz"


def fmt_mib(value):
    if value is None:
        return "--"
    if value >= 1024:
        return f"{value / 1024:.1f}".rstrip("0").rstrip(".") + "G"
    return f"{value:.0f}M"


# ---------- CPU ----------

def cpu_usage():
    def snapshot():
        line = read_file("/proc/stat").splitlines()[0]
        vals = [int(x) for x in line.split()[1:]]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        return sum(vals), idle

    total1, idle1 = snapshot()
    time.sleep(0.15)
    total2, idle2 = snapshot()
    dt = total2 - total1
    if dt <= 0:
        return 0.0
    return max(0.0, min(100.0, (1 - (idle2 - idle1) / dt) * 100))


def cpu_freq_mhz():
    vals = []
    for path in glob.glob("/sys/devices/system/cpu/cpufreq/policy*/scaling_cur_freq"):
        value = read_file(path)
        if value.isdigit():
            vals.append(int(value) / 1000.0)
    if vals:
        return sum(vals) / len(vals)

    mhz = []
    for line in read_file("/proc/cpuinfo").splitlines():
        if line.startswith("cpu MHz"):
            value = to_float(line.split(":", 1)[1])
            if value is not None:
                mhz.append(value)
    return sum(mhz) / len(mhz) if mhz else 0.0


def cpu_temp():
    # 优先使用 coretemp 的 Package 温度
    for hwmon in glob.glob("/sys/class/hwmon/hwmon*"):
        if read_file(os.path.join(hwmon, "name")) != "coretemp":
            continue
        for label_path in glob.glob(os.path.join(hwmon, "temp*_label")):
            label = read_file(label_path).lower()
            if "package" in label:
                value = to_float(read_file(label_path.replace("_label", "_input")))
                if value is not None:
                    return value / 1000.0
        for input_path in sorted(glob.glob(os.path.join(hwmon, "temp*_input"))):
            value = to_float(read_file(input_path))
            if value is not None:
                return value / 1000.0

    # 回退到 thermal_zone
    for zone in glob.glob("/sys/class/thermal/thermal_zone*"):
        ztype = read_file(os.path.join(zone, "type")).lower()
        if any(key in ztype for key in ("x86_pkg_temp", "cpu", "acpitz")):
            value = to_float(read_file(os.path.join(zone, "temp")))
            if value is not None:
                return value / 1000.0
    return None


def handle_cpu(_args):
    usage = cpu_usage()
    freq = cpu_freq_mhz()
    temp = cpu_temp()

    bar = usage_bar(usage)
    freq_s = fmt_freq_mhz(freq)
    temp_short = f"{temp:.0f}°" if temp is not None else "--"
    temp_tip = f"{temp:.0f}°C" if temp is not None else "--"

    emit(
        f"{bar} {freq_s} {temp_short}",
        f"CPU 使用率：{usage:.0f}%\nCPU 频率：{freq_s}\nCPU 温度：{temp_tip}",
    )


# ---------- NVIDIA GPU ----------

def nvidia_query(fields):
    smi = shutil.which("nvidia-smi")
    if not smi and os.path.exists("/usr/sbin/nvidia-smi"):
        smi = "/usr/sbin/nvidia-smi"
    if not smi:
        return None
    try:
        result = subprocess.run(
            [smi, f"--query-gpu={fields}", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    if not lines:
        return None
    return [part.strip() for part in lines[0].split(",")]


def handle_gpu(_args):
    vals = nvidia_query("utilization.gpu,temperature.gpu,clocks.current.graphics")
    if not vals or len(vals) < 3:
        emit("--", "未检测到 NVIDIA GPU")
        return

    util = to_float(vals[0])
    temp = to_float(vals[1])
    clock = to_float(vals[2])

    util_s = f"{util:.0f}%" if util is not None else "--"
    bar = usage_bar(util) if util is not None else "░░░░"
    temp_short = f"{temp:.0f}°" if temp is not None else "--"
    temp_tip = f"{temp:.0f}°C" if temp is not None else "--"
    clock_s = fmt_freq_mhz(clock)

    emit(
        f"{bar} {clock_s} {temp_short}",
        f"GPU 使用率：{util_s}\nGPU 频率：{clock_s}\nGPU 温度：{temp_tip}",
    )


def handle_vram(_args):
    vals = nvidia_query("memory.used,memory.total,clocks.current.memory")
    if not vals or len(vals) < 3:
        emit("--", "未检测到 NVIDIA GPU")
        return

    used = to_float(vals[0])
    total = to_float(vals[1])
    clock = to_float(vals[2])

    used_s = fmt_mib(used)
    total_s = fmt_mib(total)
    clock_s = fmt_freq_mhz(clock)
    pct = used / total * 100 if used is not None and total else None
    bar = usage_bar(pct) if pct is not None else "░░░░"
    pct_s = f"{pct:.0f}%" if pct is not None else "--"

    emit(
        f"{bar} {used_s} {clock_s}",
        f"显存使用量：{used_s if used is None else f'{used:.0f} MiB'} / "
        f"{total_s if total is None else f'{total:.0f} MiB'} ({pct_s})\n"
        f"显存频率：{clock_s}",
    )


# ---------- RAM ----------

def handle_ram(_args):
    info = {}
    for line in read_file("/proc/meminfo").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        parts = value.split()
        if parts and parts[0].isdigit():
            info[key] = int(parts[0])

    total_kb = info.get("MemTotal", 0)
    avail_kb = info.get("MemAvailable", 0)
    if total_kb <= 0:
        emit("--", "无法读取内存信息")
        return

    used_kb = max(0, total_kb - avail_kb)
    used_gib = used_kb / 1024 / 1024
    total_gib = total_kb / 1024 / 1024
    pct = used_kb / total_kb * 100
    bar = usage_bar(pct)

    emit(
        f"{bar} {used_gib:.1f}G",
        f"内存使用量：{used_gib:.1f} GiB / {total_gib:.1f} GiB ({pct:.0f}%)",
    )


HANDLERS = {
    "cpu": handle_cpu,
    "gpu": handle_gpu,
    "vram": handle_vram,
    "ram": handle_ram,
}


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    handler = HANDLERS.get(mode)
    if handler is None:
        print(f"用法：{sys.argv[0]} <{'|'.join(HANDLERS)}>", file=sys.stderr)
        return 1
    handler(sys.argv[2:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
