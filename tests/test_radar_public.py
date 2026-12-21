"""Tests for the public forecasts and entrustment bill sources."""
from datetime import date
from html import escape
import json
from urllib.parse import parse_qs, urlsplit
import unittest
from unittest.mock import patch

import src  # noqa: F401
import radar_public as source

DAY = date(2026, 12, 21)
FACILITY = "가온구 복지센터 민간위탁 재위탁 동의안"


def forecast(headers, cells):
    return '<table class="demand-table"><thead><tr>' + "".join(
        f"<th><button><span>{h}</span><i>↕</i></button></th>" for h in headers
    ) + "</tr></thead><tbody><tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr></tbody></table>"


def bill(result="원안가결", vote="2026-03-14", title=FACILITY):
    return f"""<span id='contentSj'>{title}<span></th>
    <tr><th scope="row">제공기관</th><td>서울특별시 가온구의회</td></tr>
    <tr><th scope="row">제안일</th><td>2026-03-02</td></tr>
    <table summary="본회의정보"><tr><th>의결일</th><th>처리결과</th></tr>
    <tr><td></td><td></td><td></td><td>{vote}</td><td>{result}</td></tr></table>"""


class PublicSourceTests(unittest.TestCase):
    def test_software_uses_release_year_then_verifies_project(self):
        releases = '''<nav class="demand-year-tabs">
        <a href="/demandForecastList.do?sheetIndex=4&amp;releaseId=9002"><span>2027년</span></a>
        <a href="/demandForecastList.do?sheetIndex=4&amp;releaseId=9001"><span>2026년</span></a>
        </nav>'''
        row = forecast(("번호", "기관명", "사업명", "사업개요", "당해사업금액(자체)", "발주여부", "발주시기"),
                       ("1", "예시기관", "민원 자동분류", "접수 시간을 줄이는 상담 시스템", "100,000,000", "미발주", "1분기"))
        other = row.replace("민원", "홈페이지")
        def fixture(url):
            if url == source.FORECAST:
                return releases
            params = parse_qs(urlsplit(url).query)
            self.assertEqual(params["searchKeyword"], ["민원"])
            if params["sheetIndex"] == ["3"]:
                return '<table class="demand-table">검색 결과가 없습니다.</table>'
            return row if params["releaseId"] == ["9002"] else other

        with patch.object(source, "_get", side_effect=fixture):
            records, warnings = source.software(["민원"], 4, DAY)
        self.assertEqual(warnings, [])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["company"], "예시기관")
        self.assertEqual(records[0]["amount_won"], 100000000)
        self.assertIn("2027년", records[0]["stage"])
        self.assertIn("예보상 발주여부 미발주", records[0]["quote"])
        self.assertIn("발표 당시 기준", records[0]["next_step"])
        self.assertIn("민원 자동분류", parse_qs(urlsplit(records[0]["evidence_url"]).query)["searchKeyword"])

    def test_software_keeps_results_from_each_search_term(self):
        releases = """<nav class="demand-year-tabs">
        <a href="/demandForecastList.do?sheetIndex=4&amp;releaseId=9002"><span>2027년</span></a>
        <a href="/demandForecastList.do?sheetIndex=4&amp;releaseId=9001"><span>2026년</span></a>
        </nav>"""
        terms = ["생성형 AI", "상담 자동화", "정보화전략계획"]
        searched = set()

        def fixture(url):
            if url == source.FORECAST:
                return releases
            params = parse_qs(urlsplit(url).query)
            term = params["searchKeyword"][0]
            searched.add(term)
            if params["sheetIndex"] == ["3"]:
                return "검색 결과 0건"
            row = forecast(("기관명", "사업명", "발주시기", "발주여부"),
                           ("예시시", f"{term} A", "1분기", "미발주"))
            return row.replace("</tbody>", f"<tr><td>예시시</td><td>{term} B</td>"
                               f"<td>1분기</td><td>미발주</td></tr></tbody>")

        with patch.object(source, "_get", side_effect=fixture):
            records, warnings = source.software(terms, 3, DAY)

        self.assertEqual(warnings, [])
        self.assertEqual(searched, set(terms))
        self.assertEqual([r["title"] for r in records], [f"{term} A" for term in terms])
        self.assertTrue(all(r["stage"].startswith("2027년") for r in records))

    def test_past_forecast_window_needs_current_status_review(self):
        row = forecast(("기관명", "사업명", "발주시기", "발주여부"),
                       ("예시시", "민원 시스템 개선", "2분기", "미발주"))
        self.assertEqual(source._forecast_rows(row, "민원", 2026, 4, "9", DAY)[0]["status"], "review")
        self.assertEqual(source._forecast_rows(row, "민원", 2027, 4, "9", DAY)[0]["status"], "watch")

    def test_outsourcing_opens_official_bill_and_deduplicates(self):
        candidate = escape(f"의안정보┼{FACILITY}┼서울특별시 가온구의회┼2026-03-02┼위원회┼CLIKC123┼bill┼1")
        listing = "var result = eval(" + json.dumps([{"collection": "bill", "list": [
            {"row": f'<input value="{candidate}">'}]*2,
        }]) + ");"
        def fixture(url):
            return listing if url.startswith(source.CLIK_SEARCH) else bill()

        with patch.object(source, "_get", side_effect=fixture) as get:
            records, warnings = source.outsourcing(["복지센터"], 3, DAY)
        self.assertEqual(len(records), 1)
        self.assertEqual(get.call_count, 2)
        self.assertEqual(warnings, [])
        self.assertEqual(records[0]["company"], "서울특별시 가온구")
        self.assertIn("2026-03-14 원안가결", records[0]["quote"])
        self.assertNotIn("amount_won", records[0])
        self.assertIn("CLIKC123", records[0]["evidence_url"])

    def test_bid_metadata_does_not_substitute_for_original(self):
        url = source.CLIK_BILL + "?DOCID=CLIKC123"
        self.assertIsNone(source._bill_record(bill(title="다른 사업"), url, FACILITY, DAY))
        self.assertIsNone(source._bill_record(bill(result="부결"), url, FACILITY, DAY))
        self.assertIsNone(source._bill_record(bill(vote="2027-01-02"), url, FACILITY, DAY))
        proposal = source._bill_record(bill(result="", vote=""), url, FACILITY, DAY)
        self.assertEqual(proposal["date"], "2026-03-02")
        self.assertEqual(proposal["stage"], "민간위탁 동의안 제안")

    def test_source_unavailable_is_reported(self):
        with patch.object(source, "_get", side_effect=ValueError("unavailable")):
            for method in [source.outsourcing, source.software]:
                records, warnings = method(["정보화"], 3, DAY)
                self.assertEqual(records, [])
                self.assertEqual(len(warnings), 1)
