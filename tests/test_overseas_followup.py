import json
from pathlib import Path
import tempfile
import unittest

import src  # noqa: F401
import distributor_finder as overseas


def row(name, role, **fields):
    return {
        "company": name, "country": "US", "role": role, "status": "review",
        "title": "Published deployment", "stage": "Public case study",
        "quote": f"Customer support implementation by {name}",
        "evidence_url": "https://example.org/deployment",
        "next_step": "Confirm portfolio and territory.",
        **fields,
    }


def report(*rows, state="reviewed"):
    return {
        "review_state": state,
        "channels": [{"id": "cases", "countries": ["US"], "rows": list(rows)}],
    }


class OverseasFollowupTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "report.json"

    def import_report(self, data, **options):
        self.path.write_text(json.dumps(data), encoding="utf-8")
        return overseas.import_distributors_file(self.path, **options)

    def test_reviewed_report_imports_partners_and_preserves_evidence(self):
        selected = [
            row("Integrator", "partner"), row("Reseller", "distributor"),
            row("Brand owner", "buyer"), row("Closed firm", "distributor", deadline="2000-01-01"),
            row("Market statistic", "context"),
        ]
        candidates = self.import_report(report(*selected))
        self.assertEqual([item["company"] for item in candidates], ["Integrator", "Reseller"])
        self.assertEqual(candidates[0]["role"], "partner")
        self.assertEqual(candidates[0]["description"], selected[0]["quote"])
        self.assertEqual(candidates[0]["source_url"], selected[0]["evidence_url"])
        self.assertEqual([item["company"] for item in self.import_report(report(*selected), mode="end_user")], ["Brand owner"])
        self.assertEqual(self.import_report(report(*selected), target_countries=["DE"]), [])

    def test_unreviewed_and_incompatible_reports_are_diagnosed(self):
        for raw in (report(row("Shop", "buyer"), state="pending"), {"unrelated": "raw"}, [{"title": "raw"}]):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    self.import_report(raw)
        self.assertEqual(self.import_report(report()), [])
        self.assertEqual(self.import_report({"items": [{"company": "Shop", "country": "GB"}]})[0]["company"], "Shop")

    def test_sender_and_product_translation_are_required(self):
        profile = {"product": "온라인 쇼핑몰 상담 프로그램"}
        for draft in (overseas.draft_distributor_sequence, overseas.draft_end_user_sequence):
            for lang in ("en", "ja", "de", "ko"):
                with self.subTest(draft=draft, lang=lang):
                    result = draft(row("Shop", "distributor"), profile, locale=lang)
                    self.assertEqual(result["status"], "needs_input")
                    self.assertFalse(result["qa_touch_1"]["passed"])
                    self.assertEqual(result["qa_touch_1"]["score"], 0)
                    self.assertEqual(result["touch_1"], "")
                    self.assertEqual(result["touch_2"], "")
                    self.assertIn("발신", " ".join(result["qa_touch_1"]["issues"]))
                    if lang != "ko":
                        self.assertIn("--product-names", " ".join(result["qa_touch_1"]["issues"]))

    def test_localized_product_and_verified_identity_in_both_messages(self):
        translations = {"en": "customer support inbox", "ja": "問い合わせ管理ツール", "de": "Kundenservice-Software"}
        profile = {
            "product": "상담 프로그램", "sender_name": "Wendy Nam", "sender_company": "Example Software",
            "proof_points": "samples and partner margin tiers are ready to share",
        }
        for draft in (overseas.draft_distributor_sequence, overseas.draft_end_user_sequence):
            for lang, product in translations.items():
                with self.subTest(draft=draft, lang=lang):
                    result = draft(row("Shop", "distributor"), profile, locale=lang, product_names=translations)
                    self.assertEqual(result["status"], "draft")
                    for key in ("subject", "touch_1", "touch_2"):
                        self.assertIn(product, result[key])
                        self.assertNotRegex(result[key], r"[가-힣]")
                    for key in ("touch_1", "touch_2"):
                        self.assertIn("Wendy Nam", result[key])
                        self.assertNotRegex(result[key], r"(?i)samples|margin|manufactur|certifications|MOQ|Muster|サンプル")
