"""
Shell Module - Safe command execution with output capture.
"""

import subprocess
import shlex


# Commands that are blocked for safety
BLOCKED_COMMANDS = {
    "rm -rf /", "rm -rf /*", "mkfs", "dd if=/dev/zero",
    ":(){ :|:& };:", "chmod -R 777 /",
}

# Dangerous patterns to warn about
DANGEROUS_PATTERNS = [
    "rm -rf",
    "mkfs.",
    "dd if=",
    "> /dev/sd",
    "chmod 777",
    "wget.*|.*sh",
    "curl.*|.*sh",
]


def is_safe_command(command):
    """Check if a command is safe to execute."""
    cmd_lower = command.strip().lower()

    for blocked in BLOCKED_COMMANDS:
        if blocked in cmd_lower:
            return False, f"Blocked dangerous command: {blocked}"

    warnings = []
    for pattern in DANGEROUS_PATTERNS:
        if pattern.lower() in cmd_lower:
            warnings.append(f"Warning: potentially dangerous pattern '{pattern}'")

    return True, warnings


def execute(command, timeout=30, cwd=None):
    """
    Execute a shell command and return the output.
    Has safety checks and timeout protection.
    """
    safe, msg = is_safe_command(command)
    if not safe:
        return {
            "command": command,
            "blocked": True,
            "reason": msg,
        }

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
        )
        output = {
            "command": command,
            "exit_code": result.returncode,
            "stdout": result.stdout.strip()[:5000],
            "stderr": result.stderr.strip()[:2000],
            "success": result.returncode == 0,
        }
        if isinstance(msg, list) and msg:
            output["warnings"] = msg
        return output
    except subprocess.TimeoutExpired:
        return {
            "command": command,
            "error": f"Command timed out after {timeout}s",
            "success": False,
        }
    except Exception as e:
        return {
            "command": command,
            "error": str(e),
            "success": False,
        }


def execute_script(script_content, interpreter="bash", timeout=60):
    """Execute a multi-line script via an interpreter."""
    try:
        result = subprocess.run(
            [interpreter],
            input=script_content,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "interpreter": interpreter,
            "exit_code": result.returncode,
            "stdout": result.stdout.strip()[:5000],
            "stderr": result.stderr.strip()[:2000],
            "success": result.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        return {"error": f"Script timed out after {timeout}s"}
    except FileNotFoundError:
        return {"error": f"Interpreter not found: {interpreter}"}
    except Exception as e:
        return {"error": str(e)}


def which(program):
    """Find the path of a program."""
    try:
        result = subprocess.run(
            ["which", program], capture_output=True, text=True, timeout=5
        )
        path = result.stdout.strip()
        return {"program": program, "path": path if path else "Not found"}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"program": program, "path": "Not found"}


def installed_tools():
    """Check which common security/admin tools are installed."""
    tools = [
        "nmap", "nikto", "hydra", "john", "hashcat",
        "aircrack-ng", "wireshark", "tcpdump", "netcat",
        "curl", "wget", "python3", "perl", "ruby",
        "git", "ssh", "scp", "rsync", "tar", "zip",
        "gcc", "make", "gdb", "strace", "ltrace",
        "dig", "nslookup", "whois", "traceroute",
        "iptables", "ufw", "systemctl", "journalctl",
        "docker", "kubectl", "aws", "gcloud",
    ]
    installed = {}
    for tool in tools:
        result = which(tool)
        installed[tool] = result["path"] != "Not found"
    return installed
