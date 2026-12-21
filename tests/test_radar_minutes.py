"""Verify original-evidence filtering for agent-generated council search terms."""
from datetime import date
import unittest
from unittest.mock import patch

import src  # noqa: F401
import radar_minutes as minutes


DAY = date(2026, 12, 21)
ROW = {"council": "경기도 가온시의회", "title": "예산결산특별위원회",
       "date": "2026-11-08", "url": "https://clik.nanet.go.kr/minutes/viewer.do?collection=minutes&DOCID=CLIKC123"}
HEADER = "제12회 가온시의회 예산결산특별위원회회의록 일 시 2026년 11월 8일 "


class TestRadarMinutes(unittest.TestCase):
    def test_agent_term_detected_despite_spacing_and_planning_only(self):
        body = HEADER + " 보고드립니다. 맨홀 추락 방지 장비 구입비를 계상하였습니다. 원안과 달라질 수 있습니다."
        with patch.object(minutes, "_search_page", return_value="listing") as search, \
                patch.object(minutes, "_parse_rows", return_value=[ROW]), \
                patch.object(minutes, "read_document", return_value=body):
            rows, warnings = minutes.collect(["맨홀 추락방지"], 2, DAY)
        search.assert_called_once_with("맨홀 추락방지")
        self.assertEqual(warnings, [])
        self.assertEqual(rows[0]["company"], ROW["council"])
        self.assertIn("맨홀 추락 방지", rows[0]["quote"])
        self.assertNotIn("amount_won", rows[0])
        self.assertEqual(rows[0]["stage"], "회의록에 계획·예산 논의")

    def test_no_hit_or_bad_identity_does_not_create_a_lead(self):
        self.assertEqual(minutes._evidence(ROW, HEADER + "녹조 제거 작업을 완료했습니다.", ["맨홀"]), [])
        for bad in (HEADER.replace("가온시의회", "다른시의회"), HEADER.replace("11월", "10월")):
            with self.assertRaises(ValueError):
                minutes._evidence(ROW, bad + "맨홀 추락 방지 장비 구입비를 계상했습니다.", ["맨홀"])

    def test_completion_is_closed_and_another_sentence_is_not_purchase_evidence(self):
        matched = minutes._evidence(ROW, HEADER + "공원에 왔습니다. 맨홀 추락방지 시설 설치를 완료했습니다.", ["맨홀 추락방지"])
        self.assertEqual(matched[0][1]["status"], "closed")
        unrelated = minutes._evidence(ROW, HEADER + "맨홀 추락방지 안내입니다. 정수장 건물 공사비를 계상했습니다.", ["맨홀"])
        self.assertEqual(unrelated, [])
        question = minutes._evidence(ROW, HEADER + "맨홀 추락방지 시설 설치를 완료했습니까?", ["맨홀"])
        self.assertEqual(question, [])

    def test_negation_and_other_municipality_are_not_local_plans(self):
        for passage in (
            "누수탐사 비용을 편성하지 않았습니다.",
            "누수탐사 용역은 내년도 예산에 편성할 계획이 없습니다.",
            "다른 도시는 누수탐사 예산을 3억원 계상하였습니다.",
            "타 지자체의 누수탐사 용역이 올해 예산에 편성되었습니다.",
            "누수탐사 사업은 예산에 미반영되었습니다.",
        ):
            with self.subTest(passage=passage):
                self.assertEqual(minutes._evidence(ROW, HEADER + " 답변입니다. " + passage, ["누수탐사"]), [])

    def test_temporary_record_does_not_claim_budget(self):
        fragment = HEADER + " [임시회의록] 맨홀 추락방지 장비 구입비를 계상하였습니다."
        found = minutes._evidence(ROW, fragment, ["맨홀"])[0][1]
        self.assertEqual(found["status"], "review")
        self.assertIn("임시회의록", found["details"])

    def test_input_with_no_safe_phrases_makes_no_query(self):
        with patch.object(minutes, "_search_page") as search:
            self.assertEqual(minutes.collect(["https://example.org/x", "u@example.org"], 2, DAY), ([], []))
        search.assert_not_called()
