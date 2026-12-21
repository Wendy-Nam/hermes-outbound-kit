"""Industrial park notice and PDF demand-table regression tests."""
import unittest
from datetime import date
from unittest.mock import patch

import src  # noqa: F401
from radar_industry import Page, _links, collect, parse_demand


SOURCE = "https://eminwon.goeul.go.kr/public/notice"
TITLE = "고을 일반산업단지계획 승인 신청에 따른 주민 의견청취 공고"
HTML = f"""
<table><tr><th>제목</th><td>{TITLE}</td><th>등록일</th><td>2026-11-18</td></tr></table>
<a href="javascript:goDownLoad('개발계획 설명서.pdf','plan.pdf','/ntishome/file/upload/ofr/ofr/20261116')">
  개발계획 설명서 첨부
</a>
"""
LAYOUT = """표지\f
머리말    고을 일반산업단지 조성사업
3. 입주수요조사 자료
 연번   업체명             산업분류코드      입주희망면적(㎡)      비고
         합계                     2개          55,000         -
                                                15,000
      1      예시산업(주)           C29, C30                    -
                                            (확장부지 희망면적)

      2       ㈜예시제작소              C24         40,000        -
4. 부록
     3      표밖산업                  C29         5,000
"""


class IndustrialRadarTests(unittest.TestCase):
    def test_reads_official_pdf_rows_including_wrapped_cell(self):
        rows = parse_demand(LAYOUT)
        self.assertEqual(
            [(row["company"], row["area_sqm"], row["page"]) for row in rows],
            [("예시산업(주)", 15000, 2), ("㈜예시제작소", 40000, 2)],
        )
        self.assertEqual(rows[0]["industry_codes"], "C29, C30")
        self.assertEqual(rows[0]["project"], "고을 일반산업단지 조성사업")
        self.assertEqual(parse_demand(LAYOUT.replace("입주수요조사", "계약업체명단")), [])

    def test_attachment_download_parameters_and_supported_hosts(self):
        links = _links(Page(HTML), SOURCE)
        self.assertEqual(len(links), 1)
        self.assertTrue(links[0].startswith("https://eminwon.goeul.go.kr/emwp/jsp/ofr/FileDown.jsp?"))
        self.assertEqual(_links(Page(HTML.replace("plan.pdf", "../plan.pdf")), SOURCE), [])
        self.assertEqual(_links(Page('<a href="https://example.org/plan.pdf">개발계획 설명서</a>'), SOURCE), [])

    @patch("radar_industry._index_candidates", return_value=[])
    @patch("radar_web.search", return_value=[(SOURCE, TITLE), ("http://foo.org/plan.pdf", TITLE)])
    @patch("radar_industry._download", side_effect=[(HTML.encode(), "text/html", None),
                                                    (b"%PDF-document", "application/pdf", None)])
    @patch("radar_industry._extract_pdf", return_value=LAYOUT)
    def test_collect_uses_original_document_and_returns_structured_provenance(self, *_):
        rows, warnings = collect(["공장", "자동화"], 1, date(2026, 12, 21))
        self.assertEqual(warnings, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["details"]["area_sqm"], 15000)
        self.assertEqual(rows[0]["details"]["notice_url"], SOURCE)
        self.assertTrue(rows[0]["evidence_url"].endswith("#page=2"))
        self.assertEqual(rows[0]["date"], "2026-11-18")
        self.assertEqual(rows[0]["status"], "watch")
