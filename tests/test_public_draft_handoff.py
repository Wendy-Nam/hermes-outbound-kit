from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import src  # noqa: F401
import draft_inputs


TODAY = date(2026, 12, 21)
PLAN = "https://example.go.kr/plan.pdf"
BUDGET = "https://example.go.kr/budget.pdf"
REPORT = {
    "agency": "예시시", "project": "누리 체육센터 건립", "year": 2026, "as_of": TODAY.isoformat(),
    "demo": False, "action": "발주 여부 확인", "review_required": True,
    "sent": False, "eligibility_status": "not_assessed",
    "docs": {
        "plan": {"source": PLAN, "status": "사업명 확인", "quotes": ["누리 체육센터 건립 총사업비 100억 원"]},
        "budget": {"source": BUDGET, "status": "예산서 대조", "quotes": [],
                   "history": [{"source": BUDGET, "quote": "누리 체육센터 건립 5,100,000"}]},
        "g2b": {"records": []},
    },
}


class PublicDraftTest(unittest.TestCase):
    def test_evidence_preserves_original_source_and_newest_budget_row(self):
        plan = draft_inputs.public_report_rows(REPORT, "plan", TODAY)[0]
        budget = draft_inputs.public_report_rows(REPORT, "budget", TODAY)[0]
        self.assertEqual((plan["lead"], plan["evidence_url"], plan["detail"]),
                         ("예시시", PLAN, "누리 체육센터 건립"))
        self.assertEqual(budget["evidence_excerpt"], "누리 체육센터 건립 5,100,000")

    def test_missing_unconfirmed_and_unofficial_sources_are_rejected(self):
        for overrides in ({"source": "plan.pdf"}, {"source": "https://search.example.com/query"},
                          {"status": "미확인"}, {"quotes": ["다른 기관의 예산"]}):
            report = deepcopy(REPORT)
            report["docs"]["plan"].update(overrides)
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                draft_inputs.public_report_rows(report, "plan", TODAY)

    def test_demo_and_expired_project_are_rejected(self):
        for overrides in ({"demo": True}, {"action": "마감·취소"}, {"action": "신규 구매 제외"}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                draft_inputs.public_report_rows(dict(REPORT, **overrides), "plan", TODAY)
        report = deepcopy(REPORT)
        report["docs"]["g2b"]["records"] = [
            {"stage": "bid_notice", "status": "open", "expected_period": "2026-12-20"},
        ]
        with self.assertRaisesRegex(ValueError, "마감"):
            draft_inputs.public_report_rows(report, "plan", TODAY)

    def test_cli_requires_explicit_source_and_keeps_amount_out_of_draft(self):
        config = dict(product="체육센터 입장 키오스크", sender_company="입장온", sender_name="김가람")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            source, profile = folder / "public.json", folder / "setup.json"
            source.write_text(json.dumps(dict(REPORT, as_of="2024-01-01")), encoding="utf-8")
            profile.write_text(json.dumps(config), encoding="utf-8")
            command = [sys.executable, "outbound.py", "draft", "generate",
                       "--profile", str(profile), "--leads", str(source), "--out", str(folder / "draft"),
                       "--home", str(folder), "--copy-guard", "--html", str(folder / "panel.html")]
            def invoke(*options):
                return subprocess.run([*command, *options], capture_output=True, text=True,
                                      cwd=Path(__file__).resolve().parents[1])
            result = invoke()
            self.assertEqual(result.returncode, 2)
            self.assertIn("--public-source", result.stderr)
            result = invoke("--public-source", "plan")
            self.assertEqual(result.returncode, 0, result.stderr)
            item = json.loads((folder / "draft.json").read_text(encoding="utf-8"))[0]
            self.assertIn("업무계획서에서 ‘누리 체육센터 건립’ 관련 내용을 확인했습니다.", item["body"])
            self.assertNotIn("100억", item["body"])
            self.assertNotIn("100억", item["dm"])
            self.assertTrue(item["qa"]["passed"])
            self.assertTrue(item["dm_qa"]["passed"])
            self.assertIn(PLAN, (folder / "panel.html").read_text(encoding="utf-8"))
            (folder / "do-not-contact.txt").write_text("예시시\n", encoding="utf-8")
            result = invoke("--public-source", "plan")
            self.assertEqual(result.returncode, 2)
            self.assertIn("연락 금지 목록", result.stderr)
