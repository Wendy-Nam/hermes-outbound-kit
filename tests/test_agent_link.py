"""Verify that agent installation only links a kit and preserves existing data."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import src  # noqa: F401
import agent_link


class AgentLinkTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.home = self.folder / "home"
        self.home.mkdir()
        self.repo = self.kit("old 키트")
        self.enterContext(patch.object(agent_link, "ROOT", self.repo))
        self.enterContext(patch.dict(os.environ, {"HERMES_HOME": "", "CLAUDE_CONFIG_DIR": ""}))
        self.enterContext(patch.object(Path, "home", return_value=self.home))

    def kit(self, name):
        root = self.folder / name
        root.mkdir()
        (root / "outbound.py").touch()
        (root / "AGENT-QUICKSTART.md").touch()
        return root

    def test_all_host_defaults_and_dry_run(self):
        for host, folder in (("hermes", ".hermes"), ("claude", ".claude"), ("codex", ".agents")):
            with self.subTest(host=host):
                expected = self.home / folder / "skills" / "hermes-outbound-kit" / "SKILL.md"
                plan = agent_link.connect(host, dry_run=True)
                self.assertEqual(plan["status"], "installed")
                self.assertFalse((self.home / folder).exists())
                actual = agent_link.connect(host)
                self.assertEqual(Path(actual["path"]), expected)
                self.assertIn(str(self.repo / "AGENT-QUICKSTART.md"), expected.read_text(encoding="utf-8"))
                self.assertEqual(agent_link.connect(host)["status"], "current")
        self.assertFalse((self.home / ".codex").exists())

    def test_host_environment_and_explicit_home(self):
        for host, env in (("hermes", "HERMES_HOME"), ("claude", "CLAUDE_CONFIG_DIR")):
            custom = self.folder / host
            with patch.dict(os.environ, {env: str(custom)}):
                self.assertEqual(Path(agent_link.connect(host)["path"]).parents[2], custom)
                alternate = self.folder / (host + "-explicit")
                self.assertEqual(Path(agent_link.connect(host, alternate)["path"]).parents[2], alternate)
        with patch.dict(os.environ, {"CODEX_HOME": str(self.folder / "codex-data")}):
            self.assertEqual(Path(agent_link.connect("codex")["path"]).parents[2], self.home / ".agents")

    def test_update_repoints_only_matching_generated_skill(self):
        home = self.home / ".hermes"
        home.mkdir()
        config = home / "outbound-profile.json"
        config.write_text('{"product":"실제 제품"}', encoding="utf-8")
        vault = home / "영업기록.md"
        vault.write_text("사용자 메모", encoding="utf-8")
        path = Path(agent_link.connect("hermes")["path"])
        new_root = self.kit("new -- 키트")
        with patch.object(agent_link, "ROOT", new_root):
            self.assertEqual(agent_link.connect("hermes", dry_run=True)["status"], "updated")
            self.assertIn(str(self.repo), path.read_text(encoding="utf-8"))
            self.assertEqual(agent_link.connect("hermes")["status"], "updated")
            self.assertIn(str(new_root / "AGENT-QUICKSTART.md"), path.read_text(encoding="utf-8"))
        self.assertEqual(config.read_text(encoding="utf-8"), '{"product":"실제 제품"}')
        self.assertEqual(vault.read_text(encoding="utf-8"), "사용자 메모")

    def test_keep_changed_skill_even_with_generated_marker(self):
        path = Path(agent_link.connect("claude")["path"])
        custom = path.read_text(encoding="utf-8") + "\n기존 업무 조건"
        path.write_text(custom, encoding="utf-8")
        stdout = StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(agent_link.main(["claude", "--json"]), 2)
        self.assertEqual(json.loads(stdout.getvalue())["status"], "preserved")
        self.assertEqual(path.read_text(encoding="utf-8"), custom)

    @unittest.skipUnless(os.name == "posix", "symlink creation on POSIX")
    def test_do_not_follow_link_in_target_or_parent(self):
        path = Path(agent_link.connect("hermes")["path"])
        path.unlink()
        private = self.folder / "keep"
        private.write_text("protected", encoding="utf-8")
        path.symlink_to(private)
        with self.assertRaises(ValueError):
            agent_link.connect("hermes")
        self.assertEqual(private.read_text(encoding="utf-8"), "protected")
        alias = self.folder / "alias"
        alias.symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(ValueError):
            agent_link.connect("codex", alias)

    def test_incomplete_checkout_cannot_connect(self):
        (self.repo / "AGENT-QUICKSTART.md").unlink()
        with self.assertRaises(ValueError):
            agent_link.connect("codex")
        self.assertFalse((self.home / ".agents").exists())
