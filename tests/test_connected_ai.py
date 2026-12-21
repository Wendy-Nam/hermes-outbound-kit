from pathlib import Path
import json
import os
import subprocess
import unittest
from unittest.mock import patch

import src  # noqa: F401
import connected_ai


SCHEMA = {
    "type": "object",
    "properties": {"status": {"type": "string"}},
    "required": ["status"],
    "additionalProperties": False,
}
PAYLOAD = {"messages": [{"role": "user", "content": "누수 탐사 $() `input`"}], "format": SCHEMA}


class ConnectedAITest(unittest.TestCase):
    def _query(self, provider, run, payload=PAYLOAD):
        with patch.object(connected_ai.shutil, "which", return_value="/usr/bin/" + provider):
            with patch.object(connected_ai.subprocess, "run", side_effect=run) as call:
                with connected_ai.runtime(provider, Path.cwd()) as (complete, name):
                    result = complete(payload, 30)
        return name, json.loads(result["message"]["content"]), call.call_args

    def test_codex_is_read_only_and_disables_execution_and_mcp(self):
        seen = []

        def run(argv, *, cwd, input, env, stdout, stderr, timeout, check):
            seen.append(cwd)
            self.assertTrue(cwd.is_dir())
            self.assertNotEqual(cwd, Path.cwd())
            self.assertEqual(argv[-1], "-")
            self.assertIn("read-only", argv)
            self.assertIn("shell_tool", argv)
            self.assertIn("mcp_servers={}", argv)
            self.assertIn("--ignore-user-config", argv)
            self.assertIn("--ephemeral", argv)
            self.assertNotIn("ANTHROPIC_API_KEY", env)
            self.assertIn(PAYLOAD["messages"][0]["content"], input.decode())
            self.assertFalse(any("누수" in value for value in argv))
            schema_file = Path(argv[argv.index("--output-schema") + 1])
            self.assertEqual(json.loads(schema_file.read_text()), SCHEMA)
            out = Path(argv[argv.index("--output-last-message") + 1])
            out.write_text('{"status":"OK"}')
            return subprocess.CompletedProcess(argv, 0)

        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "EXAMPLE"}):
            name, result, _ = self._query("codex", run)
        self.assertEqual((name, result), ("Codex", {"status": "OK"}))
        self.assertFalse(seen[0].exists())

    def test_claude_tools_are_empty_and_session_is_not_persisted(self):
        def run(argv, **kwargs):
            self.assertEqual(argv[argv.index("--tools") + 1], "")
            for arg in ("--strict-mcp-config", "--safe-mode", "--no-session-persistence"):
                self.assertIn(arg, argv)
            kwargs["stdout"].write(b'{"structured_output":{"status":"OK"},"is_error":false}')
            return subprocess.CompletedProcess(argv, 0)

        name, result, _ = self._query("claude", run)
        self.assertEqual((name, result), ("Claude Code", {"status": "OK"}))

    def test_cli_failure_hides_provider_details(self):
        def fail(argv, **kwargs):
            kwargs["stdout"].write(b'{"result":"private context"}')
            return subprocess.CompletedProcess(argv, 1)
        with self.assertRaisesRegex(ValueError, "로그인 상태"):
            self._query("claude", fail)

    def test_timeouts_and_invalid_json_fail(self):
        with self.assertRaisesRegex(ValueError, "시간이 초과"):
            self._query("codex", subprocess.TimeoutExpired("work", 30))

        def bad_result(argv, **kwargs):
            kwargs["stdout"].write(b'{"structured_output":[1,2]}')
            return subprocess.CompletedProcess(argv, 0)
        with self.assertRaisesRegex(ValueError, "유효한 JSON"):
            self._query("claude", bad_result)

    def test_payload_limit_and_unsupported_provider(self):
        with self.assertRaisesRegex(ValueError, "너무 깁니다"):
            self._query(
                "claude", AssertionError,
                {"messages": [{"role": "user", "content": "x" * connected_ai.MAX_INPUT}], "format": SCHEMA},
            )
        with self.assertRaisesRegex(ValueError, "Hermes 대화"):
            with connected_ai.runtime("hermes", Path.cwd()):
                self.fail("fallback must not invoke a CLI")
        with patch.object(connected_ai.shutil, "which", return_value=None):
            with self.assertRaisesRegex(ValueError, "CLI를 찾지 못"):
                with connected_ai.runtime("codex", Path.cwd()):
                    self.fail("missing CLI should fail")
