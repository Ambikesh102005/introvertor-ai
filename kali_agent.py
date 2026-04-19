#!/usr/bin/env python3
"""
Kali System Agent - Interactive CLI for system administration and security.

A modular Python-based agent that provides system info gathering,
network scanning, file operations, process management, security
auditing, and shell command execution from a single interface.

Usage:
    python kali_agent.py              # Interactive mode
    python kali_agent.py <command>    # Single command mode
    python kali_agent.py --batch <file>  # Batch mode from file
"""

import sys
import os
import json

# Add parent dir to path for module imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent.dispatcher import parse_and_execute, format_output, get_help


BANNER = r"""
 _  __    _ _   ____            _                     _                    _
| |/ /   | (_) / ___| _   _ ___| |_ ___ _ __ ___     / \   __ _  ___ _ __ | |_
| ' / / _` | | \___ \| | | / __| __/ _ \ '_ ` _ \   / _ \ / _` |/ _ \ '_ \| __|
| . \ (_| | |  ___) | |_| \__ \ ||  __/ | | | | | / ___ \ (_| |  __/ | | | |_
|_|\_\__,_|_| |____/ \__, |___/\__\___|_| |_| |_|/_/   \_\__, |\___|_| |_|\__|
                      |___/                                |___/
                                                              v1.0.0
  Type 'help' for available commands | 'exit' to quit
"""


def interactive_mode():
    """Run the agent in interactive mode."""
    print(BANNER)

    while True:
        try:
            prompt = "\033[1;31mkali-agent\033[0m:\033[1;34m~\033[0m$ "
            user_input = input(prompt).strip()

            if not user_input:
                continue

            result = parse_and_execute(user_input)

            if result == "__EXIT__":
                print("\n  Shutting down agent. Stay sharp.\n")
                break
            elif result == "__CLEAR__":
                os.system("clear")
                continue
            elif result is not None:
                output = format_output(result)
                print(output)

        except KeyboardInterrupt:
            print("\n\n  Use 'exit' to quit.\n")
        except EOFError:
            print("\n  EOF received. Exiting.\n")
            break


def single_command_mode(args):
    """Execute a single command and exit."""
    command = " ".join(args)
    result = parse_and_execute(command)
    if result and result not in ("__EXIT__", "__CLEAR__"):
        output = format_output(result)
        print(output)


def batch_mode(filepath):
    """Execute commands from a file, one per line."""
    try:
        with open(filepath, "r") as f:
            lines = f.readlines()

        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            print(f"\n>>> {line}")
            result = parse_and_execute(line)
            if result == "__EXIT__":
                break
            elif result is not None and result != "__CLEAR__":
                output = format_output(result)
                print(output)

    except FileNotFoundError:
        print(f"Error: File not found: {filepath}")
        sys.exit(1)


def main():
    """Main entry point."""
    if len(sys.argv) == 1:
        interactive_mode()
    elif sys.argv[1] == "--batch" and len(sys.argv) > 2:
        batch_mode(sys.argv[2])
    elif sys.argv[1] == "--help":
        print(get_help())
    else:
        single_command_mode(sys.argv[1:])


if __name__ == "__main__":
    main()
