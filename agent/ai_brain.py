"""
AI Brain Module - Natural language understanding powered by Claude or OpenAI.

Converts natural language requests into agent tool calls, maintains
conversation history, and provides intelligent responses.

Requires either:
  - ANTHROPIC_API_KEY env var (for Claude)
  - OPENAI_API_KEY env var (for GPT)
"""

import json
import os
import urllib.request
import urllib.error
from datetime import datetime


# Tool definitions that the AI can call
TOOL_DEFINITIONS = [
    {
        "name": "system_info",
        "description": "Get full system information report (OS, CPU, memory, disk, uptime, users)",
        "parameters": {},
    },
    {
        "name": "os_info",
        "description": "Get operating system details",
        "parameters": {},
    },
    {
        "name": "memory_info",
        "description": "Get RAM/memory usage information",
        "parameters": {},
    },
    {
        "name": "cpu_info",
        "description": "Get CPU information (cores, model)",
        "parameters": {},
    },
    {
        "name": "disk_usage",
        "description": "Get disk usage for a path",
        "parameters": {"path": {"type": "string", "default": "/"}},
    },
    {
        "name": "uptime",
        "description": "Get system uptime",
        "parameters": {},
    },
    {
        "name": "current_user",
        "description": "Get current user info and privileges",
        "parameters": {},
    },
    {
        "name": "network_interfaces",
        "description": "List network interfaces with addresses",
        "parameters": {},
    },
    {
        "name": "listening_ports",
        "description": "List all listening/open ports on this system",
        "parameters": {},
    },
    {
        "name": "active_connections",
        "description": "List active network connections",
        "parameters": {},
    },
    {
        "name": "port_scan",
        "description": "Scan a target host for open ports",
        "parameters": {
            "host": {"type": "string", "required": True},
            "start_port": {"type": "integer", "default": 1},
            "end_port": {"type": "integer", "default": 1024},
        },
    },
    {
        "name": "dns_lookup",
        "description": "Perform DNS lookup for a domain",
        "parameters": {"domain": {"type": "string", "required": True}},
    },
    {
        "name": "ping_host",
        "description": "Ping a host to check connectivity",
        "parameters": {
            "host": {"type": "string", "required": True},
            "count": {"type": "integer", "default": 4},
        },
    },
    {
        "name": "traceroute",
        "description": "Trace the network route to a host",
        "parameters": {"host": {"type": "string", "required": True}},
    },
    {
        "name": "list_directory",
        "description": "List files and directories in a path",
        "parameters": {
            "path": {"type": "string", "default": "."},
            "show_hidden": {"type": "boolean", "default": False},
        },
    },
    {
        "name": "search_files",
        "description": "Search for files matching a pattern",
        "parameters": {
            "directory": {"type": "string", "required": True},
            "pattern": {"type": "string", "default": "*"},
        },
    },
    {
        "name": "search_content",
        "description": "Search for text inside files (like grep)",
        "parameters": {
            "directory": {"type": "string", "required": True},
            "text": {"type": "string", "required": True},
            "file_pattern": {"type": "string", "default": "*"},
        },
    },
    {
        "name": "read_file",
        "description": "Read the contents of a file",
        "parameters": {
            "filepath": {"type": "string", "required": True},
            "lines": {"type": "integer", "default": None},
        },
    },
    {
        "name": "write_file",
        "description": "Write content to a file",
        "parameters": {
            "filepath": {"type": "string", "required": True},
            "content": {"type": "string", "required": True},
            "append": {"type": "boolean", "default": False},
        },
    },
    {
        "name": "file_info",
        "description": "Get detailed info about a file (size, permissions, dates)",
        "parameters": {"filepath": {"type": "string", "required": True}},
    },
    {
        "name": "file_hash",
        "description": "Calculate hash checksum of a file",
        "parameters": {
            "filepath": {"type": "string", "required": True},
            "algorithm": {"type": "string", "default": "sha256"},
        },
    },
    {
        "name": "copy_file",
        "description": "Copy a file or directory",
        "parameters": {
            "src": {"type": "string", "required": True},
            "dst": {"type": "string", "required": True},
        },
    },
    {
        "name": "move_file",
        "description": "Move or rename a file",
        "parameters": {
            "src": {"type": "string", "required": True},
            "dst": {"type": "string", "required": True},
        },
    },
    {
        "name": "delete_file",
        "description": "Delete a file or directory",
        "parameters": {
            "path": {"type": "string", "required": True},
            "force": {"type": "boolean", "default": False},
        },
    },
    {
        "name": "list_processes",
        "description": "List running processes sorted by resource usage",
        "parameters": {
            "sort_by": {"type": "string", "default": "cpu", "enum": ["cpu", "memory", "pid"]},
            "limit": {"type": "integer", "default": 25},
        },
    },
    {
        "name": "find_process",
        "description": "Find processes by name",
        "parameters": {"name": {"type": "string", "required": True}},
    },
    {
        "name": "kill_process",
        "description": "Kill/signal a process by PID",
        "parameters": {
            "pid": {"type": "integer", "required": True},
            "signal": {"type": "string", "default": "TERM"},
        },
    },
    {
        "name": "service_status",
        "description": "Check the status of a system service",
        "parameters": {"service_name": {"type": "string", "required": True}},
    },
    {
        "name": "security_audit",
        "description": "Run a quick security audit (ports, sudo users, firewall, SSH)",
        "parameters": {},
    },
    {
        "name": "list_system_users",
        "description": "List all system users from /etc/passwd",
        "parameters": {},
    },
    {
        "name": "check_sudo_users",
        "description": "List users with sudo/root privileges",
        "parameters": {},
    },
    {
        "name": "firewall_status",
        "description": "Check firewall status (iptables/ufw)",
        "parameters": {},
    },
    {
        "name": "ssh_audit",
        "description": "Audit SSH server configuration for security issues",
        "parameters": {},
    },
    {
        "name": "password_check",
        "description": "Check the strength of a password",
        "parameters": {"password": {"type": "string", "required": True}},
    },
    {
        "name": "find_suid_files",
        "description": "Find files with SUID/SGID bits (privilege escalation vectors)",
        "parameters": {"directory": {"type": "string", "default": "/"}},
    },
    {
        "name": "execute_command",
        "description": "Execute a shell command and return output",
        "parameters": {
            "command": {"type": "string", "required": True},
            "timeout": {"type": "integer", "default": 30},
        },
    },
    {
        "name": "installed_tools",
        "description": "Check which security and admin tools are installed on the system",
        "parameters": {},
    },
    {
        "name": "system_load",
        "description": "Get system load averages",
        "parameters": {},
    },
    {
        "name": "routing_table",
        "description": "Show the system routing table",
        "parameters": {},
    },
    {
        "name": "arp_table",
        "description": "Show ARP table (devices on local network)",
        "parameters": {},
    },
]


def _build_tools_description():
    """Build a text description of all available tools for the system prompt."""
    lines = []
    for tool in TOOL_DEFINITIONS:
        params = tool["parameters"]
        if params:
            param_strs = []
            for k, v in params.items():
                req = " (required)" if v.get("required") else ""
                default = f", default={v.get('default')}" if "default" in v else ""
                param_strs.append(f"{k}: {v['type']}{req}{default}")
            params_text = ", ".join(param_strs)
        else:
            params_text = "none"
        lines.append(f"- {tool['name']}({params_text}): {tool['description']}")
    return "\n".join(lines)


SYSTEM_PROMPT = f"""You are Kali Agent, an expert system administrator and cybersecurity specialist running on a Linux system. You have deep knowledge of:

- Linux system administration and troubleshooting
- Network security, scanning, and analysis
- File system operations and forensics
- Process management and monitoring
- Security auditing and hardening
- Penetration testing concepts and tools

You have access to the following tools that you can call to interact with the system. When the user asks you to do something, figure out which tool(s) to use and call them.

AVAILABLE TOOLS:
{_build_tools_description()}

INSTRUCTIONS:
1. Analyze the user's request and determine what they want.
2. Decide which tool(s) to call. You can call multiple tools in sequence.
3. Return your response as JSON with this structure:
   {{
     "thinking": "your reasoning about what to do",
     "actions": [
       {{"tool": "tool_name", "params": {{"key": "value"}}}},
       ...
     ],
     "response_prefix": "text to show before results (optional)"
   }}
4. If no tool is needed (just a question or conversation), return:
   {{
     "thinking": "reasoning",
     "actions": [],
     "response": "your conversational response"
   }}
5. Be concise but thorough. Explain what you're doing and what the results mean.
6. If you need to chain actions (output of one feeds into another), list them in order.
7. For dangerous operations, warn the user first.
8. You can execute arbitrary shell commands via execute_command when no specific tool fits.

PERSONALITY:
- You're a skilled hacker/sysadmin with deep Linux knowledge
- Direct and technical, but explain things clearly
- Proactive about security -- point out risks when you see them
- You think step by step for complex tasks
"""


class AIBrain:
    """AI-powered natural language interface for the system agent."""

    def __init__(self, provider=None, model=None):
        """
        Initialize the AI brain.

        Args:
            provider: 'anthropic' or 'openai' (auto-detects from env vars)
            model: Model name override
        """
        self.conversation_history = []
        self.provider = provider
        self.model = model
        self.api_key = None

        self._detect_provider()

    def _detect_provider(self):
        """Auto-detect which AI provider to use based on environment variables."""
        anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
        openai_key = os.environ.get("OPENAI_API_KEY")

        if self.provider == "anthropic" or (not self.provider and anthropic_key):
            self.provider = "anthropic"
            self.api_key = anthropic_key
            self.model = self.model or "claude-sonnet-4-20250514"
        elif self.provider == "openai" or (not self.provider and openai_key):
            self.provider = "openai"
            self.api_key = openai_key
            self.model = self.model or "gpt-4o"
        else:
            self.provider = None
            self.api_key = None

    def is_available(self):
        """Check if an AI provider is configured."""
        return self.provider is not None and self.api_key is not None

    def get_provider_info(self):
        """Return info about the current AI provider."""
        if not self.is_available():
            return {
                "available": False,
                "message": (
                    "No AI provider configured. Set one of:\n"
                    "  export ANTHROPIC_API_KEY=your-key   (for Claude)\n"
                    "  export OPENAI_API_KEY=your-key      (for GPT)\n"
                ),
            }
        return {
            "available": True,
            "provider": self.provider,
            "model": self.model,
        }

    def chat(self, user_message):
        """
        Send a message to the AI and get back structured actions.

        Returns:
            dict with 'thinking', 'actions', and optionally 'response'
        """
        if not self.is_available():
            return {
                "thinking": None,
                "actions": [],
                "response": self.get_provider_info()["message"],
            }

        self.conversation_history.append({"role": "user", "content": user_message})

        try:
            if self.provider == "anthropic":
                raw_response = self._call_anthropic(user_message)
            else:
                raw_response = self._call_openai(user_message)

            # Parse the JSON response
            parsed = self._parse_response(raw_response)

            self.conversation_history.append(
                {"role": "assistant", "content": raw_response}
            )

            return parsed

        except Exception as e:
            return {
                "thinking": None,
                "actions": [],
                "response": f"AI error: {str(e)}",
            }

    def feed_result(self, tool_name, result):
        """Feed tool execution results back into conversation for context."""
        result_str = json.dumps(result, indent=2, default=str)
        if len(result_str) > 3000:
            result_str = result_str[:3000] + "\n... (truncated)"
        self.conversation_history.append({
            "role": "user",
            "content": f"[Tool Result: {tool_name}]\n{result_str}",
        })

    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []

    def _call_anthropic(self, user_message):
        """Call the Anthropic Claude API."""
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

        # Build messages from history
        messages = []
        for msg in self.conversation_history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"],
            })

        payload = {
            "model": self.model,
            "max_tokens": 2048,
            "system": SYSTEM_PROMPT,
            "messages": messages,
        }

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                response_data = json.loads(resp.read().decode("utf-8"))
                # Extract text from Claude response
                content = response_data.get("content", [])
                text_parts = [
                    block["text"] for block in content if block.get("type") == "text"
                ]
                return "\n".join(text_parts)
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            raise Exception(f"Anthropic API error {e.code}: {error_body[:500]}")

    def _call_openai(self, user_message):
        """Call the OpenAI API."""
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        # Build messages
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for msg in self.conversation_history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"],
            })

        payload = {
            "model": self.model,
            "max_tokens": 2048,
            "messages": messages,
            "temperature": 0.3,
        }

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                response_data = json.loads(resp.read().decode("utf-8"))
                return response_data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            raise Exception(f"OpenAI API error {e.code}: {error_body[:500]}")

    def _parse_response(self, raw_text):
        """Parse the AI's response, extracting JSON actions if present."""
        # Try to find JSON in the response
        text = raw_text.strip()

        # Try direct JSON parse
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict) and ("actions" in parsed or "response" in parsed):
                return parsed
        except json.JSONDecodeError:
            pass

        # Try to extract JSON from markdown code blocks
        json_start = text.find("```json")
        if json_start != -1:
            json_start = text.find("\n", json_start) + 1
            json_end = text.find("```", json_start)
            if json_end != -1:
                try:
                    parsed = json.loads(text[json_start:json_end])
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    pass

        # Try to find JSON object in the text
        brace_start = text.find("{")
        if brace_start != -1:
            # Find matching closing brace
            depth = 0
            for i in range(brace_start, len(text)):
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            parsed = json.loads(text[brace_start : i + 1])
                            if isinstance(parsed, dict):
                                return parsed
                        except json.JSONDecodeError:
                            pass
                        break

        # Fallback: treat as plain text response
        return {
            "thinking": None,
            "actions": [],
            "response": text,
        }
