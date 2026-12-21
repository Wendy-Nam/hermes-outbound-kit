"""Verify scoped procurement evidence without using the network."""
from datetime import date
from unittest import TestCase
from unittest.mock import patch

from src.core import public_package as package


URL = "https://www.g2b.go.kr/pn/pnp/pnpe/UntyAtchFile/downloadFile.do?bidPbancNo=R26BK99999999&bidPbancOrd=000&fileSeq=2&fileType=&prcmBsneSeCd=01"
NOTICE = """
해솔시 수의계약 안내공고 제2026-11호

물품구매 소액수의 견적 제출 안내 공고

                                    2026. 7. 9.
                                    해 솔 시 재 무 관
1 견적에 부치는 사항
가. 건      명: 시립도서관 건립공사(기계) 관급자재(환기장치) 구매·설치
다. 기초금액: 금86,069,000원 (부가가치세 포함)
2 견적서 제출 및 개찰
  - 개시일시 2026. 7. 13. 09:00
  - 마감일시 2026. 7. 15. 10:00          11:00 이후   해솔시 회계과
"""


class PublicPackageTests(TestCase):
    def verify(self, text=NOTICE, agency="해솔시", project="시립도서관 건립", year=2026,
               as_of=date(2026, 12, 21), url=URL):
        with (
            patch.object(package, "_download", return_value=(b"%PDF-test", "application/pdf", None)),
            patch.object(package, "_extract_pdf", return_value=text),
        ):
            return package.related_notice(url, agency, project, year, as_of)

    def test_scope_amount_and_deadline(self):
        row = self.verify(url=URL + "#page=1")
        self.assertEqual(row["source"], URL)
        self.assertEqual(row["amount_won"], 86_069_000)
        self.assertEqual(row["deadline"], "2026-07-15 10:00")
        self.assertEqual(row["status"], "관련 공고 마감")
        self.assertIn("관급자재(환기장치)", row["quotes"][0])
        self.assertIn("관련 발주 한 건의 금액", row["note"])

    def test_wrong_agency_project_or_year_fails_closed(self):
        for kwargs in (
            {"agency": "누리시"},
            {"project": "시립도서관"},
            {"project": "시립도서관 구축"},
            {"year": 2025},
            {"as_of": date(2026, 6, 30)},
            {"text": NOTICE.replace("시립도서관 건립공사", "시립도서관 건립공사업무협약")},
            {"text": NOTICE.replace("해솔시 수의계약", "새해솔시 수의계약").replace("해 솔 시 재 무 관", "새해솔시 재무관")},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.verify(**kwargs)

    def test_rejects_unsafe_url_before_download(self):
        unsafe = [
            URL.replace("https://", "http://"),
            URL.replace("www.g2b.go.kr", "www.g2b.go.kr.example.com"),
            URL.replace("www.g2b.go.kr", "www.g2b.go.kr@127.0.0.1"),
            URL.replace("downloadFile.do", "%2e%2e"),
            URL + "&fileSeq=3",
            URL + "&serviceKey=hidden",
        ]
        with patch.object(package, "_download") as download:
            for url in unsafe:
                with self.subTest(url=url), self.assertRaises(ValueError):
                    package.related_notice(url, "해솔시", "시립도서관 건립", 2026, date(2026, 12, 21))
            download.assert_not_called()

    def test_missing_amount_and_invalid_deadline_raise_value_error(self):
        for text in (
            NOTICE.replace("기초금액", "계약보증금"),
            NOTICE.replace("86,069,000", "0"),
            NOTICE.replace("마감일시", "개찰일시"),
            NOTICE.replace("15. 10:00", "32. 10:00"),
            NOTICE.replace("15. 10:00", "15. 24:00"),
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.verify(text)

    def test_interval_and_same_day_timeout(self):
        text = NOTICE.split("  - 개시일시")[0] + "가. 입찰서 제출기간 : 2026. 7. 13. 09:00 ∼ 2026. 7. 15. 10:00"
        self.assertEqual(self.verify(text)["deadline"], "2026-07-15 10:00")
        self.assertEqual(self.verify(as_of=date(2026, 7, 15))["status"], "관련 공고 마감 당일")

    def test_rejects_html(self):
        with patch.object(package, "_download", return_value=(b"<html>", "text/html", None)):
            with self.assertRaisesRegex(ValueError, "PDF"):
                package.related_notice(URL, "해솔시", "시립도서관 건립", 2026, date(2026, 12, 21))
