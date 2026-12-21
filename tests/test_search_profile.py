import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import src  # noqa: F401
from search_profile import load_search_profile


class SearchProfileTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.workspace = self.root / "workspace"
        self.home = self.root / "existing"
        self.workspace.mkdir()
        self.home.mkdir()
        self.enterContext(patch.object(Path, "home", return_value=self.root))
        self.enterContext(patch("paths.default_home", return_value=self.root / ".hermes-outbound"))
        self.enterContext(patch.dict(os.environ, {"HERMES_HOME": str(self.home)}))

    def write(self, path, data):
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_workspace_wins_and_merges_saved_suppression_lists(self):
        self.write(self.workspace / "setup.json", {
            "product": "새 제품", "customer": "고객 팀", "exclude_keywords": "제외할 단어",
            "do_not_contact": ["공통 제외", "회사 A"],
        })
        self.write(self.home / "outbound-profile.json", {
            "product": "옛 제품", "do_not_contact": ["공통 제외", "회사 B"], "exclude_keywords": "다른 단어",
        })
        (self.home / "do-not-contact.txt").write_text("# 코멘트\n회사 C\n회사 A\n", encoding="utf-8")
        loaded = load_search_profile(directory=self.workspace)
        self.assertEqual(loaded, {
            "product": "새 제품", "customer": "고객 팀", "exclude_keywords": "제외할 단어",
            "do_not_contact": ["공통 제외", "회사 A", "회사 B", "회사 C"],
        })

    def test_fallback_uses_the_existing_home_profile(self):
        self.write(self.home / "outbound-profile.json", {"product": "구버전 제품", "do_not_contact": "A, B"})
        self.assertEqual(load_search_profile(directory=self.workspace), {
            "product": "구버전 제품", "do_not_contact": ["A", "B"],
        })
        self.assertFalse((self.workspace / "setup.json").exists())

    def test_explicit_installed_profile_uses_its_own_home(self):
        another_home = self.root / "another"
        another_home.mkdir()
        profile = another_home / "outbound-profile.json"
        self.write(profile, {"product": "별도 프로필"})
        (another_home / "do-not-contact.txt").write_text("Matched\n", encoding="utf-8")
        (self.home / "do-not-contact.txt").write_text("Unrelated\n", encoding="utf-8")
        self.assertEqual(load_search_profile(config=profile)["do_not_contact"], ["Matched"])

    def test_configured_install_home_is_used(self):
        another_home = self.root / "another"
        another_home.mkdir()
        (another_home / "do-not-contact.txt").write_text("Matched", encoding="utf-8")
        config = self.workspace / "sales.json"
        self.write(config, {"product": "제품", "install_home": str(another_home)})
        loaded = load_search_profile("sales.json", self.workspace)
        self.assertEqual(loaded["do_not_contact"], ["Matched"])

    def test_invalid_required_file_or_dnc_fails_without_falling_back(self):
        with self.assertRaisesRegex(ValueError, "찾을 수 없습니다"):
            load_search_profile("missing.json", self.workspace)
        config = self.workspace / "setup.json"
        for content in ('["not an object"]', "{bad json}", '{"do_not_contact":{"company":"A"}}'):
            with self.subTest(content=content):
                config.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_search_profile(directory=self.workspace)
        self.write(config, {"product": "제품"})
        (self.home / "do-not-contact.txt").write_bytes(b"\xff")
        with self.assertRaisesRegex(ValueError, "읽을 수 없습니다"):
            load_search_profile(directory=self.workspace)

    def test_empty_native_hermes_home_keeps_the_kit_profile_and_blocklist(self):
        dedicated = self.root / ".hermes-outbound"
        (dedicated / ".outbound-kit").mkdir(parents=True)
        self.write(dedicated / ".outbound-kit/pack.json", {"version":1,"files":{}})
        self.write(dedicated / "outbound-profile.json", {"product": "기존 제품"})
        (dedicated / "do-not-contact.txt").write_text("금지 고객", encoding="utf-8")
        self.assertEqual(load_search_profile(directory=self.workspace),
                         {"product":"기존 제품", "do_not_contact":["금지 고객"]})

    def test_empty_setup_returns_empty_profile(self):
        self.assertEqual(load_search_profile(directory=self.workspace), {})
