# Kali System Agent

A modular Python-based system automation and security agent with AI-powered natural language understanding. Provides an interactive CLI with 50+ built-in commands and an AI chat mode powered by Claude or GPT for natural language system control.

## Features

- **AI Chat Mode** - Talk naturally, the AI figures out what tools to use (Claude/GPT powered)
- **System Information** - OS details, CPU, memory, disk, uptime, users
- **Network Tools** - Port scanning, DNS lookup, ping, traceroute, interface info, connections
- **File Operations** - Search, read, write, copy, move, delete, hash, SUID finder
- **Process Management** - List, find, inspect, kill processes; service management; cron jobs
- **Security Auditing** - User/group audit, SSH config check, firewall status, password strength, failed logins
- **Shell Execution** - Safe command execution with dangerous command blocking and timeout protection

## Quick Start

```bash
# Interactive mode (command mode with 50+ tools)
python3 kali_agent.py

# AI chat mode - talk naturally like with Claude
python3 kali_agent.py ai

# AI single query
python3 kali_agent.py ai "scan my network and check for open ports"

# Single command
python3 kali_agent.py sysinfo
python3 kali_agent.py scan 192.168.1.1
python3 kali_agent.py ps cpu 10

# Batch mode (commands from file)
python3 kali_agent.py --batch commands.txt
```

## AI Mode Setup

The agent supports two AI providers. Set one of these environment variables:

```bash
# For Claude (recommended)
export ANTHROPIC_API_KEY=your-api-key-here

# For GPT
export OPENAI_API_KEY=your-api-key-here
```

Then start AI mode:
```bash
python3 kali_agent.py ai
```

In AI mode, you can say things like:
- "Show me system info and check if there are any security issues"
- "Scan 192.168.1.1 for open ports"
- "Find all Python files in /home that contain the word password"
- "What processes are using the most memory?"
- "Run a full security audit"
- "Check if SSH is configured securely"

The AI will plan and execute the right tools automatically.

## Command Reference

### System Info
| Command | Description |
|---------|-------------|
| `sysinfo` | Full system report |
| `os` | OS details |
| `uptime` | System uptime |
| `whoami` | Current user info |
| `hostname` | Hostname and IP |
| `disk [path]` | Disk usage |
| `memory` | Memory usage |
| `cpu` | CPU information |
| `users` | Logged-in users |
| `env` | Environment variables |

### Network
| Command | Description |
|---------|-------------|
| `interfaces` | Network interfaces |
| `ip` | Local IP address |
| `connections` | Active connections |
| `ports` | Listening ports |
| `scan <host> [start] [end]` | Port scan |
| `dns <domain>` | DNS lookup |
| `ping <host> [count]` | Ping host |
| `traceroute <host>` | Trace route |
| `arp` | ARP table |
| `routes` | Routing table |

### File Operations
| Command | Description |
|---------|-------------|
| `ls [path] [--hidden]` | List directory |
| `find <dir> <pattern>` | Search files |
| `grep <dir> <text> [pattern]` | Search content |
| `fileinfo <path>` | File details |
| `hash <path> [algo]` | File hash (md5/sha256) |
| `cat <path> [lines]` | Read file |
| `write <path> <content>` | Write to file |
| `cp <src> <dst>` | Copy |
| `mv <src> <dst>` | Move |
| `rm <path> [--force]` | Delete |
| `bigfiles [dir] [min_mb]` | Find large files |
| `suid [dir]` | Find SUID/SGID files |

### Process Management
| Command | Description |
|---------|-------------|
| `ps [sort] [limit]` | List processes (sort: cpu/memory/pid) |
| `pgrep <name>` | Find process by name |
| `pinfo <pid>` | Process details |
| `kill <pid> [signal]` | Send signal to process |
| `service <name>` | Service status |
| `services [state]` | List services |
| `crontab` | Cron entries |
| `load` | System load |

### Security
| Command | Description |
|---------|-------------|
| `audit` | Quick security audit |
| `sysusers` | System users |
| `groups` | System groups |
| `sudo-users` | Sudo-capable users |
| `firewall` | Firewall status |
| `ssh-audit` | SSH config audit |
| `world-writable [dir]` | World-writable files |
| `pwcheck <password>` | Password strength check |
| `failed-logins` | Failed login attempts |

### Shell
| Command | Description |
|---------|-------------|
| `exec <command>` | Execute shell command |
| `which <program>` | Find program path |
| `tools` | Check installed tools |

Any unrecognized command is automatically executed as a shell command.

## Project Structure

```
introvertor-ai/
├── kali_agent.py          # Main entry point (CLI + AI mode)
├── agent/
│   ├── __init__.py        # Package init
│   ├── ai_brain.py        # AI natural language engine (Claude/GPT)
│   ├── ai_executor.py     # Bridges AI decisions to tool execution
│   ├── dispatcher.py      # Command routing and parsing
│   ├── system_info.py     # System information gathering
│   ├── network.py         # Network scanning and tools
│   ├── file_ops.py        # File operations
│   ├── process_mgmt.py    # Process management
│   ├── security.py        # Security auditing
│   └── shell.py           # Shell command execution
├── tests/
│   ├── __init__.py
│   ├── test_agent.py      # Core module tests (42 tests)
│   └── test_ai.py         # AI module tests (21 tests)
└── requirements.txt
```

## Safety Features

- Dangerous commands (like `rm -rf /`) are automatically blocked
- Shell commands have timeout protection (default 30s)
- File reads are capped at 1MB to prevent memory issues
- Port scans use threading with configurable limits
- All subprocess calls use timeouts

## Requirements

- Python 3.7+
- Linux/Unix environment (designed for Kali Linux but works on any Linux distro)
- No external dependencies required (uses only Python standard library)

## License

MIT
