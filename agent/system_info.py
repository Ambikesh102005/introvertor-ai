"""
System Information Module - Gathers OS, hardware, and user information.
"""

import os
import platform
import subprocess
import socket
import getpass
from datetime import datetime


def get_os_info():
    """Get detailed operating system information."""
    info = {
        "system": platform.system(),
        "node_name": platform.node(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "platform": platform.platform(),
    }
    return info


def get_uptime():
    """Get system uptime."""
    try:
        with open("/proc/uptime", "r") as f:
            uptime_seconds = float(f.readline().split()[0])
        days = int(uptime_seconds // 86400)
        hours = int((uptime_seconds % 86400) // 3600)
        minutes = int((uptime_seconds % 3600) // 60)
        return f"{days}d {hours}h {minutes}m"
    except FileNotFoundError:
        return "N/A (not Linux)"


def get_current_user():
    """Get current user and privilege info."""
    info = {
        "username": getpass.getuser(),
        "uid": os.getuid() if hasattr(os, "getuid") else "N/A",
        "gid": os.getgid() if hasattr(os, "getgid") else "N/A",
        "home": os.path.expanduser("~"),
        "is_root": os.getuid() == 0 if hasattr(os, "getuid") else False,
    }
    return info


def get_hostname_info():
    """Get hostname and IP information."""
    hostname = socket.gethostname()
    try:
        ip_address = socket.gethostbyname(hostname)
    except socket.gaierror:
        ip_address = "N/A"
    return {"hostname": hostname, "ip_address": ip_address}


def get_disk_usage(path="/"):
    """Get disk usage for a given path."""
    try:
        stat = os.statvfs(path)
        total = stat.f_blocks * stat.f_frsize
        free = stat.f_bfree * stat.f_frsize
        used = total - free
        percent = (used / total) * 100 if total > 0 else 0
        return {
            "path": path,
            "total_gb": round(total / (1024**3), 2),
            "used_gb": round(used / (1024**3), 2),
            "free_gb": round(free / (1024**3), 2),
            "percent_used": round(percent, 1),
        }
    except (OSError, AttributeError):
        return {"path": path, "error": "Could not get disk usage"}


def get_memory_info():
    """Get memory usage information from /proc/meminfo."""
    try:
        mem = {}
        with open("/proc/meminfo", "r") as f:
            for line in f:
                parts = line.split()
                key = parts[0].rstrip(":")
                value = int(parts[1])  # in kB
                mem[key] = value

        total = mem.get("MemTotal", 0)
        free = mem.get("MemFree", 0)
        available = mem.get("MemAvailable", 0)
        buffers = mem.get("Buffers", 0)
        cached = mem.get("Cached", 0)
        used = total - free - buffers - cached

        return {
            "total_mb": round(total / 1024, 1),
            "used_mb": round(used / 1024, 1),
            "free_mb": round(free / 1024, 1),
            "available_mb": round(available / 1024, 1),
            "percent_used": round((used / total) * 100, 1) if total > 0 else 0,
        }
    except FileNotFoundError:
        return {"error": "Not available (not Linux)"}


def get_cpu_info():
    """Get CPU information."""
    info = {"cores": os.cpu_count() or "N/A", "architecture": platform.machine()}
    try:
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if "model name" in line:
                    info["model"] = line.split(":")[1].strip()
                    break
    except FileNotFoundError:
        info["model"] = platform.processor() or "N/A"
    return info


def get_logged_in_users():
    """Get list of logged-in users."""
    try:
        result = subprocess.run(
            ["who"], capture_output=True, text=True, timeout=10
        )
        users = []
        for line in result.stdout.strip().split("\n"):
            if line.strip():
                users.append(line.strip())
        return users if users else ["No users logged in"]
    except (subprocess.SubprocessError, FileNotFoundError):
        return ["Could not determine logged-in users"]


def get_environment_variables():
    """Get a filtered set of useful environment variables."""
    useful_keys = [
        "PATH", "HOME", "USER", "SHELL", "LANG", "TERM",
        "DISPLAY", "SSH_CONNECTION", "VIRTUAL_ENV", "PYTHONPATH",
    ]
    env = {}
    for key in useful_keys:
        val = os.environ.get(key)
        if val:
            env[key] = val
    return env


def full_system_report():
    """Generate a complete system information report."""
    report = {
        "timestamp": datetime.now().isoformat(),
        "os": get_os_info(),
        "uptime": get_uptime(),
        "user": get_current_user(),
        "hostname": get_hostname_info(),
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "disk": get_disk_usage("/"),
        "logged_in_users": get_logged_in_users(),
    }
    return report
