from pathlib import Path
import tempfile
import unittest

import src  # noqa: F401
import crm_board
import reply_tracker


PUBLIC = crm_board.PUBLIC_SOURCES / "사업-0123456789abcdef.md"
OVERSEAS = Path("Distributors/Candidates/GB-Example-Shop.md")


class OrganizationCrmTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.vault = Path(root.name).resolve() / "vault"
        self.write(PUBLIC, "# 춘천시 · 신북 반다비 체육센터 건립 (2026)\n")
        self.write(OVERSEAS, crm_board.render_frontmatter(
            {"company": "Example Shop", "mode": "distributor", "country": "GB"}
        ) + "\n# Example Shop\n")

    def write(self, relative, content):
        note = self.vault / relative
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(content, encoding="utf-8")
        return note

    def track(self, company, source):
        return crm_board.track_organization(company, str(source), vault_dir=self.vault)

    def test_public_and_overseas_boards_links_replies_and_retry(self):
        initial_public = (self.vault / PUBLIC).read_bytes()
        public_note = Path(self.track("춘천시", PUBLIC)["note"])
        overseas = self.track("Example Shop", OVERSEAS)
        self.assertEqual(overseas["board"]["stage_counts"]["소싱됨"], 2)
        self.assertEqual((self.vault / PUBLIC).read_bytes(), initial_public)
        public_note.write_text(public_note.read_text(encoding="utf-8") + "\n- 사용자 메모\n", encoding="utf-8")
        result = reply_tracker.score_campaign_replies(
            [{"company": name, "body": "자료 보내주세요."} for name in ("춘천시", "Example Shop")],
            vault=self.vault, sync_crm=True,
        )
        self.assertEqual(result["crm_sync"]["updated_count"], 2)
        recorded = public_note.read_bytes()
        self.assertFalse(self.track("춘천시", PUBLIC)["created"])
        self.assertEqual(public_note.read_bytes(), recorded)
        meta, body, _ = crm_board.parse_frontmatter(recorded.decode())
        self.assertEqual((meta["단계"], meta["연락횟수"]), ("회신옴", 0))
        self.assertIn("[[" + PUBLIC.with_suffix("").as_posix() + "]]", body)
        self.assertIn("사용자 메모", body)
        audit = crm_board.audit_vault(self.vault)["summary"]
        self.assertEqual(audit["total_issues"], 0)
        self.assertEqual(audit["crm_board_cards"], 2)

    def test_second_project_adds_a_link_without_resetting_existing_card(self):
        card = Path(self.track("춘천시", PUBLIC)["note"])
        second = PUBLIC.with_name("사업-ffffffffffffffff.md")
        self.write(second, "# 춘천시 · 수영장 개관 (2027)\n")
        initial = card.read_bytes()
        self.track("춘천시", second)
        self.track("춘천시", second)
        text = card.read_bytes()
        self.assertTrue(text.startswith(initial))
        self.assertEqual(text.count(b"ffffffffffffffff"), 1)

    def test_company_mismatch_and_non_candidate_paths_are_rejected(self):
        for source in ("../outside.md", PUBLIC, self.vault / PUBLIC, OVERSEAS):
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.track("Other Company", source)
        self.write(PUBLIC, "# [가상 실습] 해솔시 · 체육센터 (2026)\n")
        with self.assertRaises(ValueError):
            self.track("해솔시", PUBLIC)

    def test_evidence_and_destination_symlinks_are_rejected(self):
        source = self.vault / PUBLIC
        external = self.vault.parent / "outside.md"
        source.rename(external)
        source.symlink_to(external)
        with self.assertRaisesRegex(ValueError, "심볼릭"):
            self.track("춘천시", PUBLIC)
        external_dir = self.vault.parent / "elsewhere"
        external_dir.mkdir()
        (self.vault / "CRM").symlink_to(external_dir, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "심볼릭"):
            self.track("Example Shop", OVERSEAS)
        self.assertFalse(list(external_dir.iterdir()))
