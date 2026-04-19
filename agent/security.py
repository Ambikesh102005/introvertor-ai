"""
Security Module - Security auditing, user management, and hardening tools.
"""

import subprocess
import os


def check_open_ports():
    """Check for open ports and listening services."""
    try:
        result = subprocess.run(
            ["ss", "-tlnp"], capture_output=True, text=True, timeout=10
        )
        return {"listening_services": result.stdout.strip()}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"error": "ss command not available"}


def check_failed_logins(limit=20):
    """Check recent failed login attempts."""
    try:
        result = subprocess.run(
            ["lastb", "-n", str(limit)],
            capture_output=True, text=True, timeout=10
        )
        if result.stdout.strip():
            return {"failed_logins": result.stdout.strip()}
        return {"failed_logins": "No failed logins found (or no permission)"}
    except (subprocess.SubprocessError, FileNotFoundError):
        # Try auth.log as fallback
        try:
            result = subprocess.run(
                ["grep", "-i", "failed", "/var/log/auth.log"],
                capture_output=True, text=True, timeout=10
            )
            lines = result.stdout.strip().split("\n")[-limit:]
            return {"failed_logins": "\n".join(lines) if lines[0] else "None found"}
        except (subprocess.SubprocessError, FileNotFoundError):
            return {"error": "Could not check failed logins"}


def list_users():
    """List system users from /etc/passwd."""
    users = []
    try:
        with open("/etc/passwd", "r") as f:
            for line in f:
                parts = line.strip().split(":")
                if len(parts) >= 7:
                    users.append({
                        "username": parts[0],
                        "uid": parts[2],
                        "gid": parts[3],
                        "home": parts[5],
                        "shell": parts[6],
                    })
        return {"users": users}
    except (FileNotFoundError, PermissionError) as e:
        return {"error": str(e)}


def list_groups():
    """List system groups."""
    groups = []
    try:
        with open("/etc/group", "r") as f:
            for line in f:
                parts = line.strip().split(":")
                if len(parts) >= 4:
                    groups.append({
                        "name": parts[0],
                        "gid": parts[2],
                        "members": parts[3].split(",") if parts[3] else [],
                    })
        return {"groups": groups}
    except (FileNotFoundError, PermissionError) as e:
        return {"error": str(e)}


def check_sudo_users():
    """Check which users have sudo access."""
    try:
        result = subprocess.run(
            ["getent", "group", "sudo"],
            capture_output=True, text=True, timeout=10
        )
        sudo_line = result.stdout.strip()
        if sudo_line:
            members = sudo_line.split(":")[-1].split(",")
            return {"sudo_users": [m.strip() for m in members if m.strip()]}

        # Try wheel group (RHEL/CentOS)
        result = subprocess.run(
            ["getent", "group", "wheel"],
            capture_output=True, text=True, timeout=10
        )
        wheel_line = result.stdout.strip()
        if wheel_line:
            members = wheel_line.split(":")[-1].split(",")
            return {"sudo_users": [m.strip() for m in members if m.strip()]}

        return {"sudo_users": []}
    except (subprocess.SubprocessError, FileNotFoundError):
        return {"error": "Could not determine sudo users"}


def check_firewall_status():
    """Check firewall status (iptables/ufw/firewalld)."""
    results = {}

    # Try ufw
    try:
        result = subprocess.run(
            ["ufw", "status"], capture_output=True, text=True, timeout=10
        )
        results["ufw"] = result.stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        results["ufw"] = "Not available"

    # Try iptables
    try:
        result = subprocess.run(
            ["iptables", "-L", "-n", "--line-numbers"],
            capture_output=True, text=True, timeout=10
        )
        results["iptables"] = result.stdout.strip()[:1000]
    except (subprocess.SubprocessError, FileNotFoundError):
        results["iptables"] = "Not available"

    return results


def check_ssh_config():
    """Audit SSH configuration for security issues."""
    issues = []
    config_path = "/etc/ssh/sshd_config"

    try:
        with open(config_path, "r") as f:
            config = f.read()

        # Check common security settings
        checks = {
            "PermitRootLogin yes": "Root login is enabled - consider setting to 'no'",
            "PasswordAuthentication yes": "Password auth enabled - consider key-based auth",
            "PermitEmptyPasswords yes": "Empty passwords allowed - CRITICAL risk",
            "X11Forwarding yes": "X11 forwarding enabled - disable if not needed",
        }

        for pattern, warning in checks.items():
            if pattern in config:
                issues.append({"setting": pattern, "warning": warning, "severity": "HIGH"})

        if not issues:
            issues.append({"message": "No common SSH misconfigurations found"})

        return {"config_path": config_path, "issues": issues}
    except (FileNotFoundError, PermissionError):
        return {"error": f"Cannot read {config_path}"}


def check_world_writable_files(directory="/tmp"):
    """Find world-writable files (potential security risk)."""
    try:
        result = subprocess.run(
            ["find", directory, "-type", "f", "-perm", "-o+w", "-maxdepth", "3"],
            capture_output=True, text=True, timeout=30
        )
        files = [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]
        return {"directory": directory, "world_writable_files": files[:100]}
    except (subprocess.SubprocessError, subprocess.TimeoutExpired):
        return {"error": "Search failed or timed out"}


def password_strength_check(password):
    """Check password strength (local check, no network)."""
    score = 0
    feedback = []

    if len(password) >= 8:
        score += 1
    else:
        feedback.append("Too short (minimum 8 characters)")

    if len(password) >= 12:
        score += 1
    if len(password) >= 16:
        score += 1

    if any(c.isupper() for c in password):
        score += 1
    else:
        feedback.append("Add uppercase letters")

    if any(c.islower() for c in password):
        score += 1
    else:
        feedback.append("Add lowercase letters")

    if any(c.isdigit() for c in password):
        score += 1
    else:
        feedback.append("Add numbers")

    if any(c in "!@#$%^&*()_+-=[]{}|;:',.<>?/~`" for c in password):
        score += 1
    else:
        feedback.append("Add special characters")

    strength = "weak"
    if score >= 6:
        strength = "strong"
    elif score >= 4:
        strength = "medium"

    return {
        "score": score,
        "max_score": 7,
        "strength": strength,
        "feedback": feedback if feedback else ["Password looks good"],
    }


def security_audit_summary():
    """Run a quick security audit and return a summary."""
    audit = {
        "open_ports": check_open_ports(),
        "sudo_users": check_sudo_users(),
        "firewall": check_firewall_status(),
        "ssh": check_ssh_config(),
    }
    return audit
