"""How strong is this computer right now? Decides how many browsers draw at the same time.

A cloud computer or container may be allowed less than the machine has, so Linux limits (cgroups) are read too."""

import ctypes
import os
import re
import subprocess
import sys

EACH = 1.5  # GB of memory one browser with its video encoder needs, measured on a Mac


def number(path):
    """The first number in a small system file. None when the file is missing or says max."""
    try:
        with open(path, encoding="utf-8") as f:
            return int(f.read().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def cores():
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 2
    try:
        with open("/sys/fs/cgroup/cpu.max", encoding="utf-8") as f:
            quota, period = f.read().split()
            n = min(n, max(1, round(int(quota) / int(period))))
    except (OSError, ValueError):
        pass
    return n


def linux_memory(meminfo="/proc/meminfo", group="/sys/fs/cgroup"):
    """Free bytes: what the machine can still give, or what is left under the limit of a container."""
    with open(meminfo, encoding="utf-8") as f:
        free = int(re.search(r"MemAvailable:\s+(\d+)", f.read())[1]) * 1024
    for limit, used in (("memory.max", "memory.current"), ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes")):
        top, now = number(f"{group}/{limit}"), number(f"{group}/{used}")
        if top is not None and now is not None:
            free = min(free, max(0, top - now))
    return free


def mac_memory():
    said = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    page = int(re.search(r"page size of (\d+)", said)[1])
    return page * sum(int(re.search(rf"Pages {kind}:\s+(\d+)", said)[1]) for kind in ("free", "inactive", "speculative", "purgeable"))


def windows_memory():
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in ("total", "free", "page_total", "page_free", "virtual", "virtual_free", "extended")
        ]

    status = Status(length=ctypes.sizeof(Status))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.free


def free_memory():
    """GB of memory that programs can still get. None when this computer does not say."""
    try:
        return {"darwin": mac_memory, "win32": windows_memory}.get(sys.platform, linux_memory)() / 1e9
    except (OSError, TypeError, ValueError, AttributeError):
        return None


def workers():
    """How many browsers draw at once: one for every three cores and every 1.5 GB of free memory, at least one, at most four.

    FILM_WORKERS=1 is the gentlest."""
    wanted = os.environ.get("FILM_WORKERS", "")
    if wanted.isdigit():
        return max(1, int(wanted))
    free = free_memory()
    return max(1, min(4, cores() // 3, 4 if free is None else int(free / EACH)))
