"""Offline acceptance checks for searching both markets with one product."""

from contextlib import nullcontext, redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import outbound
import find_opportunities as find
import world_strategy


PRODUCT = "상수도 누수 탐지 장비"
RUNTIME = (11434, "test-model")
EVIDENCE_URL = "https://example.org/evidence"


def report(product=PRODUCT, *, rows=None, warnings=None):
    if rows is None:
        rows = [{
            "status": "review",
            "company": "수도 연구기관",
            "evidence_url": EVIDENCE_URL,
            "quote": "지하 관로 누수 위치 조사",
            "title": "수도관 누수",
        }]
    return {
        "product": product,
        "as_of": "2026-08-21",
        "channels": [{
            "id": "cases",
            "name": "검색 자료",
            "rows": rows,
            "warnings": warnings or [],
        }],
    }


class FindOpportunitiesTest(unittest.TestCase):
    def setUp(self):
        folder = str(Path(self.enterContext(TemporaryDirectory())).resolve())
        self.root = Path(folder).resolve() / "영업 키트"
        self.root.mkdir()
        # Never inherit the developer's installed product or suppression list.
        self.enterContext(patch.dict(os.environ, {
            "HOME": folder, "USERPROFILE": folder, "LOCALAPPDATA": folder,
            "HERMES_HOME": str(Path(folder) / ".hermes-outbound"),
        }))
        self.enterContext(patch.object(find, "ROOT", self.root))
        self.runtime = self.enterContext(
            patch.object(find.radar_strategy, "local_runtime", return_value=nullcontext(RUNTIME))
        )
        self.domestic = self.enterContext(patch.object(find.radar, "research", return_value=report()))
        self.overseas = self.enterContext(patch.object(find.world, "automate", return_value=report()))
        self.browser = self.enterContext(patch.object(find.webbrowser, "open", return_value=True))

    def cli(self, *args, local=True):
        output, errors = StringIO(), StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            code = outbound.main(["find", *(["--ai", "local"] if local else []), *args])
        return code, output.getvalue(), errors.getvalue()

    def test_default_and_chat_never_start_a_model(self):
        with patch("sys.stdin.isatty", return_value=False):
            code, message, _ = self.cli("--product", PRODUCT, local=False)
            self.assertEqual(code, 2)
            self.assertIn("AGENT-QUICKSTART.md", message)
        with patch("sys.stdin.isatty", return_value=True), patch("builtins.input", side_effect=["1",PRODUCT,""]):
            code, message, _ = self.cli(local=False)
            self.assertEqual(code, 0)
            self.assertIn(PRODUCT, message)
        self.runtime.assert_not_called()
        self.domestic.assert_not_called()
        self.overseas.assert_not_called()

    def test_connected_runtime_is_used_for_both_markets(self):
        for provider in ("codex", "claude"):
            runtime = (lambda body, timeout: body, provider)
            with patch.object(find.connected_ai, "runtime", return_value=nullcontext(runtime)) as open_cli:
                code, output, _ = self.cli("--ai", provider, "--product", PRODUCT, "--no-open", local=False)
            self.assertEqual(code, 0)
            self.assertIn(provider, output)
            self.assertNotIn("로컬 모델", output)
            open_cli.assert_called_once_with(provider, self.root)
            self.assertIs(self.domestic.call_args.args[-1], runtime)
            self.assertIs(self.overseas.call_args.args[0], runtime)
            self.assertEqual(find.radar_strategy._api(runtime[0], "chat", {"ok": 1}), {"ok": 1})
        self.runtime.assert_not_called()

    def test_cli_failure_never_falls_back(self):
        with patch.object(find.connected_ai.shutil, "which", return_value=None):
            code, output, errors = self.cli("--ai", "claude", "--product", PRODUCT, local=False)
        self.assertEqual(code, 2)
        self.assertIn("Claude Code", errors)
        self.assertIn("AGENT-QUICKSTART.md", output)
        self.runtime.assert_not_called()
        self.domestic.assert_not_called()

    def test_chat_reports_pair_only_after_review(self):
        domestic = dict(report(), review_state="reviewed")
        domestic["channels"][0]["id"] = "minutes"
        overseas = dict(report(), review_state="reviewed")
        a, b = self.root / "국내.json", self.root / "해외.json"
        a.write_text(json.dumps(domestic))
        def pair():
            b.write_text(json.dumps(overseas))
            return self.cli("--reports", str(a), str(b), "--no-open", local=False)[0]
        self.assertEqual(pair(), 0)
        for change in ({"review_state":"pending"}, {"product":"new"}, {"customer":"other"}, {"as_of":"2020-01-01"}):
            overseas = dict(report(), review_state="reviewed")
            overseas.update(change)
            self.assertEqual(pair(), 2)
        overseas = dict(report(), review_state="reviewed")
        overseas["channels"][0]["rows"][0]["evidence_url"]="javascript:alert(1)"
        self.assertEqual(pair(), 2)
        self.assertEqual(len(list(self.root.glob("output/*/index.html"))), 1)
        self.runtime.assert_not_called()
        self.domestic.assert_not_called()

    def save_profile(self):
        (self.root / "setup.json").write_text(
            json.dumps({
                "product": "  " + PRODUCT + "  ",
                "customer": "수도사업소",
                "keywords": "ERP, AI",
                "value_proposition": "SaaS 소개",
                "proof_points": "예시 납품 실적",
                "do_not_contact": ["제외기관"],
                "exclude_keywords": "가스관",
            }),
            encoding="utf-8",
        )

    def test_saved_product_runs_both_searches_and_opens_local_index(self):
        self.save_profile()
        status, output, _ = self.cli()
        self.assertEqual(status, 0)
        profile = {
            "product": PRODUCT,
            "customer": "수도사업소",
            "do_not_contact": ["제외기관"],
            "exclude_keywords": "가스관",
        }
        self.domestic.assert_called_once_with(profile, 4, False, RUNTIME)
        self.overseas.assert_called_once_with(RUNTIME, profile)
        index, = self.root.glob("output/*/index.html")
        self.assertIn(str(index), output)
        self.browser.assert_called_once_with(index.as_uri())
        text = index.read_text(encoding="utf-8")
        for basename in ("domestic.html", "overseas.html"):
            self.assertIn(f'href="{basename}"', text)
            self.assertIn(EVIDENCE_URL, index.with_name(basename).read_text(encoding="utf-8"))
        self.assertIn("자동으로 연락하지 않습니다", text)

    def test_manual_description_replaces_saved_product_and_customer(self):
        self.save_profile()
        status, _, _ = self.cli("--product", "  작업대 조명  ", "--no-open")
        self.assertEqual(status, 0)
        new_profile = self.overseas.call_args.args[1]
        self.assertEqual(new_profile["product"], "작업대 조명")
        self.assertEqual(new_profile.get("customer", ""), "")
        self.browser.assert_not_called()

    def test_missing_model_explains_how_to_continue_without_searching(self):
        self.runtime.side_effect = OSError("no localhost answer")
        status, _, errors = self.cli("--product", PRODUCT)
        self.assertEqual(status, 2)
        self.assertIn("ollama list", errors)
        self.assertIn("에이전트에서 조사하기", errors)
        self.domestic.assert_not_called()
        self.overseas.assert_not_called()
        self.browser.assert_not_called()
        self.assertFalse(list(self.root.glob("output/*")))

    def test_partial_result_keeps_working_market_and_distinguishes_error(self):
        self.overseas.side_effect = ValueError("invalid model result")
        status, _, _ = self.cli("--product", PRODUCT, "--no-open")
        self.assertEqual(status, 1)
        index, = self.root.glob("output/*/index.html")
        text = index.read_text(encoding="utf-8")
        self.assertIn("조사 중단", text)
        self.assertTrue(index.with_name("domestic.html").exists())
        self.assertNotIn('href="overseas.html"', text)

    def test_pending_ai_review_retains_files_and_returns_incomplete(self):
        for market in (self.domestic, self.overseas):
            market.return_value = dict(report(rows=[]), review_state="pending")
            code, output, _ = self.cli("--product", PRODUCT, "--no-open")
            self.assertEqual(code, 1)
            self.assertIn("관련성 검토 미완료", output)
            self.assertTrue(list(self.root.glob("output/*/index.html")))
            market.return_value = report()

    def test_completed_search_with_zero_matches_has_report_and_explains_limits(self):
        self.domestic.return_value = report(rows=[])
        self.overseas.return_value = report(rows=[], warnings=["원문 접근 제한"])
        status, output, _ = self.cli("--product", PRODUCT, "--no-open")
        self.assertEqual(status, 0)
        self.assertIn("관련 원문 없음", output)
        self.assertIn("조회 제한 · 후보 없음", output)
        index, = self.root.glob("output/*/index.html")
        self.assertTrue(index.with_name("domestic.html").exists())
        self.assertTrue(index.with_name("overseas.html").exists())

    def test_editable_product_is_escaped_in_local_report(self):
        self.cli("--product", "<script>alert(1)</script>", "--no-open")
        index, = self.root.glob("output/*/index.html")
        text = index.read_text(encoding="utf-8")
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", text)
        self.assertNotIn("<script>", text)
        self.assertIn("default-src 'none'", text)

    def test_case_search_adds_task_phrase_without_changing_original(self):
        plan = {
            "use": "물 손실 절감", "buyer": "수도사업자", "avoid": "가스관", "question": "",
            "channels": [
                {
                    "id": channel, "countries": ["GB"], "terms": ["leak detection equipment"],
                    "reason": "검증된 사례", "signal": "현장 시험",
                }
                for channel in ("cases", "ofwat")
            ],
        }
        with patch.object(world_strategy, "infer", return_value=plan):
            case_study, ofwat = world_strategy.generate(RUNTIME, {"product": PRODUCT})["channels"]
        self.assertEqual(case_study["terms"], ["leak detection equipment", "leak detection"])
        self.assertEqual(ofwat["terms"], ["leak detection equipment"])
