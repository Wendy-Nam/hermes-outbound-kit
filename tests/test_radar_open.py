"""General official notices use document facts, including expiry."""
from datetime import date
from io import BytesIO
from zipfile import ZipFile
import unittest
from unittest.mock import patch

import src  # noqa: F401
import radar_open as source

TODAY = date(2026, 12, 21)
URL = "https://example.go.kr/board/notice/view"
TITLE = "청운군 악취저감시설 운영용 약품 구매 수의견적 제출 안내"


def notice(title=TITLE, posted="2026-12-19", body=""):
    return f"""<!doctype html><title>입찰공고 | 청운군청</title><h3>{title}</h3>
    <dl><dt>등록일</dt><dd>{posted}</dd></dl><p>{body}</p>"""


class TestOpenRadar(unittest.TestCase):
    def test_article_title_date_and_topic_come_from_original(self):
        row = source._read_notice(URL, notice(body="문의 010-0000-0000"), ["악취 저감 시설"], TODAY)
        self.assertEqual(row["company"], "청운군청")
        self.assertEqual(row["date"], "2026-12-19")
        self.assertEqual(row["evidence_url"], URL)
        self.assertEqual(row["status"], "review")
        self.assertNotIn("010-0000-0000", str(row))
        self.assertIsNone(source._read_notice(URL, notice(), ["누수탐사"], TODAY))

    def test_fresh_notice_required(self):
        for posted in ["", "2026-08-19", "2026-12-22", "2026-12-32"]:
            self.assertIsNone(source._read_notice(URL, notice(posted=posted), ["악취저감시설"], TODAY))
        for label in ["선정 결과 공고", "취소공고", "기간제근로자 공개채용 공고"]:
            self.assertIsNone(source._read_notice(URL, notice(TITLE + " " + label), ["악취저감시설"], TODAY))

    def test_applicant_window_in_original(self):
        for body in ["공모기간 2026. 12. 9.(수) ~ 12. 11.(금)",
                     "접수마감일 2026년 12월 20일",
                     "접수 기간 2026.12.01 ~ 12.15 개찰일 2026.12.25",
                     "제출 기간 2026.12.15 16:00까지",
                     "제출 기간 2026.12.15(화) 16:00까지",
                     "제출 기간: 2026-12-03 ~ 2026-12-19"]:
            self.assertIsNone(source._read_notice(URL, notice(body=body), ["악취저감시설"], TODAY))
        for body in ["접수 기간 2026. 12. 19. ~ 12. 28.",
                     "접수 기간 2026. 12. 19. ~ 1. 4.",
                     "접수 기간 2026. 12. 19. ~ 2027. 1. 4."]:
            self.assertIsNotNone(source._read_notice(URL, notice(body=body), ["악취저감시설"], TODAY))

    def test_page_title_and_link_headings_are_insufficient(self):
        listing = (f"<title>{TITLE}</title><h2>고시공고 목록</h2>"
                   f'<th><a href="/article">{TITLE}</a></th><p>등록일: 2026-12-20</p>')
        self.assertIsNone(source._read_notice(URL, listing, ["악취저감시설"], TODAY))

    def test_open_web_discovery_rejects_snippets_and_untrusted_domains(self):
        matches = [(URL, TITLE), ("https://news.example.com/article", TITLE),
                   ("https://fake.go.kr.evil.com/article", TITLE)]
        with patch("radar_open.web.search", return_value=matches) as search, \
                patch("radar_open._download", return_value=(notice().encode(), "text/html", "utf-8")) as read:
            rows, warnings = source.collect(["악취저감시설", "https://internal.example/secret"], 3, TODAY)
        self.assertEqual(len(rows), 1)
        self.assertFalse(warnings)
        read.assert_called_once_with(URL)
        self.assertTrue(all('악취저감시설' in str(call) for call in search.call_args_list))
        self.assertNotIn("secret", str(search.call_args_list))

    def test_known_hwpx_cutoff_is_checked_before_returning_candidate(self):
        html = notice() + ("""<form action="https://eminwon.example.go.kr/emwp/jsp/ofr/FileDownNew.jsp">
            <a href="javascript:goDownLoad('공고문.hwpx','notice.hwpx','/ntishome/file/upload/ofr/ofr/20261219')">공고문</a>""")
        data = BytesIO()
        with ZipFile(data, "w") as output:
            output.writestr("Contents/section0.xml", "<notice>"
                            "입찰개시일자 입찰마감일시 개찰일시 개찰장소 "
                            "2026. 12. 19. 09:00 2026. 12. 20. 10:00</notice>")
        with patch("radar_open.web.search", return_value=[(URL, TITLE)]), patch(
                "radar_open._download", side_effect=[
                    (html.encode(), "text/html", "utf-8"), (data.getvalue(), "application/zip", None)]):
            rows, warnings = source.collect(["악취저감시설"], 3, TODAY)
        self.assertEqual(rows, [])
        self.assertEqual(warnings, [])

    def test_unreadable_original_produces_warning(self):
        with patch("radar_open.web.search", return_value=[(URL, TITLE)]), \
                patch("radar_open._download", side_effect=ValueError("unreadable")):
            rows, warnings = source.collect(["악취저감시설"], 3, TODAY)
        self.assertFalse(rows)
        self.assertEqual(len(warnings), 1)


if __name__ == "__main__":
    unittest.main()
