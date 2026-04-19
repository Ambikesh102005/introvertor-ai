"""
AI Executor - Bridges the AI brain with agent tool modules.
Takes structured actions from the AI and executes them.
"""

import json
from agent import system_info, network, file_ops, process_mgmt, security, shell


# Map AI tool names to actual functions
TOOL_MAP = {
    "system_info": system_info.full_system_report,
    "os_info": system_info.get_os_info,
    "memory_info": system_info.get_memory_info,
    "cpu_info": system_info.get_cpu_info,
    "disk_usage": lambda path="/": system_info.get_disk_usage(path),
    "uptime": system_info.get_uptime,
    "current_user": system_info.get_current_user,
    "network_interfaces": network.get_network_interfaces,
    "listening_ports": network.get_listening_ports,
    "active_connections": network.get_open_connections,
    "port_scan": lambda host, start_port=1, end_port=1024: network.port_scan(
        host, port_range=(int(start_port), int(end_port))
    ),
    "dns_lookup": lambda domain: network.dns_lookup(domain),
    "ping_host": lambda host, count=4: network.ping(host, count=int(count)),
    "traceroute": lambda host: network.traceroute(host),
    "list_directory": lambda path=".", show_hidden=False: file_ops.list_directory(
        path, show_hidden=bool(show_hidden)
    ),
    "search_files": lambda directory, pattern="*": file_ops.search_files(
        directory, pattern
    ),
    "search_content": lambda directory, text, file_pattern="*": file_ops.search_content(
        directory, text, file_pattern
    ),
    "read_file": lambda filepath, lines=None: file_ops.read_file(
        filepath, lines=int(lines) if lines else None
    ),
    "write_file": lambda filepath, content, append=False: file_ops.write_file(
        filepath, content, append=bool(append)
    ),
    "file_info": lambda filepath: file_ops.get_file_info(filepath),
    "file_hash": lambda filepath, algorithm="sha256": file_ops.file_hash(
        filepath, algorithm
    ),
    "copy_file": lambda src, dst: file_ops.copy_file(src, dst),
    "move_file": lambda src, dst: file_ops.move_file(src, dst),
    "delete_file": lambda path, force=False: file_ops.delete_file(
        path, force=bool(force)
    ),
    "list_processes": lambda sort_by="cpu", limit=25: process_mgmt.list_processes(
        sort_by=sort_by, limit=int(limit)
    ),
    "find_process": lambda name: process_mgmt.find_process(name),
    "kill_process": lambda pid, signal="TERM": process_mgmt.kill_process(
        int(pid), sig=signal
    ),
    "service_status": lambda service_name: process_mgmt.get_service_status(
        service_name
    ),
    "security_audit": security.security_audit_summary,
    "list_system_users": security.list_users,
    "check_sudo_users": security.check_sudo_users,
    "firewall_status": security.check_firewall_status,
    "ssh_audit": security.check_ssh_config,
    "password_check": lambda password: security.password_strength_check(password),
    "find_suid_files": lambda directory="/": file_ops.find_suid_files(directory),
    "execute_command": lambda command, timeout=30: shell.execute(
        command, timeout=int(timeout)
    ),
    "installed_tools": shell.installed_tools,
    "system_load": process_mgmt.get_system_load,
    "routing_table": network.get_routing_table,
    "arp_table": network.get_arp_table,
}


def execute_action(action):
    """
    Execute a single AI-planned action.

    Args:
        action: dict with 'tool' and 'params' keys

    Returns:
        dict with tool name and result
    """
    tool_name = action.get("tool", "")
    params = action.get("params", {})

    if tool_name not in TOOL_MAP:
        return {
            "tool": tool_name,
            "error": f"Unknown tool: {tool_name}",
            "available_tools": list(TOOL_MAP.keys()),
        }

    func = TOOL_MAP[tool_name]

    try:
        if params:
            result = func(**params)
        else:
            result = func()
        return {"tool": tool_name, "result": result}
    except TypeError as e:
        return {"tool": tool_name, "error": f"Invalid parameters: {str(e)}"}
    except Exception as e:
        return {"tool": tool_name, "error": f"Execution failed: {str(e)}"}


def execute_plan(ai_response):
    """
    Execute all actions from an AI response plan.

    Args:
        ai_response: dict from AIBrain.chat() with 'actions' list

    Returns:
        list of execution results
    """
    actions = ai_response.get("actions", [])
    if not actions:
        return []

    results = []
    for action in actions:
        result = execute_action(action)
        results.append(result)

    return results


def format_ai_output(ai_response, execution_results):
    """
    Format the AI response and tool results into readable output.

    Args:
        ai_response: dict from AIBrain.chat()
        execution_results: list from execute_plan()

    Returns:
        formatted string for display
    """
    parts = []

    # Show thinking (if present and non-trivial)
    thinking = ai_response.get("thinking")
    if thinking:
        parts.append(f"\033[90m[Thinking: {thinking}]\033[0m")
        parts.append("")

    # Show response prefix
    prefix = ai_response.get("response_prefix")
    if prefix:
        parts.append(prefix)
        parts.append("")

    # Show tool results
    for result in execution_results:
        tool = result.get("tool", "unknown")
        parts.append(f"\033[1;33m[{tool}]\033[0m")

        if "error" in result:
            parts.append(f"\033[1;31mError: {result['error']}\033[0m")
        else:
            data = result.get("result", {})
            if isinstance(data, str):
                parts.append(data)
            elif isinstance(data, (dict, list)):
                formatted = json.dumps(data, indent=2, default=str)
                # Truncate very long outputs
                if len(formatted) > 3000:
                    formatted = formatted[:3000] + "\n... (truncated)"
                parts.append(formatted)
            else:
                parts.append(str(data))
        parts.append("")

    # Show conversational response (if no actions, or as summary)
    response = ai_response.get("response")
    if response:
        parts.append(f"\033[1;32m{response}\033[0m")

    return "\n".join(parts)
