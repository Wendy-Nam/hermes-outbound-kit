"""Offline tests for agent choice, validation and second-pass discovery."""
from argparse import Namespace
from contextlib import nullcontext
from copy import deepcopy
import io
import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import src  # noqa: F401
import radar
import radar_report
import radar_strategy as rs


PRODUCT = {"product": "물에 떠다니는 오염물을 걷어내는 소형 선박", "sender_email": "private@example.org"}
PLAN = {"use": "수면 오염물 수거", "buyer": "환경 부서와 위탁 운영사", "trigger": "하천 오염이 늘어날 때",
        "avoid": "이미 구매한 곳", "question": "",
        "channels": [{"id": "minutes", "terms": ["수질 정화", "부유 쓰레기"], "reason": "의회의 정화 예산 논의",
                      "signal": "수거선 신규 수요"}]}
ROW = dict(company="예시군의회", title="수질 정화", date="2026-12-14", stage="예산 논의", status="watch",
           next_step="확정예산 확인", quote="수질 정화용 수거선", evidence_url="https://example.org/original")


def args(**changes):
    return Namespace(**dict({"strategy": None, "limit": 2, "plan": False, "planner": "auto"}, **changes))


class TestProductStrategy(unittest.TestCase):
    def test_task_filters_out_site_only_matches_without_sending_unknown_topics(self):
        plan = deepcopy(PLAN)
        plan["channels"][0]["terms"] = ["수질검사", "수질진단", "정수장"]
        selected = rs.focus_public_tasks(plan, "정수장용 수질 측정 장비와 비공개 검출 센서")
        self.assertEqual(selected["channels"][0]["terms"], ["수질측정", "수질검사", "수질진단"])
        self.assertNotIn("비공개", str(selected))

    def test_search_task_in_minutes_without_notice_label(self):
        plan = deepcopy(PLAN)
        plan["channels"].append(dict(plan["channels"][0], id="open", terms=["수면청소선 공고"]))
        with patch("radar_strategy._api", return_value={"message": {"content": json.dumps(plan)}}):
            chosen = rs.generate((1, "model"), PRODUCT)
        for channel in chosen["channels"]:
            self.assertEqual(channel["terms"][0], "수면청소선")
            self.assertLessEqual(len(channel["terms"]), 3)

    def test_model_first_even_if_static_terms_match(self):
        product = dict(PRODUCT, product="공공기관 AI 영상 인식 수면 청소선")
        with patch("radar_strategy.local_runtime", return_value=nullcontext((1, "test"))), \
                patch("radar_strategy.generate", return_value=PLAN), \
                patch("radar_strategy.relevant", return_value={0}), \
                patch("radar.route", side_effect=AssertionError), \
                patch.dict(radar.COLLECT, minutes=lambda terms, *_: ([dict(ROW, title=terms[0])], [])):
            result = radar.execute(product, args())
        self.assertEqual(result["channels"][0]["rows"][0]["title"], "수질 정화")
        self.assertIn("수거선 신규 수요", radar_report.render([result]))
        self.assertIn("환경 부서와 위탁 운영사", radar.summary(result))
        self.assertNotIn("private@", rs.prompt(product))

    def test_in_session_plan_bypasses_model_and_rules(self):
        self.assertEqual(radar.route(PRODUCT["product"]), [])
        with patch("sys.stdin", io.StringIO(json.dumps(PLAN))), \
                patch("radar_strategy.local_runtime", side_effect=AssertionError), \
                patch.dict(radar.COLLECT, minutes=lambda *_: ([dict(ROW)], [])):
            r = radar.execute(PRODUCT, args(strategy="-"))
        self.assertEqual(r["channels"][0]["rows"][0]["quote"], ROW["quote"])
        self.assertNotIn("private@", str(r))

    def test_review_excludes_unrelated_without_adding_a_record(self):
        records = [dict(ROW), dict(ROW, title="무관한 홍보 전단"), dict(ROW, title="완료", status="closed")]
        with patch("sys.stdin", io.StringIO(json.dumps(PLAN))), patch.dict(
                radar.COLLECT, minutes=lambda *_: (records, [])):
            report = radar.execute(PRODUCT, args(strategy="-", limit=3))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "result.json"
            path.write_text(json.dumps(report))
            self.assertEqual(report["review_state"], "pending")
            final = radar.reviewed(path, "1")
            self.assertEqual([r["title"] for r in radar._active(final)], ["수질 정화"])
            self.assertEqual(final["review_state"], "reviewed")
            self.assertNotIn("홍보 전단", radar_report.render([final]))
            with self.assertRaises(ValueError):
                radar.reviewed(path, "3")

    def test_refinement_failure_tries_a_new_plan_only_once(self):
        alt = deepcopy(PLAN)
        alt["channels"][0]["terms"] = ["생태하천"]
        with patch("radar_strategy.generate", side_effect=[PLAN, alt]) as generate, \
                patch("radar_strategy.refine", side_effect=ValueError), \
                patch.dict(radar.COLLECT, minutes=lambda *_: ([], [])):
            result = radar.research(PRODUCT, 1, False, (1, "test"))
        self.assertEqual(generate.call_count, 2)
        self.assertEqual(result["channels"][0]["terms"], ["생태하천"])

    def test_only_known_actions_and_public_search_terms(self):
        for change in ({"id":"command"}, {"terms":["a@example.com"]}, {"terms":["https://localhost"]},
                       {"terms":["공사; curl"]}, {"terms":["010-0000-0000"]}, {"terms":["기밀자료"]},
                       {"terms":["사업"]}, {"terms":["누수"],"url":"https://example.org"},
                       {"id":"privacy", "terms":["엉뚱한제품"]}):
            value = dict(PLAN, channels=[dict(PLAN["channels"][0], **change)])
            with self.subTest(change=change), self.assertRaises(ValueError):
                rs.validate(value)

    def test_question_does_not_trigger_search(self):
        question = dict(PLAN, channels=[], question="누가 어떤 업무에서 사용하나요?")
        with patch("radar.route", side_effect=AssertionError):
            result = radar.investigate(PRODUCT, strategy_plan=question)
        self.assertEqual(result["channels"], [])
        self.assertIn(question["question"], radar_report.render([result]))

    def test_irrelevant_results_replan_once(self):
        alt = deepcopy(PLAN)
        alt["channels"][0]["terms"] = ["하천 청소선"]
        with patch("radar_strategy.generate", return_value=PLAN), \
                patch("radar_strategy.refine", return_value=alt) as again, \
                patch("radar_strategy.relevant", side_effect=[set(),{0}]), \
                patch.dict(radar.COLLECT, minutes=lambda terms, *_: ([dict(ROW, title=terms[0])], [])):
            result = radar.research(PRODUCT, 1, False, (1, "test"))
        again.assert_called_once()
        self.assertEqual([x["title"] for x in radar._active(result)], ["하천 청소선"])
        self.assertEqual(result["excluded"], 1)

    def test_no_model_or_invalid_json_is_explicit(self):
        with patch("radar_strategy.local_runtime", side_effect=OSError):
            r = radar.execute(PRODUCT, args())
            self.assertIn("규칙", r["planner"])
            with self.assertRaises(ValueError):
                radar.execute(PRODUCT, args(planner="local"))
        with patch("sys.stdin", io.StringIO("{}")), self.assertRaises(ValueError):
            radar.execute(PRODUCT, args(strategy="-"))

    def test_only_observed_terms_and_valid_indices(self):
        answer = {"message":{"content":json.dumps({"terms":["하천청소선","아무자료"]})}}
        with patch("radar_strategy.field_vocabulary", return_value=["하천 청소선 구매"]), \
                patch("radar_strategy._api", return_value=answer):
            rerun = rs.refine((1,"test"), PRODUCT, PLAN)
            self.assertEqual(rerun["channels"][0]["terms"], ["하천청소선"])
        with patch("radar_strategy._api", return_value={"message":{"content":'{"keep":[-1]}'}}), \
                self.assertRaises(ValueError):
            rs.relevant((1,"test"), PRODUCT, [ROW])
