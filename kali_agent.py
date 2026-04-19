#!/usr/bin/env python3
"""
Kali System Agent - Interactive CLI for system administration and security.

Features two modes:
  1. Command Mode: Direct tool commands (type 'help' for list)
  2. AI Mode: Natural language powered by Claude or GPT (type 'ai' to switch)

Usage:
    python kali_agent.py              # Interactive mode (starts in command mode)
    python kali_agent.py ai           # Interactive AI mode
    python kali_agent.py <command>    # Single command mode
    python kali_agent.py --batch <file>  # Batch mode from file
"""

import sys
import os
import json

# Add parent dir to path for module imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent.dispatcher import parse_and_execute, format_output, get_help
from agent.ai_brain import AIBrain
from agent.ai_executor import execute_plan, format_ai_output


BANNER = r"""
 _  __    _ _   ____            _                     _                    _
| |/ /   | (_) / ___| _   _ ___| |_ ___ _ __ ___     / \   __ _  ___ _ __ | |_
| ' / / _` | | \___ \| | | / __| __/ _ \ '_ ` _ \   / _ \ / _` |/ _ \ '_ \| __|
| . \ (_| | |  ___) | |_| \__ \ ||  __/ | | | | | / ___ \ (_| |  __/ | | | |_
|_|\_\__,_|_| |____/ \__, |___/\__\___|_| |_| |_|/_/   \_\__, |\___|_| |_|\__|
                      |___/                                |___/
                                                              v2.0.0
  Modes:  'help' = commands  |  'ai' = AI chat  |  'exit' = quit
"""

AI_BANNER = r"""
  ╔══════════════════════════════════════════════════════╗
  ║           AI MODE - Powered by {provider:^12s}          ║
  ║  Talk naturally. I'll figure out what tools to use.  ║
  ║  Type 'cmd' to switch back  |  'clear' = new chat   ║
  ╚══════════════════════════════════════════════════════╝
"""


def ai_mode(brain):
    """Run the agent in AI conversational mode."""
    info = brain.get_provider_info()
    if not info["available"]:
        print(f"\n\033[1;31m  {info['message']}\033[0m")
        return

    provider_name = f"{brain.provider}/{brain.model}"
    print(AI_BANNER.format(provider=brain.provider.upper()))
    print(f"  Using: {provider_name}")
    print()

    while True:
        try:
            prompt = "\033[1;35mkali-ai\033[0m:\033[1;36m~\033[0m$ "
            user_input = input(prompt).strip()

            if not user_input:
                continue
            if user_input.lower() in ("cmd", "command", "commands"):
                print("\n  Switching to command mode...\n")
                return
            if user_input.lower() in ("exit", "quit"):
                print("\n  Shutting down agent. Stay sharp.\n")
                sys.exit(0)
            if user_input.lower() == "clear":
                brain.clear_history()
                os.system("clear")
                print(AI_BANNER.format(provider=brain.provider.upper()))
                print("  Chat history cleared.\n")
                continue
            if user_input.lower() == "help":
                print(get_help())
                continue

            # Send to AI
            print("\033[90m  Thinking...\033[0m")
            ai_response = brain.chat(user_input)

            # Execute any planned actions
            results = execute_plan(ai_response)

            # Feed results back to AI for context
            for r in results:
                brain.feed_result(r.get("tool", "unknown"), r.get("result", r.get("error", "")))

            # Format and display
            output = format_ai_output(ai_response, results)
            print(output)

            # If actions were executed but no summary response, ask AI to summarize
            if results and not ai_response.get("response"):
                summary = brain.chat(
                    "Based on the tool results above, give me a brief summary of what was found. "
                    "Respond with just the summary text, no JSON."
                )
                if summary.get("response"):
                    print(f"\033[1;32m{summary['response']}\033[0m\n")

        except KeyboardInterrupt:
            print("\n\n  Use 'exit' to quit or 'cmd' to switch to command mode.\n")
        except EOFError:
            print("\n  EOF received. Exiting.\n")
            break


def command_mode():
    """Run the agent in command mode."""
    while True:
        try:
            prompt = "\033[1;31mkali-agent\033[0m:\033[1;34m~\033[0m$ "
            user_input = input(prompt).strip()

            if not user_input:
                continue

            # Switch to AI mode
            if user_input.lower() in ("ai", "ai-mode", "chat"):
                return "ai"

            result = parse_and_execute(user_input)

            if result == "__EXIT__":
                print("\n  Shutting down agent. Stay sharp.\n")
                return "exit"
            elif result == "__CLEAR__":
                os.system("clear")
                continue
            elif result is not None:
                output = format_output(result)
                print(output)

        except KeyboardInterrupt:
            print("\n\n  Use 'exit' to quit or 'ai' for AI mode.\n")
        except EOFError:
            print("\n  EOF received. Exiting.\n")
            return "exit"


def interactive_mode(start_in_ai=False):
    """Run the agent in interactive mode with mode switching."""
    print(BANNER)

    brain = AIBrain()

    # Show AI status on startup
    info = brain.get_provider_info()
    if info["available"]:
        print(f"  AI ready: {brain.provider}/{brain.model}")
        print("  Type 'ai' to enter AI chat mode.\n")
    else:
        print("  AI mode available if you set ANTHROPIC_API_KEY or OPENAI_API_KEY")
        print("  Running in command mode (50+ built-in commands).\n")

    current_mode = "ai" if start_in_ai else "cmd"

    while True:
        if current_mode == "ai":
            ai_mode(brain)
            current_mode = "cmd"
        elif current_mode == "cmd":
            result = command_mode()
            if result == "ai":
                current_mode = "ai"
            elif result == "exit":
                break
        else:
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


def ai_single_mode(query):
    """Execute a single AI query and exit."""
    brain = AIBrain()
    if not brain.is_available():
        print(brain.get_provider_info()["message"])
        sys.exit(1)

    ai_response = brain.chat(query)
    results = execute_plan(ai_response)
    output = format_ai_output(ai_response, results)
    print(output)


def main():
    """Main entry point."""
    if len(sys.argv) == 1:
        interactive_mode()
    elif sys.argv[1] == "ai" and len(sys.argv) == 2:
        interactive_mode(start_in_ai=True)
    elif sys.argv[1] == "ai" and len(sys.argv) > 2:
        ai_single_mode(" ".join(sys.argv[2:]))
    elif sys.argv[1] == "--batch" and len(sys.argv) > 2:
        batch_mode(sys.argv[2])
    elif sys.argv[1] == "--help":
        print(get_help())
    else:
        single_command_mode(sys.argv[1:])


if __name__ == "__main__":
    main()
