"""
Process Management Module - Process listing, monitoring, and control.
"""

import os
import subprocess
import signal


def list_processes(sort_by="cpu", limit=25):
    """List running processes sorted by resource usage."""
    sort_flags = {
        "cpu": "-pcpu",
        "memory": "-pmem",
        "pid": "-pid",
    }
    sort_flag = sort_flags.get(sort_by, "-pcpu")

    try:
        result = subprocess.run(
            ["ps", "aux", "--sort", sort_flag],
            capture_output=True, text=True, timeout=10
        )
        lines = result.stdout.strip().split("\n")
        header = lines[0] if lines else ""
        # Get top N processes (reverse for descending)
        processes = lines[-limit:] if sort_by in ("cpu", "memory") else lines[1:limit + 1]
        processes.reverse()
        return {"header": header, "processes": processes, "total": len(lines) - 1}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"error": "Could not list processes"}


def find_process(name):
    """Find processes by name."""
    try:
        result = subprocess.run(
            ["pgrep", "-la", name],
            capture_output=True, text=True, timeout=10
        )
        processes = []
        for line in result.stdout.strip().split("\n"):
            if line.strip():
                parts = line.split(None, 1)
                processes.append({
                    "pid": parts[0] if len(parts) > 0 else "N/A",
                    "command": parts[1] if len(parts) > 1 else "N/A",
                })
        return {"name": name, "matches": processes}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"error": "pgrep not available"}


def get_process_details(pid):
    """Get detailed information about a specific process."""
    try:
        pid = int(pid)
        result = subprocess.run(
            ["ps", "-p", str(pid), "-o",
             "pid,ppid,user,%cpu,%mem,vsz,rss,tty,stat,start,time,comm"],
            capture_output=True, text=True, timeout=10
        )
        lines = result.stdout.strip().split("\n")
        if len(lines) < 2:
            return {"pid": pid, "error": "Process not found"}

        # Get cmdline
        try:
            with open(f"/proc/{pid}/cmdline", "r") as f:
                cmdline = f.read().replace("\x00", " ").strip()
        except (FileNotFoundError, PermissionError):
            cmdline = "N/A"

        # Get environment (limited)
        try:
            with open(f"/proc/{pid}/status", "r") as f:
                status = f.read()
        except (FileNotFoundError, PermissionError):
            status = "N/A"

        return {
            "pid": pid,
            "info": lines[1].strip() if len(lines) > 1 else "N/A",
            "header": lines[0].strip(),
            "cmdline": cmdline,
            "status": status[:500],
        }
    except (ValueError, subprocess.SubprocessError):
        return {"pid": pid, "error": "Could not get process details"}


def kill_process(pid, sig="TERM"):
    """Send a signal to a process."""
    signals = {
        "TERM": signal.SIGTERM,
        "KILL": signal.SIGKILL,
        "HUP": signal.SIGHUP,
        "INT": signal.SIGINT,
        "STOP": signal.SIGSTOP,
        "CONT": signal.SIGCONT,
    }
    sig_num = signals.get(sig.upper())
    if sig_num is None:
        return {"error": f"Unknown signal: {sig}. Available: {list(signals.keys())}"}

    try:
        pid = int(pid)
        os.kill(pid, sig_num)
        return {"pid": pid, "signal": sig, "success": True}
    except ProcessLookupError:
        return {"pid": pid, "error": "Process not found"}
    except PermissionError:
        return {"pid": pid, "error": "Permission denied"}
    except (ValueError, OSError) as e:
        return {"pid": pid, "error": str(e)}


def get_service_status(service_name):
    """Get status of a systemd service."""
    try:
        result = subprocess.run(
            ["systemctl", "status", service_name],
            capture_output=True, text=True, timeout=10
        )
        return {
            "service": service_name,
            "active": "active (running)" in result.stdout,
            "output": result.stdout.strip()[:500],
        }
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"service": service_name, "error": "systemctl not available"}


def list_services(state="running"):
    """List systemd services by state."""
    try:
        result = subprocess.run(
            ["systemctl", "list-units", "--type=service",
             f"--state={state}", "--no-pager"],
            capture_output=True, text=True, timeout=15
        )
        return {"state": state, "output": result.stdout.strip()[:2000]}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"error": "systemctl not available"}


def get_crontabs():
    """List crontab entries for current user."""
    try:
        result = subprocess.run(
            ["crontab", "-l"], capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            return {"crontabs": result.stdout.strip()}
        return {"crontabs": "No crontab for current user"}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"error": "crontab not available"}


def get_system_load():
    """Get system load averages."""
    try:
        load1, load5, load15 = os.getloadavg()
        return {
            "load_1min": round(load1, 2),
            "load_5min": round(load5, 2),
            "load_15min": round(load15, 2),
        }
    except OSError:
        return {"error": "Could not get load average"}
