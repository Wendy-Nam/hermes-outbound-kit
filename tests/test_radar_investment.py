"""Verify KIND results against the filing table and the latest discovered disclosure."""
from datetime import date
import unittest
from unittest.mock import patch

import src  # noqa: F401
from radar_investment import collect, filing_url, parse_filing, period_status

EFFECTIVE = date(2026, 12, 21)
LATEST = "https://kind.krx.co.kr/external/2026/12/15/000111/20261215000001/10601.htm"
OLDER = "https://kind.krx.co.kr/external/2026/11/15/000222/20261115000002/10001.htm"


def document(rows, unit="백만원", section="자금의 사용목적"):
    header = """
      <h2>V. %s</h2>
      <p>주요 시설 자금 상세</p><p>(단위 : %s)</p>
      <table><tr><th>구 분</th><th>세부 내용</th><th>설치시기</th><th>금액</th></tr>""" % (section, unit)
    return ("<html><body>금융위원회 귀중 2026년 12월 10일 회 사 명 : 주식회사 한빛소재 대 표 이 사 : [생략]"
            + header + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
            + "</table><h2>VI. 기타사항</h2></body></html>")


LINES = [
    ("설비 투자", "반도체 정밀가공 라인 기계장치 구입 및 설치", "2027년 1분기 ~ 2027년 4분기", "13,370"),
    ("운영자금", "반도체 생산라인 장비 유지", "2027년 1분기", "1,000"),
    ("합 계", "반도체 장비", "2027년 1분기", "16,000"),
    ("설비 투자", "반도체 소성 장비", "2025년 1분기 ~ 2026년 1분기", "14,000"),
]


class TestRadarInvestment(unittest.TestCase):
    def test_extracts_one_relevant_active_table_row(self):
        result = parse_filing(document(LINES), LATEST, ["반도체"], EFFECTIVE)
        self.assertEqual(len(result), 1)
        row = result[0]
        self.assertEqual(row["company"], "한빛소재")
        self.assertEqual(row["amount_won"], 13_370_000_000)
        self.assertEqual(row["date"], "2026-12-15")
        self.assertEqual(row["status"], "review")
        self.assertIn("2027년 4분기", row["quote"])
        self.assertEqual(row["evidence_url"], LATEST)

    def test_skips_unsupported_unit_or_section(self):
        for page in (document(LINES, unit="엔"), document(LINES, section="회사 정보")):
            self.assertEqual(parse_filing(page, LATEST, ["반도체"], EFFECTIVE), [])
        self.assertEqual(parse_filing(document(LINES), LATEST, ["도장"], EFFECTIVE), [])

    def test_official_direct_addresses_only(self):
        self.assertIsNone(filing_url(LATEST.replace("kind.krx.co.kr", "kind.krx.co.kr.other.net")))
        self.assertIsNone(filing_url(LATEST.replace("/12/15/", "/02/30/")))
        self.assertEqual(filing_url(LATEST + "#text")[0], LATEST)

    def test_does_not_revive_a_removed_item_from_older_filing(self):
        latest = document([("공장 건축", "기초 공사", "2027년 1분기", "5,000")])
        with patch("radar_web.search", return_value=[(OLDER, "구"), (LATEST, "정정")]), patch(
            "radar_web.fetch", side_effect=lambda url: (latest if url == LATEST else document(LINES)).encode()
        ):
            result, warnings = collect(["반도체"], 5, EFFECTIVE)
        self.assertEqual(result, [])
        self.assertEqual(warnings, [])

    def test_issuer_search_replaces_older_amount(self):
        revised = document([(*LINES[0][:3], "12,000")])

        def search(query, limit):
            return [(LATEST, "정정 투자설명서")] if '"한빛소재"' in query else [(OLDER, "초기 공시")]

        with patch("radar_web.search", side_effect=search), patch(
            "radar_web.fetch", side_effect=lambda url: (revised if url == LATEST else document(LINES)).encode()
        ):
            result, warnings = collect(["반도체"], 5, EFFECTIVE)
        self.assertEqual(warnings, [])
        self.assertEqual([row["evidence_url"] for row in result], [LATEST])
        self.assertEqual(result[0]["amount_won"], 12_000_000_000)

    def test_unrelated_followup_does_not_become_the_source_of_the_quote(self):
        def search(query, limit):
            return [(LATEST if '"한빛소재"' in query else OLDER, "공시")]
        other = document([("신축 공장", "기초 공사", "2027년 1분기", "3,500")])
        with patch("radar_web.search", side_effect=search), patch(
            "radar_web.fetch", side_effect=lambda url: (other if url == LATEST else document(LINES)).encode()
        ):
            result, _ = collect(["반도체"], 5, EFFECTIVE)
        self.assertEqual(result[0]["evidence_url"], OLDER)
        self.assertTrue(result[0]["revision_unverified"])
        self.assertIn(LATEST, result[0]["next_step"])

    def test_missing_column_or_unit_cannot_become_amount(self):
        for detail in (
            document(LINES).replace("<th>금액</th>", "<th>공정번호</th>"),
            document(LINES).replace("(단위 : 백만원)", ""),
        ):
            self.assertEqual(parse_filing(detail, LATEST, ["반도체"], EFFECTIVE), [])

    def test_two_digit_year_in_report_quarter(self):
        self.assertEqual(period_status("26년 1Q ~ 27년 4Q", EFFECTIVE), "review")
        self.assertEqual(period_status("2025.1Q ~ 26년 3Q", EFFECTIVE), "closed")
