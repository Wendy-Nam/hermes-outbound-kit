"""Missing annual pages should trigger a bounded search for the official documents."""
import unittest
from unittest.mock import patch

import outbound  # noqa: F401
import public_archives as archive


class PublicCatalogueTests(unittest.TestCase):
    def test_missing_annual_page_finds_only_confirmed_alternative(self):
        agency = "춘천시"
        project = "신북 반다비 체육센터 건립"
        annual = archive.INDEX[agency]["budget"][0].format(year=2027)
        base = "https://www.chuncheon.go.kr/"
        draft, old, alternate = [base + name for name in ("draft", "old", "alternate")]
        candidates = {
            draft: "춘천시 2027년 예산서(안)",
            old: "춘천시 2026년 예산서",
            alternate: "춘천시 2027년 본예산",
        }

        def read(url):
            if url == annual:
                raise ValueError("공개 원문을 열 수 없습니다(HTTP 404).")
            title = candidates[url]
            return archive.Page(url, f"<title>{title}</title>"
                                '<h2>당초</h2><p>일반회계</p><a href="/budget.pdf">다운로드</a>')

        body = f"부서 정책 단위 세부   2026   2027   증 감   (단위 : 천원)\n{project}   100 150 50"
        with patch.object(archive, "search_public", return_value=[annual, draft, old, alternate]) as search, patch.object(
            archive, "read_page", side_effect=read,
        ), patch.object(archive, "read_pdf", return_value=body) as fetch:
            report = archive.research(agency, 2027, project, "budget")
        search.assert_called_once_with(agency, 2027, "budget")
        fetch.assert_called_once_with(base + "budget.pdf")
        self.assertEqual(report["amount_won"], 150000)
        self.assertEqual(report["index"], alternate)
