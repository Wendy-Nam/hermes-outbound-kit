"""Regression coverage for prior-year minutes and adopted utility budget attachments."""
import unittest
from unittest.mock import patch

import outbound  # Load the CLI's public sales modules.
import public_archives
import public_discovery
import public_sales

PROJECT = "상수도관 스마트 누수탐사 용역"
AGENCY = "울산광역시"
MINUTES = public_discovery.VIEW_URL + "CLIKR900"
MEDIA = "https://www.ulsan.go.kr/u/media/data.do?mediaId=MEDIA_00000000009257"
DRAFT = MEDIA.replace("9257", "9999")
ANNUAL = public_archives.ULSAN_BUDGET + "?mId=001003001020000000"
PDF = """[ 시설관리부 ]
●구분 : 사업예산 ●분야부문 : 환경(6), 상하수도·수질
●정책사업 : 상수도 운영 ●단위사업 : 상수도 공급 ●세부사업 : 신속한 누수탐사 및 복구
                                                              (단위 : 천원)
                                               전 년 도
구 분 , 정 책 사 업 , 단 위 사 업 , 세 부 사 업 , 목     예 산 액                  증 감
                                               예 산 액
    214 수선유지교체비                         2,778,700   1,978,700  800,000
     ○스마트 누수탐사 용역          300,000,000원×1식 =      300,000
"""


def listing():
    markup = f"""<title>2027년 예산서</title>
    <a href="{MEDIA}" title="[새창]2027년예산서_당초_상수도사업특별회계_지출예산서 다운로드">첨부파일</a>
    <a href="{DRAFT}" title="[새창]2027년예산서_당초(안)_상수도사업특별회계_지출예산서 다운로드">첨부파일</a>"""
    return public_archives.Page(ANNUAL, markup)


class PublicFollowupTests(unittest.TestCase):
    def test_prior_year_minutes_require_relevant_fiscal_year(self):
        row = {"url": MINUTES, "council": "울산광역시의회", "date": "2026-11-30"}
        sample = ("제269회울산광역시의회(제2차정례회) 일시 2026년11월30일 "
                  "2026년도 추가경정예산안 심사를 마쳤습니다. "
                  "다음은 2027년도 본예산안입니다. 상수도관 스마트 누수탐사 용역 3억 원을 편성했습니다.")
        with patch.object(public_discovery, "_search_page", return_value=""), patch.object(
            public_discovery, "_parse_rows", return_value=[row]
        ), patch("public_documents.read_document", side_effect=[sample, sample.replace("2027년도", "2028년도")]):
            found = public_discovery.find_minutes(AGENCY, PROJECT, 2027)
            wrong_year = public_discovery.find_minutes(AGENCY, PROJECT, 2027)
        self.assertEqual(found["status"], "발언 확인")
        self.assertEqual(found["date"], "2026-11-30")
        self.assertEqual(wrong_year["status"], "미확인")

    def test_official_annual_menu_and_only_adopted_link(self):
        root = public_archives.INDEX[AGENCY]["budget"][0]
        seed = public_archives.Page(root, '<title>2020년 예산서</title><select name="mId">'
            '<option value="001003001020000000">2027</option></select>')
        with patch.object(public_archives, "read_page", side_effect={root: seed, ANNUAL: listing()}.__getitem__), patch.object(
            public_archives, "read_pdf", return_value="목차\f" + PDF
        ) as read:
            row = public_archives.research(AGENCY, 2027, PROJECT, "budget")
        read.assert_called_once_with(MEDIA)
        self.assertEqual((row["amount_won"], row["page"], row["index"]), (300_000_000, 2, ANNUAL))

    def test_selected_pdf_requires_correct_adopted_link_and_amount(self):
        with patch.object(public_archives, "portals", return_value=[listing()]), patch.object(
            public_archives, "read_pdf", return_value=PDF
        ), patch.object(public_sales, "read_document", return_value=PDF):
            checked = public_sales.check_doc("budget", MEDIA, AGENCY, PROJECT, 2027,
                                              line="스마트 누수탐사 용역 300,000")
            incorrect = public_sales.check_doc("budget", MEDIA, AGENCY, PROJECT, 2027,
                                               line="스마트 누수탐사 용역 30,000")
            draft = public_sales.check_doc("budget", DRAFT, AGENCY, PROJECT, 2027)
        self.assertEqual(checked["status"], "예산서 대조")
        self.assertEqual(incorrect["status"], "미확인")
        self.assertEqual(draft["status"], "미확인")

    def test_similar_line_and_duplicate_detail_are_not_confirmed(self):
        from public_budget import extract_water_expense

        self.assertIsNone(extract_water_expense(PDF.replace("용역 ", "장비 구입 "), PROJECT))
        self.assertIsNone(extract_water_expense(PDF.replace("×1식", "×3식"), PROJECT))
        self.assertIsNone(extract_water_expense(PDF + "\f" + PDF, PROJECT))
