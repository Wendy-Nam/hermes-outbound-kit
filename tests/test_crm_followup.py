from pathlib import Path
import tempfile
import unittest

import src  # noqa: F401
import crm_board
import reply_tracker


class CrmFollowupTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.vault = Path(directory.name) / "vault"
        self.vault.mkdir()

    def note(self, company, name="person", stage="컨택함"):
        path = self.vault / "LinkedIn" / company / f"{name}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        meta = {
            "company": company, "단계": stage, "연락횟수": 1,
            "첫연락일": "2026-01-02", "최근연락일": "2026-01-04",
        }
        path.write_text(crm_board.render_frontmatter(meta) + "\n## 연락 이력\n\n- 실제 발송 기록\n", encoding="utf-8")
        return path

    def test_stage_accepts_vault_relative_note_and_rejects_escape(self):
        note = self.note("Shop")
        result = crm_board.update_lead_stage(note.relative_to(self.vault), "미팅예약", vault_dir=self.vault)
        self.assertEqual(result["stage"], "미팅예약")
        outside = self.vault.parent / "outside.md"
        outside.write_text("outside", encoding="utf-8")
        alias = self.vault / "outside.md"
        alias.symlink_to(outside)
        original = outside.read_bytes()
        for target in (outside, "../outside.md", "outside.md"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                crm_board.update_lead_stage(target, "컨택함", vault_dir=self.vault)
        self.assertEqual(outside.read_bytes(), original)

    def test_sync_board_links_company_pipeline_without_counting_as_contact(self):
        self.note("Shop")
        path = self.vault / "GTM" / "Pipeline.md"
        path.parent.mkdir()
        path.write_text("# Accounts", encoding="utf-8")
        result = crm_board.sync_crm_board(self.vault)
        self.assertEqual(result["live_leads"], 1)
        self.assertEqual(result["account_pipeline"], str(path))
        for key in ("board", "dashboard"):
            self.assertIn("[[GTM/Pipeline]]", Path(result[key]).read_text(encoding="utf-8"))

    def test_reply_sync_is_opt_in_and_preserves_contacts_and_later_stages(self):
        eligible = self.note("Shop A")
        later = self.note("Shop B", stage="미팅예약")
        self.note("Shop C")
        self.note("Shop C", name="another_person")
        unknown = self.note("Shop E")
        before = eligible.read_text(encoding="utf-8")
        later_before = later.read_text(encoding="utf-8")
        unknown_before = unknown.read_text(encoding="utf-8")
        replies = [
            {"company": company, "body": "자료 보내주세요."}
            for company in ("shop a", "Shop B", "Shop C", "Shop D")
        ] + [{"company": "Shop E", "subject": "Re: 자료 보내주세요", "body": "안녕하세요.\n> 자료 보내주세요."}]
        default = reply_tracker.score_campaign_replies(replies, vault=self.vault)
        self.assertNotIn("crm_sync", default)
        self.assertEqual(eligible.read_text(encoding="utf-8"), before)
        result = reply_tracker.score_campaign_replies(replies, vault=self.vault, sync_crm=True)
        self.assertEqual(result["crm_sync"]["updated_count"], 1)
        self.assertEqual([row["status"] for row in result["crm_sync"]["companies"]],
                         ["updated", "stage_preserved", "ambiguous_company", "no_match", "unclear_positive"])
        self.assertEqual(eligible.read_text(encoding="utf-8"), before.replace('"컨택함"', '"회신옴"'))
        self.assertEqual(later.read_text(encoding="utf-8"), later_before)
        self.assertEqual(unknown.read_text(encoding="utf-8"), unknown_before)
        repeat = reply_tracker.score_campaign_replies(replies, vault=self.vault, sync_crm=True)
        self.assertEqual(repeat["crm_sync"]["updated_count"], 0)
