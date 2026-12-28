"""Bilgisayarın durumu: sıcaklık, bellek, fan. Linux'ta /sys ve /proc, Mac ve Windows'ta psutil okunur."""
import glob
from pathlib import Path


def _read(p):
    try:
        return Path(p).read_text().strip()
    except OSError:
        return None


def stats() -> dict:
    temps = {}
    for z in glob.glob("/sys/class/thermal/thermal_zone*"):
        name, t = _read(z + "/type"), _read(z + "/temp")
        if name and t and t.lstrip("-").isdigit():
            temps[name] = round(int(t) / 1000, 1)
    mem = {}
    for line in (_read("/proc/meminfo") or "").splitlines():
        k, v = line.split(":", 1)
        mem[k] = int(v.split()[0]) // 1024
    fan = None
    for p in glob.glob("/sys/devices/platform/pwm-fan/hwmon/hwmon*/pwm1"):
        v = _read(p)
        fan = round(int(v) * 100 / 255) if v and v.isdigit() else None
    rpm = next((int(v) for p in glob.glob("/sys/class/hwmon/hwmon*/rpm") if (v := _read(p)) and v.isdigit()), None)
    if not mem:
        try:
            import psutil
            v = psutil.virtual_memory()
            mem = {"MemTotal": v.total >> 20, "MemAvailable": v.available >> 20}
        except ImportError:
            pass
    load = (_read("/proc/loadavg") or "0").split()[0]
    return {
        "temp_c": max(temps.values()) if temps else None,
        "temps": temps,
        "mem_total_mb": mem.get("MemTotal"),
        "mem_used_mb": (mem["MemTotal"] - mem["MemAvailable"]) if "MemAvailable" in mem else None,
        "fan_percent": fan,
        "fan_rpm": rpm,
        "load": float(load),
    }
