import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src  # noqa: E402,F401
import public_discovery as discovery  # noqa: E402


def search_page(*keys):
    group = {
        "collection": "minutes",
        "total": len(keys),
        "list": [
            {"row": f'<input value="지방의회 회의록┼제1회 &amp; 제1차 본회의┼A시의회┼2026-12-17┼┼{key}┼minutes">'}
            for key in keys
        ],
    }
    return f"<script>var result = eval({json.dumps([group], ensure_ascii=False)});</script>"


class PublicDiscoveryTests(unittest.TestCase):
    def test_read_and_verify_real_text(self):
        with (
            patch.object(discovery, "_search_page", return_value=search_page("CLIKR123")),
            patch("public_documents.read_document", return_value="○ 본회의 2026년 12월 17일 노후\n 컴퓨터 교체를 검토합니다."),
        ):
            [row] = discovery.discover("노후 컴퓨터")
        self.assertEqual(row["error"], "")
        self.assertEqual(row["title"], "제1회 & 제1차 본회의")
        self.assertEqual(row["date"], "2026-12-17")
        self.assertEqual(row["url"], discovery.VIEW_URL + "CLIKR123")
        self.assertIn("노후 컴퓨터 교체", row["quote"])

    def test_approximate_search_match_is_flagged(self):
        with (
            patch.object(discovery, "_search_page", return_value=search_page("CLIKR123")),
            patch("public_documents.read_document", return_value="본회의 2026년 12월 17일 프린터를 교체합니다."),
        ):
            [row] = discovery.discover("노후 컴퓨터")
        self.assertEqual(row["quote"], "")
        self.assertIn("일치하는 구절", row["error"])

    def test_stale_date_and_per_document_failure_are_flagged(self):
        with (
            patch.object(discovery, "_search_page", return_value=search_page("CLIKR123", "CLIKC124")),
            patch("public_documents.read_document", side_effect=[
                "본회의 2026년 12월 16일 노후 컴퓨터 교체",
                ValueError("원문 차단"),
            ]),
        ):
            stale, blocked = discovery.discover("노후 컴퓨터")
        self.assertIn("회의 날짜", stale["error"])
        self.assertEqual(blocked["error"], "원문 차단")

    def test_duplicate_or_invalid_id_is_skipped_with_limit(self):
        page = search_page("CLIKR123", "CLIKR123", "https://bad.example", "CLIKC124", "CLIKC125")
        rows = discovery._parse_rows(page, 2)
        self.assertEqual([row["url"] for row in rows], [discovery.VIEW_URL + "CLIKR123", discovery.VIEW_URL + "CLIKC124"])

    def test_empty_results_distinguished_from_changed_or_blocked_page(self):
        self.assertEqual(discovery._parse_rows(search_page(), 2), [])
        for page in ("<title>접근 제한</title>", "var result = eval(malicious());", search_page("bad")):
            with self.subTest(page=page), self.assertRaises(ValueError):
                discovery._parse_rows(page, 2)

    def test_invalid_parameters_never_query_site(self):
        with patch.object(discovery, "_search_page") as page:
            with self.assertRaises(ValueError):
                discovery.discover(" ")
            with self.assertRaises(ValueError):
                discovery.discover("유지보수", limit=100)
        page.assert_not_called()


class FindMinutesTests(unittest.TestCase):
    def test_research_returns_only_exact_project_from_verified_council_and_date(self):
        def fallback_search(query):
            if query != "신북 체육센터 건립":
                return search_page()
            rows = [
                {"row": '<input value="회의록┼본회의┼인천광역시 A구의회┼2026-12-17┼┼CLIKR19">'},
                {"row": '<input value="회의록┼본회의┼A시의회┼2025-12-17┼┼CLIKR29">'},
                {"row": '<input value="회의록┼본회의┼강원특별자치도 A시의회┼2026-12-17┼┼CLIKR39">'},
            ]
            return "var result = eval(" + json.dumps(
                [{"collection": "minutes", "list": rows}], ensure_ascii=False
            ) + ")"

        body = (
            "A시의회 본회의 2026년 12월 17일 ○ 위원장 "
            "다음은 신북\n 체육센터 건립 검토입니다. 신북 체육센터 건립에 13억 원을 요청했습니다."
        )
        with (
            patch.object(discovery, "_search_page", side_effect=fallback_search) as search,
            patch("public_documents.read_document", return_value=body) as read,
        ):
            result = discovery.find_minutes("A시청", "신북 체육센터 건립", 2026, "공공체육")
        self.assertEqual(search.call_count, 3)
        read.assert_called_once_with(discovery.VIEW_URL + "CLIKR39")
        self.assertEqual(result["status"], "발언 확인")
        self.assertEqual(result["date"], "2026-12-17")
        self.assertIn("13억 원을 요청", result["quotes"][0])

    def test_research_reports_wrong_document_header_as_unreadable(self):
        with (
            patch.object(discovery, "_search_page", return_value=search_page("CLIKR123")),
            patch("public_documents.read_document", return_value="B시의회 2026년 12월 17일 신북 체육센터 건립"),
        ):
            result = discovery.find_minutes("A시", "신북 체육센터 건립", 2026)
        self.assertEqual(result["status"], "열람 실패")
        self.assertEqual(result["quotes"], [])

    def test_research_rejects_a_similar_project(self):
        with (
            patch.object(discovery, "_search_page", return_value=search_page("CLIKR123")),
            patch("public_documents.read_document", return_value="A시의회 2026년 12월 17일 다른 체육센터 건립"),
        ):
            result = discovery.find_minutes("A시", "신북 체육센터 건립", 2026)
        self.assertEqual(result["status"], "미확인")
        self.assertEqual(result["source"], "")

    def test_research_reports_failed_portal(self):
        with patch.object(discovery, "_search_page", side_effect=ValueError("접근 제한")):
            result = discovery.find_minutes("A시", "신북 체육센터 건립", 2026)
        self.assertEqual(result["status"], "열람 실패")
