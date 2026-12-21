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
