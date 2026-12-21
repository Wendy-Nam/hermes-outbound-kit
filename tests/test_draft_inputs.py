from datetime import date
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import src  # noqa: F401
import copy_guard
import draft_inputs


class DraftInputTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / "hermes"
        self.home.mkdir()
        self.config = {
            "product": "쇼핑몰 상담 도구",
            "sender_company": "한곳상담",
            "sender_name": "김가람",
        }

    def test_legacy_environment_home_keeps_installed_and_local_suppression(self):
        (self.home / "do-not-contact.txt").write_text("Example Retail\n", encoding="utf-8")
        (self.home / "outbound-profile.json").write_text(
            json.dumps({"do_not_contact": ["Second Retail"]}), encoding="utf-8"
        )
        rows = [{"lead": name, "evidence_url": "https://example.com/jobs/1"}
                for name in ("Example Retail", "Second Retail", "Configured Retail", "Allowed Retail")]
        config = dict(self.config, do_not_contact="Configured Retail")
        with patch.dict("os.environ", {"HERMES_HOME": str(self.home)}), patch.object(Path, "home", return_value=self.root):
            resolved = draft_inputs.draft_home(config)
            _, allowed = draft_inputs.prepare(config, None, rows)
        self.assertEqual(resolved, self.home)
        self.assertEqual([row["lead"] for row in allowed], ["Allowed Retail"])

    def test_forecast_and_equipment_inquiries_preserve_the_original_quote(self):
        path = self.root / "review.json"
        channels = [{"id": key, "rows": [dict(company="발주기관", ref=i, title=title, quote=title,
                     stage=stage, evidence_url="https://example.org/source")]}
                    for i, (key, title, stage) in enumerate([
                        ("investment", "홀가공 · 드릴 외 장비", "투자 계획"),
                        ("software", "시스템 구축", "2027년 공공SW 수요예보")])]
        path.write_text(json.dumps(dict(product=self.config["product"], review_state="reviewed",
                                        channels=channels)), encoding="utf-8")
        _, rows = draft_inputs.prepare(self.config, path, None, self.home)
        self.assertEqual(rows[0]["detail"], "홀가공")
        self.assertIn("드릴 외 장비", rows[0]["evidence_excerpt"])
        self.assertIn("사양서", rows[0]["question"])
        self.assertIn("수요예보", rows[1]["site"])
        self.assertIn("공고", rows[1]["question"])
        _, custom = draft_inputs.prepare(dict(self.config, sender_cta="맞춤 질문"), path, None, self.home)
        self.assertEqual(custom[0]["question"], "맞춤 질문")
        channels[0]["rows"][0]["revision_unverified"] = True
        path.write_text(json.dumps(dict(product=self.config["product"], review_state="reviewed",
                                        channels=channels[:1])), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "보류"):
            draft_inputs.prepare(self.config, path, None, self.home)

    def test_explicit_home_and_install_home_take_precedence(self):
        explicit = self.root / "explicit"
        with patch.dict("os.environ", {"HERMES_HOME": str(self.home)}):
            config = dict(self.config, install_home=str(self.root / "install"))
            self.assertEqual(draft_inputs.draft_home(config, explicit), explicit)
            self.assertEqual(draft_inputs.draft_home(config), self.root / "install")

    def test_rejects_english_setting_in_korean_draft_generator(self):
        with self.assertRaisesRegex(ValueError, "한국어만.*outbound.py overseas"):
            draft_inputs.prepare(dict(self.config, draft_language="en"), None, [], self.home)

    def test_saved_report_cannot_reuse_expired_or_closed_rows(self):
        row = {"ref": 1, "title": "CS 채용", "company": "Example Retail",
               "evidence_url": "https://example.com/jobs/1", "status": "review"}
        report = {
            "review_state": "reviewed",
            "channels": [{"id": "jobs", "rows": [
                dict(row, deadline_at="2025-02-01"),
                dict(row, ref=2, deadline_at="2025-02-02T23:59:59+09:00"),
                dict(row, ref=3, status="closed"),
                dict(row, ref=4, dealine_at="2025-02-01"),
                dict(row, ref=5),
            ]}],
        }
        rows = draft_inputs.reviewed_rows(report, date(2025, 2, 2))
        self.assertEqual([item["id"] for item in rows], ["2", "5"])

    def test_explicit_product_does_not_inherit_campaign_claims_and_cta(self):
        sender = {"name": "김가람", "company": "한곳상담", "cta": "기존 솔루션을 바꾸셨나요?",
                  "value_proposition": "다른 제품의 특징", "proof_points": "이전 고객 사례",
                  "contact": "other@example.com"}
        (self.home / "sender-profile.json").write_text(json.dumps(sender), encoding="utf-8")
        style = {"schema_version": 1, "patterns": {"preferred_cta": "다른 제품 데모를 볼까요?",
                                                  "preferred_closing": "좋은 하루 보내세요."}}
        (self.home / "writing-style.json").write_text(json.dumps(style), encoding="utf-8")
        current = dict(self.config, sender_cta="게시판 상담 내역은 어떻게 찾으세요?")
        profile = draft_inputs.setup_profile(current, self.home)
        self.assertEqual(profile["angles"][0]["question"], current["sender_cta"])
        self.assertIn("쇼핑몰 상담 도구", profile["angles"][0]["benefit"][0])
        self.assertIn("좋은 하루 보내세요.", profile["sign"])
        self.assertNotIn("데모", draft_inputs.setup_profile(self.config, self.home)["angles"][0]["question"])

        new_sender = draft_inputs.draft_profile(dict(self.config, sender_name="이서연"), self.home)
        self.assertEqual(new_sender["sender_contact"], "")
        self.assertNotIn("writing_style", new_sender)


    def test_review_note_does_not_enter_sequence_body(self):
        seq = copy_guard.build_multitouch_sequence({"company": "쇼핑몰", "title": "CS 채용"}, self.config, touches=1)
        self.assertIn("발송 전에", seq[0]["review_note"])
        self.assertNotIn("발송 전", seq[0]["body"])
