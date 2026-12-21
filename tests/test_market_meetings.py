from pathlib import Path
import tempfile
import unittest

import src  # noqa: F401
import crm_board
from meeting_and_health import generate_meeting_prep, generate_post_meeting


EN = {"draft_language": "en", "sender_name": "Mina Kim", "sender_company": "Demo"}


class MarketMeetingTest(unittest.TestCase):
    def test_english_commitments_exclude_tentative_questions(self):
        recap = generate_post_meeting("Store", (
            "Mina will send the guide by Tuesday. The partner will confirm a test date by Friday. "
            "We discussed whether to send a guide. We were unable to confirm a time. "
            "They want to review the project. No one agreed to send the specs. "
            "Can you send a quote? We will send a contract if the trial works. "
            "Pricing is on hold. We won't share a quote."
        ), config=EN)
        self.assertEqual(len(recap["next_steps"]), 2)
        self.assertEqual(len(recap["deferred"]), 8)
        self.assertIn("Tuesday", recap["recap_email"])
        self.assertNotIn("quote", recap["recap_email"])
        self.assertNotIn("contract", recap["recap_email"])
        self.assertEqual(recap["qa"]["language"], "en")
        self.assertTrue(recap["qa"]["passed"])
        self.assertFalse(recap["automatic_send"])

    def test_english_template_cannot_masquerade_as_translation(self):
        with self.assertRaisesRegex(ValueError, "영어"):
            generate_post_meeting("Store", "자료 전달하기로 했습니다.", config=EN)

    def test_edited_notes_survive_public_and_meeting_refresh(self):
        import public_sales
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            report = {"agency": "예시시", "project": "체육관 건립", "year": 2026}
            with patch.object(public_sales, "markdown", return_value="# 예시시 · 체육관 건립 (2026)\n"):
                public = public_sales.save_note(root, report)
                old = public.read_bytes() + "사용자 메모\n".encode()
                public.write_bytes(old)
                second = public_sales.save_note(root, report)
                self.assertEqual(public.read_bytes(), old)
                self.assertEqual(second.parent.name, "Updates")
                self.assertEqual(public_sales.save_note(root, report), second)
                crm_board.track_organization("예시시", str(second.relative_to(root)), vault_dir=root)
            prep = Path(generate_meeting_prep("예시시", vault=root)["vault_note"])
            prep.write_text("수정한 준비 질문", encoding="utf-8")
            updated = generate_meeting_prep("예시시", vault=root)
            self.assertNotEqual(prep, Path(updated["vault_note"]))
            self.assertEqual(prep.read_text(encoding="utf-8"), "수정한 준비 질문")

    def test_public_and_overseas_facts_are_scoped_to_company(self):
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            public = vault / crm_board.PUBLIC_SOURCES
            public.mkdir(parents=True)
            (public / "사업-12.md").write_text("# 예시시 · 체육관 건립 (2026)\n\n**자료 보완**  \n", encoding="utf-8")
            partner = vault / "Distributors" / "Candidates"
            partner.mkdir(parents=True)
            (partner / "GB-Store.md").write_text('---\ncompany: "Store"\n---\n- **출처**: https://example.org/partner\n'
                '- **원문 대조 의견**: 확인 필요\n## 1차 제안\nPRIVATE DRAFT\n', encoding="utf-8")
            dom = generate_meeting_prep("예시시", vault=vault)
            en = generate_meeting_prep("Store", vault=vault, config=EN)
            self.assertIn("체육관", dom["markdown"])
            self.assertNotIn("partner", dom["markdown"])
            self.assertIn("example.org/partner", en["markdown"])
            self.assertIn("확인 필요", en["markdown"])
            self.assertNotIn("PRIVATE DRAFT", en["markdown"])
            self.assertNotIn("체육관", en["markdown"])
            self.assertEqual(generate_meeting_prep("Stor", vault=vault)["evidence_count"], 0)
