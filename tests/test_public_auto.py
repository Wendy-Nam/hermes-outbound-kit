"""Unattended lookup must use published links, exact project rows and consistent amendments."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import outbound
import public_archives as archive
import public_sales

PROJECT = "시민 체육센터 건립"
ROOT = "https://www.example.go.kr/"
BASE = "부서·정책·단위·세부    2025     2026    증 감  (단위 : 천원)\n"
EXTRA = "부서·정책·단위·세부   예산액   기정예산액   증 감  (단위 : 천원)\n"


def page(title, links, base=ROOT):
    return archive.Page(base, f"<title>{title}</title>" + "".join(
        f'<a href="{url}">{label}</a>' for url, label in links))


class PublicAutoTests(unittest.TestCase):
    def test_generic_public_search_matches_issuer_and_avoids_draft(self):
        urls = [ROOT+"bad", ROOT+"draft", ROOT+"ok"]
        pages = {url: page(title, [("base.pdf", "세출예산사업명세서")]) for url, title in
                 zip(urls, ("새해솔시 2026년 예산서", "해솔시 2026년 예산서(안)", "해솔시 2026년 본예산"))}
        with patch.object(archive, "search_public", return_value=urls), patch.object(
            archive, "read_page", side_effect=pages.__getitem__
        ), patch.object(archive, "read_pdf", return_value=BASE+PROJECT+"    120 145 25") as reader:
            result = archive.research("해솔시", 2026, PROJECT, "budget")
        self.assertEqual(result["amount_won"], 145000)
        reader.assert_called_once_with(ROOT+"base.pdf")

    def test_distinct_department_duplicates_are_not_an_appropriation(self):
        official = page("해솔시 2026년 본예산", [("a.pdf", "세출예산사업명세서 체육과"), ("b.pdf", "세출예산사업명세서 건설과")])
        with patch.object(archive, "portals", return_value=[official]), patch.object(
            archive, "read_pdf", side_effect=[BASE+PROJECT+"    50 100 50", BASE+PROJECT+"    80 200 120"]
        ):
            result = archive.research("해솔시", 2026, PROJECT, "budget")
        self.assertEqual(result["status"], "복수 후보")
        self.assertNotIn("amount_won", result)
        self.assertEqual(len(result["candidates"]), 2)

    def test_proof_is_limited_to_official_host_and_year(self):
        listing = page("해솔시 2026년 업무계획", [("a.pdf", "2025년 주요업무계획"),
                   ("https://second.go.kr/a.pdf", "2026년 업무계획"),
                   ("javascript:alert(0)", "link"), ("p.pdf", "2026년 주요업무계획")])
        self.assertEqual([row.url for row in archive.files(listing, "해솔시", 2026, "plan", PROJECT)], [ROOT+"p.pdf"])

    def test_break_in_supplementary_chain(self):
        base = archive.File(ROOT+"a.pdf", ROOT, "일반회계")
        amend = archive.File(ROOT+"b.pdf", ROOT, "총무과", 1)
        with patch.object(archive, "read_pdf", return_value=EXTRA+PROJECT+"    400 300 100"):
            result = archive.reconcile(base, {"amount_won": 200000, "page": 1}, [base, amend], PROJECT, 2026, 1)
        self.assertEqual(result["status"], "예산 변동 재검토")
        self.assertEqual(len(result["history"]), 1)

    def test_plan_year_and_adjacent_column(self):
        data = f"2026년 주요업무계획\f{PROJECT}                    다른 체육센터\n2025 ~ 2027 / 20억 원             80억 원"
        hit = archive.plan_excerpt(data, PROJECT, 2026)
        self.assertEqual(hit["page"], 2)
        self.assertNotIn("80억", hit["quote"])
        self.assertIsNone(archive.plan_excerpt(data, PROJECT, 2025))
        self.assertIsNone(archive.plan_excerpt(data.replace(PROJECT, PROJECT+" 유지보수"), PROJECT, 2026))

    def test_checked_without_url_and_no_unrelated_amount(self):
        args = ["public", "auto", "--agency", "해솔시", "--year", "2026", "--project", PROJECT, "--json"]
        links = {
            "plan": page("해솔시 2026년 업무계획", [("p.pdf", "업무계획")]),
            "budget": page("해솔시 2026년 예산서", [("a.pdf", "본예산"), ("b.pdf", "제1차 추경예산서")]),
        }
        pdfs = {ROOT+"p.pdf": f"2026년 주요업무계획\f{PROJECT}\n2024 ~ 2027 / 100억 원",
                ROOT+"a.pdf": BASE+PROJECT+"   500,000 1,000,000 500,000",
                ROOT+"b.pdf": EXTRA+PROJECT+"   1,200,000 1,000,000 200,000"}
        output = io.StringIO()
        minutes = {"status": "발언 확인", "source": ROOT, "quotes": [f"복지사업 10억 원, {PROJECT} 2억 원"], "note": ""}
        with patch.object(archive, "portals", side_effect=lambda a,y,k,p,e: [links[k]]), patch.object(
            archive, "read_pdf", side_effect=pdfs.__getitem__
        ), patch("public_discovery.find_minutes", return_value=minutes), redirect_stdout(output):
            self.assertEqual(outbound.main(args), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["docs"]["budget"]["amount_won"], 1200000000)
        self.assertEqual(len(result["comparison"]), 3)
        self.assertIn("2억 원",result["comparison"][1])
        self.assertFalse(result["sent"])
        minutes["quotes"] = [f"다른 사업 2억 원. {PROJECT}을 검토했습니다."]
        self.assertEqual(len(public_sales.comparison({**result["docs"], "minutes":minutes}, PROJECT, 2026)), 2)
