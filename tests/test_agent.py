"""
Tests for the Kali System Agent modules.
"""

import os
import sys
import tempfile
import unittest

# Add parent dir for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import system_info, network, file_ops, process_mgmt, security, shell
from agent.dispatcher import parse_and_execute, format_output, get_help


class TestSystemInfo(unittest.TestCase):
    def test_get_os_info(self):
        result = system_info.get_os_info()
        self.assertIn("system", result)
        self.assertIn("machine", result)
        self.assertIsInstance(result["system"], str)

    def test_get_current_user(self):
        result = system_info.get_current_user()
        self.assertIn("username", result)
        self.assertIn("home", result)
        self.assertIsInstance(result["username"], str)

    def test_get_hostname_info(self):
        result = system_info.get_hostname_info()
        self.assertIn("hostname", result)

    def test_get_cpu_info(self):
        result = system_info.get_cpu_info()
        self.assertIn("cores", result)

    def test_get_disk_usage(self):
        result = system_info.get_disk_usage("/")
        self.assertIn("total_gb", result)
        self.assertGreater(result["total_gb"], 0)

    def test_get_memory_info(self):
        result = system_info.get_memory_info()
        # May return error on non-Linux
        if "error" not in result:
            self.assertIn("total_mb", result)

    def test_full_system_report(self):
        result = system_info.full_system_report()
        self.assertIn("timestamp", result)
        self.assertIn("os", result)
        self.assertIn("cpu", result)

    def test_get_uptime(self):
        result = system_info.get_uptime()
        self.assertIsInstance(result, str)


class TestNetwork(unittest.TestCase):
    def test_get_public_ip(self):
        result = network.get_public_ip()
        self.assertIn("local_ip", result)

    def test_dns_lookup(self):
        result = network.dns_lookup("localhost")
        self.assertIn("domain", result)
        self.assertEqual(result["domain"], "localhost")

    def test_port_scan_localhost(self):
        # Scan a tiny range on localhost
        result = network.port_scan("127.0.0.1", port_range=(1, 10))
        self.assertIn("host", result)
        self.assertIn("open_ports", result)
        self.assertIsInstance(result["open_ports"], list)


class TestFileOps(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.tmpfile = os.path.join(self.tmpdir, "test.txt")
        with open(self.tmpfile, "w") as f:
            f.write("hello world\ntest line 2\nfoo bar\n")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_list_directory(self):
        result = file_ops.list_directory(self.tmpdir)
        self.assertIn("entries", result)
        self.assertEqual(result["count"], 1)

    def test_search_files(self):
        result = file_ops.search_files(self.tmpdir, "*.txt")
        self.assertIn("matches", result)
        self.assertEqual(len(result["matches"]), 1)

    def test_search_content(self):
        result = file_ops.search_content(self.tmpdir, "hello")
        self.assertIn("results", result)
        self.assertGreater(len(result["results"]), 0)

    def test_get_file_info(self):
        result = file_ops.get_file_info(self.tmpfile)
        self.assertIn("size_bytes", result)
        self.assertTrue(result["is_file"])

    def test_file_hash(self):
        result = file_ops.file_hash(self.tmpfile, "sha256")
        self.assertIn("hash", result)
        self.assertEqual(len(result["hash"]), 64)  # SHA256 hex length

    def test_read_file(self):
        result = file_ops.read_file(self.tmpfile)
        self.assertIn("content", result)
        self.assertIn("hello world", result["content"])

    def test_write_file(self):
        new_file = os.path.join(self.tmpdir, "new.txt")
        result = file_ops.write_file(new_file, "new content")
        self.assertTrue(result["success"])
        self.assertTrue(os.path.exists(new_file))

    def test_copy_file(self):
        dst = os.path.join(self.tmpdir, "copy.txt")
        result = file_ops.copy_file(self.tmpfile, dst)
        self.assertTrue(result["success"])
        self.assertTrue(os.path.exists(dst))

    def test_move_file(self):
        src = os.path.join(self.tmpdir, "move_src.txt")
        dst = os.path.join(self.tmpdir, "move_dst.txt")
        with open(src, "w") as f:
            f.write("move me")
        result = file_ops.move_file(src, dst)
        self.assertTrue(result["success"])
        self.assertFalse(os.path.exists(src))
        self.assertTrue(os.path.exists(dst))

    def test_delete_file(self):
        to_delete = os.path.join(self.tmpdir, "delete_me.txt")
        with open(to_delete, "w") as f:
            f.write("delete me")
        result = file_ops.delete_file(to_delete)
        self.assertTrue(result["deleted"])
        self.assertFalse(os.path.exists(to_delete))

    def test_human_size(self):
        self.assertEqual(file_ops._human_size(0), "0.0 B")
        self.assertEqual(file_ops._human_size(1024), "1.0 KB")
        self.assertEqual(file_ops._human_size(1048576), "1.0 MB")


class TestProcessMgmt(unittest.TestCase):
    def test_list_processes(self):
        result = process_mgmt.list_processes(limit=5)
        if "error" not in result:
            self.assertIn("processes", result)

    def test_get_system_load(self):
        result = process_mgmt.get_system_load()
        if "error" not in result:
            self.assertIn("load_1min", result)

    def test_find_process(self):
        result = process_mgmt.find_process("python")
        self.assertIn("matches", result)


class TestSecurity(unittest.TestCase):
    def test_list_users(self):
        result = security.list_users()
        if "error" not in result:
            self.assertIn("users", result)
            self.assertGreater(len(result["users"]), 0)

    def test_password_strength_weak(self):
        result = security.password_strength_check("abc")
        self.assertEqual(result["strength"], "weak")

    def test_password_strength_strong(self):
        result = security.password_strength_check("MyStr0ng!Pass#2024")
        self.assertEqual(result["strength"], "strong")


class TestShell(unittest.TestCase):
    def test_safe_command(self):
        safe, _ = shell.is_safe_command("ls -la")
        self.assertTrue(safe)

    def test_blocked_command(self):
        safe, _ = shell.is_safe_command("rm -rf /")
        self.assertFalse(safe)

    def test_execute_echo(self):
        result = shell.execute("echo hello")
        self.assertTrue(result["success"])
        self.assertEqual(result["stdout"], "hello")

    def test_execute_blocked(self):
        result = shell.execute("rm -rf /")
        self.assertTrue(result["blocked"])

    def test_which(self):
        result = shell.which("python3")
        self.assertIn("path", result)


class TestDispatcher(unittest.TestCase):
    def test_help(self):
        result = parse_and_execute("help")
        self.assertIsInstance(result, str)
        self.assertIn("Command Reference", result)

    def test_exit(self):
        result = parse_and_execute("exit")
        self.assertEqual(result, "__EXIT__")

    def test_whoami(self):
        result = parse_and_execute("whoami")
        self.assertIn("username", result)

    def test_os_command(self):
        result = parse_and_execute("os")
        self.assertIn("system", result)

    def test_unknown_command_falls_to_shell(self):
        result = parse_and_execute("echo test123")
        self.assertIn("stdout", result)
        self.assertIn("test123", result["stdout"])

    def test_format_output_dict(self):
        result = format_output({"key": "value"})
        self.assertIn("key", result)

    def test_format_output_string(self):
        result = format_output("plain text")
        self.assertEqual(result, "plain text")

    def test_format_output_none(self):
        result = format_output(None)
        self.assertEqual(result, "")

    def test_get_help(self):
        help_text = get_help()
        self.assertIn("System Info", help_text)
        self.assertIn("Network", help_text)
        self.assertIn("Security", help_text)


if __name__ == "__main__":
    unittest.main()
