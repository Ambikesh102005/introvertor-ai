"""
Tests for the AI brain and executor modules.
"""

import os
import sys
import unittest
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.ai_brain import AIBrain, _build_tools_description, SYSTEM_PROMPT
from agent.ai_executor import execute_action, execute_plan, format_ai_output, TOOL_MAP


class TestAIBrain(unittest.TestCase):
    def test_init_no_key(self):
        """Brain initializes without error even with no API keys."""
        # Clear keys to test
        old_anthropic = os.environ.pop("ANTHROPIC_API_KEY", None)
        old_openai = os.environ.pop("OPENAI_API_KEY", None)
        try:
            brain = AIBrain()
            self.assertFalse(brain.is_available())
        finally:
            if old_anthropic:
                os.environ["ANTHROPIC_API_KEY"] = old_anthropic
            if old_openai:
                os.environ["OPENAI_API_KEY"] = old_openai

    def test_provider_info_unavailable(self):
        old_anthropic = os.environ.pop("ANTHROPIC_API_KEY", None)
        old_openai = os.environ.pop("OPENAI_API_KEY", None)
        try:
            brain = AIBrain()
            info = brain.get_provider_info()
            self.assertFalse(info["available"])
            self.assertIn("ANTHROPIC_API_KEY", info["message"])
        finally:
            if old_anthropic:
                os.environ["ANTHROPIC_API_KEY"] = old_anthropic
            if old_openai:
                os.environ["OPENAI_API_KEY"] = old_openai

    def test_chat_without_provider(self):
        """Chat returns helpful message when no provider is configured."""
        old_anthropic = os.environ.pop("ANTHROPIC_API_KEY", None)
        old_openai = os.environ.pop("OPENAI_API_KEY", None)
        try:
            brain = AIBrain()
            result = brain.chat("hello")
            self.assertIn("response", result)
            self.assertEqual(result["actions"], [])
        finally:
            if old_anthropic:
                os.environ["ANTHROPIC_API_KEY"] = old_anthropic
            if old_openai:
                os.environ["OPENAI_API_KEY"] = old_openai

    def test_clear_history(self):
        brain = AIBrain()
        brain.conversation_history = [{"role": "user", "content": "test"}]
        brain.clear_history()
        self.assertEqual(brain.conversation_history, [])

    def test_feed_result(self):
        brain = AIBrain()
        brain.feed_result("test_tool", {"key": "value"})
        self.assertEqual(len(brain.conversation_history), 1)
        self.assertIn("test_tool", brain.conversation_history[0]["content"])

    def test_parse_response_json(self):
        brain = AIBrain()
        raw = '{"thinking": "test", "actions": [], "response": "hello"}'
        result = brain._parse_response(raw)
        self.assertEqual(result["response"], "hello")

    def test_parse_response_json_in_markdown(self):
        brain = AIBrain()
        raw = 'Some text\n```json\n{"thinking": "x", "actions": [], "response": "y"}\n```\nMore text'
        result = brain._parse_response(raw)
        self.assertEqual(result["response"], "y")

    def test_parse_response_plain_text(self):
        brain = AIBrain()
        raw = "Just a plain text response with no JSON"
        result = brain._parse_response(raw)
        self.assertEqual(result["response"], raw)
        self.assertEqual(result["actions"], [])

    def test_parse_response_embedded_json(self):
        brain = AIBrain()
        raw = 'Here is my plan: {"thinking": "do stuff", "actions": [{"tool": "uptime", "params": {}}], "response": "done"} end'
        result = brain._parse_response(raw)
        self.assertEqual(len(result["actions"]), 1)

    def test_tools_description_built(self):
        desc = _build_tools_description()
        self.assertIn("system_info", desc)
        self.assertIn("port_scan", desc)
        self.assertIn("execute_command", desc)

    def test_system_prompt_contains_tools(self):
        self.assertIn("AVAILABLE TOOLS", SYSTEM_PROMPT)
        self.assertIn("system_info", SYSTEM_PROMPT)


class TestAIExecutor(unittest.TestCase):
    def test_tool_map_has_all_tools(self):
        """Verify all expected tools are in the map."""
        expected = [
            "system_info", "os_info", "memory_info", "cpu_info",
            "uptime", "current_user", "network_interfaces",
            "listening_ports", "execute_command", "installed_tools",
        ]
        for tool in expected:
            self.assertIn(tool, TOOL_MAP, f"Missing tool: {tool}")

    def test_execute_action_system_info(self):
        result = execute_action({"tool": "os_info", "params": {}})
        self.assertEqual(result["tool"], "os_info")
        self.assertIn("result", result)
        self.assertIn("system", result["result"])

    def test_execute_action_uptime(self):
        result = execute_action({"tool": "uptime", "params": {}})
        self.assertEqual(result["tool"], "uptime")
        self.assertIn("result", result)

    def test_execute_action_unknown_tool(self):
        result = execute_action({"tool": "nonexistent_tool", "params": {}})
        self.assertIn("error", result)
        self.assertIn("Unknown tool", result["error"])

    def test_execute_action_with_params(self):
        result = execute_action({"tool": "execute_command", "params": {"command": "echo hi"}})
        self.assertEqual(result["tool"], "execute_command")
        self.assertIn("result", result)
        self.assertTrue(result["result"]["success"])

    def test_execute_plan_empty(self):
        results = execute_plan({"actions": []})
        self.assertEqual(results, [])

    def test_execute_plan_multiple(self):
        plan = {
            "actions": [
                {"tool": "uptime", "params": {}},
                {"tool": "os_info", "params": {}},
            ]
        }
        results = execute_plan(plan)
        self.assertEqual(len(results), 2)
        self.assertIn("result", results[0])
        self.assertIn("result", results[1])

    def test_format_ai_output_with_response(self):
        ai_resp = {"thinking": "test", "actions": [], "response": "Hello there"}
        output = format_ai_output(ai_resp, [])
        self.assertIn("Hello there", output)

    def test_format_ai_output_with_results(self):
        ai_resp = {"thinking": "checking", "actions": [{"tool": "uptime"}]}
        results = [{"tool": "uptime", "result": "5d 3h 2m"}]
        output = format_ai_output(ai_resp, results)
        self.assertIn("uptime", output)
        self.assertIn("5d 3h 2m", output)

    def test_format_ai_output_with_error(self):
        ai_resp = {"actions": []}
        results = [{"tool": "bad_tool", "error": "Something went wrong"}]
        output = format_ai_output(ai_resp, results)
        self.assertIn("Something went wrong", output)


if __name__ == "__main__":
    unittest.main()
