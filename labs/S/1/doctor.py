"""Show what this PC can run. Usage: uv run python S/1/doctor.py"""
import ctypes
import os
import platform
import shutil
import subprocess


def memory_gb() -> tuple[float, float]:
    """Total and available RAM."""
    if platform.system() == "Windows":
        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in ("total", "avail", "tp", "ap", "tv", "av", "ax")
            ]
        status = Status(length=ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.total / 2**30, status.avail / 2**30
    page = os.sysconf("SC_PAGE_SIZE")
    return os.sysconf("SC_PHYS_PAGES") * page / 2**30, os.sysconf("SC_AVPHYS_PAGES") * page / 2**30


def version(command: str) -> str:
    if not shutil.which(command):
        return "НЕ НАЙДЕН"
    result = subprocess.run([command, "--version"], capture_output=True, text=True, timeout=30)
    return (result.stdout or result.stderr).strip().splitlines()[0]


if __name__ == "__main__":
    total, free = memory_gb()
    print(f"RAM всего:     {total:.1f} ГБ")
    print(f"RAM свободно:  {free:.1f} ГБ")
    print(f"Потоков CPU:   {os.cpu_count()}")
    for name in ("uv", "git", "code", "docker"):
        print(f"{name + ':':<14} {version(shutil.which(name) or name)}")
