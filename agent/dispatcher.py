"""
Command Dispatcher - Routes natural language commands to the appropriate module.
"""

import json
from agent import system_info, network, file_ops, process_mgmt, security, shell


# Command registry mapping keywords to functions
COMMANDS = {
    # System Info
    "sysinfo": {
        "func": system_info.full_system_report,
        "help": "Full system information report",
        "args": [],
    },
    "os": {
        "func": system_info.get_os_info,
        "help": "Operating system details",
        "args": [],
    },
    "uptime": {
        "func": system_info.get_uptime,
        "help": "System uptime",
        "args": [],
    },
    "whoami": {
        "func": system_info.get_current_user,
        "help": "Current user information",
        "args": [],
    },
    "hostname": {
        "func": system_info.get_hostname_info,
        "help": "Hostname and IP info",
        "args": [],
    },
    "disk": {
        "func": system_info.get_disk_usage,
        "help": "Disk usage [path]",
        "args": ["path"],
        "defaults": {"path": "/"},
    },
    "memory": {
        "func": system_info.get_memory_info,
        "help": "Memory usage info",
        "args": [],
    },
    "cpu": {
        "func": system_info.get_cpu_info,
        "help": "CPU information",
        "args": [],
    },
    "users": {
        "func": system_info.get_logged_in_users,
        "help": "Logged-in users",
        "args": [],
    },
    "env": {
        "func": system_info.get_environment_variables,
        "help": "Useful environment variables",
        "args": [],
    },

    # Network
    "interfaces": {
        "func": network.get_network_interfaces,
        "help": "Network interfaces",
        "args": [],
    },
    "ip": {
        "func": network.get_public_ip,
        "help": "Local/public IP address",
        "args": [],
    },
    "connections": {
        "func": network.get_open_connections,
        "help": "Active network connections",
        "args": [],
    },
    "ports": {
        "func": network.get_listening_ports,
        "help": "Listening ports",
        "args": [],
    },
    "scan": {
        "func": network.port_scan,
        "help": "Port scan a host: scan <host> [start_port] [end_port]",
        "args": ["host", "port_range"],
        "defaults": {"port_range": (1, 1024)},
    },
    "dns": {
        "func": network.dns_lookup,
        "help": "DNS lookup: dns <domain>",
        "args": ["domain"],
    },
    "ping": {
        "func": network.ping,
        "help": "Ping a host: ping <host> [count]",
        "args": ["host", "count"],
        "defaults": {"count": 4},
    },
    "traceroute": {
        "func": network.traceroute,
        "help": "Traceroute to host: traceroute <host>",
        "args": ["host"],
    },
    "arp": {
        "func": network.get_arp_table,
        "help": "ARP table (local devices)",
        "args": [],
    },
    "routes": {
        "func": network.get_routing_table,
        "help": "Routing table",
        "args": [],
    },

    # File Operations
    "ls": {
        "func": file_ops.list_directory,
        "help": "List directory: ls [path] [--hidden]",
        "args": ["path", "show_hidden"],
        "defaults": {"path": ".", "show_hidden": False},
    },
    "find": {
        "func": file_ops.search_files,
        "help": "Find files: find <directory> <pattern>",
        "args": ["directory", "pattern"],
        "defaults": {"pattern": "*"},
    },
    "grep": {
        "func": file_ops.search_content,
        "help": "Search file contents: grep <directory> <text> [pattern]",
        "args": ["directory", "text", "file_pattern"],
        "defaults": {"file_pattern": "*"},
    },
    "fileinfo": {
        "func": file_ops.get_file_info,
        "help": "File details: fileinfo <path>",
        "args": ["filepath"],
    },
    "hash": {
        "func": file_ops.file_hash,
        "help": "File hash: hash <path> [algorithm]",
        "args": ["filepath", "algorithm"],
        "defaults": {"algorithm": "sha256"},
    },
    "cat": {
        "func": file_ops.read_file,
        "help": "Read file: cat <path> [lines]",
        "args": ["filepath", "lines"],
        "defaults": {"lines": None},
    },
    "write": {
        "func": file_ops.write_file,
        "help": "Write to file: write <path> <content>",
        "args": ["filepath", "content"],
    },
    "cp": {
        "func": file_ops.copy_file,
        "help": "Copy file: cp <source> <destination>",
        "args": ["src", "dst"],
    },
    "mv": {
        "func": file_ops.move_file,
        "help": "Move file: mv <source> <destination>",
        "args": ["src", "dst"],
    },
    "rm": {
        "func": file_ops.delete_file,
        "help": "Delete file: rm <path> [--force]",
        "args": ["path", "force"],
        "defaults": {"force": False},
    },
    "bigfiles": {
        "func": file_ops.find_large_files,
        "help": "Find large files: bigfiles [directory] [min_mb]",
        "args": ["directory", "min_size_mb"],
        "defaults": {"directory": "/", "min_size_mb": 100},
    },
    "suid": {
        "func": file_ops.find_suid_files,
        "help": "Find SUID/SGID files: suid [directory]",
        "args": ["directory"],
        "defaults": {"directory": "/"},
    },

    # Process Management
    "ps": {
        "func": process_mgmt.list_processes,
        "help": "List processes: ps [sort_by] [limit]",
        "args": ["sort_by", "limit"],
        "defaults": {"sort_by": "cpu", "limit": 25},
    },
    "pgrep": {
        "func": process_mgmt.find_process,
        "help": "Find process: pgrep <name>",
        "args": ["name"],
    },
    "pinfo": {
        "func": process_mgmt.get_process_details,
        "help": "Process details: pinfo <pid>",
        "args": ["pid"],
    },
    "kill": {
        "func": process_mgmt.kill_process,
        "help": "Kill process: kill <pid> [signal]",
        "args": ["pid", "sig"],
        "defaults": {"sig": "TERM"},
    },
    "service": {
        "func": process_mgmt.get_service_status,
        "help": "Service status: service <name>",
        "args": ["service_name"],
    },
    "services": {
        "func": process_mgmt.list_services,
        "help": "List services: services [state]",
        "args": ["state"],
        "defaults": {"state": "running"},
    },
    "crontab": {
        "func": process_mgmt.get_crontabs,
        "help": "Show crontab entries",
        "args": [],
    },
    "load": {
        "func": process_mgmt.get_system_load,
        "help": "System load averages",
        "args": [],
    },

    # Security
    "audit": {
        "func": security.security_audit_summary,
        "help": "Quick security audit",
        "args": [],
    },
    "sysusers": {
        "func": security.list_users,
        "help": "List system users",
        "args": [],
    },
    "groups": {
        "func": security.list_groups,
        "help": "List system groups",
        "args": [],
    },
    "sudo-users": {
        "func": security.check_sudo_users,
        "help": "List sudo-capable users",
        "args": [],
    },
    "firewall": {
        "func": security.check_firewall_status,
        "help": "Firewall status",
        "args": [],
    },
    "ssh-audit": {
        "func": security.check_ssh_config,
        "help": "Audit SSH configuration",
        "args": [],
    },
    "world-writable": {
        "func": security.check_world_writable_files,
        "help": "Find world-writable files: world-writable [dir]",
        "args": ["directory"],
        "defaults": {"directory": "/tmp"},
    },
    "pwcheck": {
        "func": security.password_strength_check,
        "help": "Check password strength: pwcheck <password>",
        "args": ["password"],
    },
    "failed-logins": {
        "func": security.check_failed_logins,
        "help": "Check failed login attempts",
        "args": [],
    },

    # Shell
    "exec": {
        "func": shell.execute,
        "help": "Execute a shell command: exec <command>",
        "args": ["command"],
    },
    "script": {
        "func": shell.execute_script,
        "help": "Execute a script: script <content> [interpreter]",
        "args": ["script_content", "interpreter"],
        "defaults": {"interpreter": "bash"},
    },
    "which": {
        "func": shell.which,
        "help": "Find program path: which <program>",
        "args": ["program"],
    },
    "tools": {
        "func": shell.installed_tools,
        "help": "Check installed security/admin tools",
        "args": [],
    },
}


def get_help():
    """Return formatted help text for all commands."""
    categories = {
        "System Info": ["sysinfo", "os", "uptime", "whoami", "hostname", "disk",
                        "memory", "cpu", "users", "env"],
        "Network": ["interfaces", "ip", "connections", "ports", "scan", "dns",
                     "ping", "traceroute", "arp", "routes"],
        "File Operations": ["ls", "find", "grep", "fileinfo", "hash", "cat",
                            "write", "cp", "mv", "rm", "bigfiles", "suid"],
        "Process Management": ["ps", "pgrep", "pinfo", "kill", "service",
                               "services", "crontab", "load"],
        "Security": ["audit", "sysusers", "groups", "sudo-users", "firewall",
                      "ssh-audit", "world-writable", "pwcheck", "failed-logins"],
        "Shell": ["exec", "script", "which", "tools"],
    }

    lines = ["\n  KALI SYSTEM AGENT - Command Reference\n"]
    for category, cmds in categories.items():
        lines.append(f"  [{category}]")
        for cmd in cmds:
            if cmd in COMMANDS:
                lines.append(f"    {cmd:20s} {COMMANDS[cmd]['help']}")
        lines.append("")

    lines.append("  [Special]")
    lines.append("    help                 Show this help message")
    lines.append("    clear                Clear the screen")
    lines.append("    exit / quit          Exit the agent")
    lines.append("")
    return "\n".join(lines)


def parse_and_execute(input_line):
    """Parse user input and dispatch to the appropriate command."""
    parts = input_line.strip().split()
    if not parts:
        return None

    cmd = parts[0].lower()
    args = parts[1:]

    if cmd == "help":
        return get_help()
    if cmd in ("exit", "quit"):
        return "__EXIT__"
    if cmd == "clear":
        return "__CLEAR__"

    if cmd not in COMMANDS:
        # Try to match as a shell command via exec
        return shell.execute(input_line)

    cmd_info = COMMANDS[cmd]
    func = cmd_info["func"]
    expected_args = cmd_info["args"]
    defaults = cmd_info.get("defaults", {})

    # Build kwargs from positional args
    kwargs = {}
    for i, arg_name in enumerate(expected_args):
        if i < len(args):
            value = args[i]
            # Try to convert numeric args
            if arg_name in ("count", "limit", "min_size_mb", "pid", "timeout"):
                try:
                    value = int(value)
                except ValueError:
                    pass
            # Handle boolean flags
            if value in ("--force", "--hidden", "true", "True"):
                value = True
            elif value in ("false", "False"):
                value = False
            # Handle port range for scan
            if arg_name == "port_range" and i < len(args):
                try:
                    start = int(args[i])
                    end = int(args[i + 1]) if i + 1 < len(args) else start + 1023
                    value = (start, end)
                except (ValueError, IndexError):
                    value = defaults.get(arg_name, (1, 1024))
            kwargs[arg_name] = value
        elif arg_name in defaults:
            kwargs[arg_name] = defaults[arg_name]

    try:
        result = func(**kwargs)
        return result
    except TypeError as e:
        missing = str(e)
        return {"error": f"Missing argument: {missing}", "usage": cmd_info["help"]}
    except Exception as e:
        return {"error": f"Command failed: {str(e)}"}


def format_output(result):
    """Format command output for display."""
    if result is None:
        return ""
    if isinstance(result, str):
        return result
    if isinstance(result, (dict, list)):
        return json.dumps(result, indent=2, default=str)
    return str(result)
