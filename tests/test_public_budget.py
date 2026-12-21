"""Regression tests for automatic municipal budget evidence."""
from __future__ import annotations

import unittest

from src.core.public_budget import extract_budget


PROJECT = "민원 상담 시스템 개선"
SEOUL_BASE = "부서·정책·단위·세부    2025     2026    증 감   예산과목및 내역    (단위 : 천원)"
SEOUL_AMENDMENT = "부서·정책·단위·세부   예산액   기정예산액   증 감   예산과목및 내역   (단위 : 천원)"
EXPENSE_DETAIL = """부서: 정보통신과
정책: 행정 효율 개선
단위: 시스템 개선                         (단위:천원)
                                     전년도
 부서ㆍ정책ㆍ단위(회계)ㆍ세부사업ㆍ편성목      예산액                  비교증감
                                     예산액"""


class PublicBudgetTests(unittest.TestCase):
    def test_seoul_base_reads_current_year_column_and_page(self):
        text = f"목차\f{SEOUL_BASE}\n  {PROJECT}\n     1,300   1,800   500"
        item = extract_budget(text, PROJECT, 2026)
        self.assertEqual(item["amount_won"], 1_800_000)
        self.assertEqual(item["page"], 2)
        self.assertEqual(item["unit"], "천원")
        self.assertIn("2026년", item["basis"])
        self.assertIn("1,300   1,800   500", item["quote"])
        self.assertIsNone(item["prior_won"])
        self.assertIsNone(extract_budget(text, PROJECT, 2025))

    def test_seoul_amendment_reconciles_previous_and_current(self):
        text = f"{SEOUL_AMENDMENT}\n{PROJECT}\n  0   1,800   △1,800"
        item = extract_budget(text, PROJECT, 2026, amendment=True)
        self.assertEqual(item["amount_won"], 0)
        self.assertEqual(item["prior_won"], 1_800_000)
        self.assertIsNone(extract_budget(text, PROJECT, 2026))
        self.assertIsNone(extract_budget(text.replace("△", ""), PROJECT, 2026, amendment=True))

    def test_duplicate_unit_and_single_child_is_one_expense(self):
        text = f"""{EXPENSE_DETAIL}
  {PROJECT}        1,800    1,300      500
                              기  800
                              시  1,000
   {PROJECT}       1,800    1,300      500
                              기  800
                              시  1,000
    ○{PROJECT}      1,800
"""
        self.assertEqual(extract_budget(text, PROJECT, 2026)["amount_won"], 1_800_000)
        self.assertIsNone(extract_budget(text.replace("   "+PROJECT, "  "+PROJECT), PROJECT, 2026))
        self.assertIsNone(extract_budget(text + "\f" + text, PROJECT, 2026))
        self.assertIsNone(extract_budget(text.replace("1,800    1,300      500", "1,900    1,300      600", 1), PROJECT, 2026))

    def test_ignores_revenue_component_and_title_variants(self):
        revenue = f"장ㆍ관ㆍ항ㆍ목   예산액   전년도예산액   비교증감 (단위:천원)\n{PROJECT}    1,800    1,300    500"
        table = (
            f"{SEOUL_BASE}\n"
            f"  {PROJECT} 유지보수    1,800 1,300 500\n"
            f"  ○{PROJECT}          1,800 1,300 500\n"
            f"  {PROJECT}\n     (202-307-02) 보조    1,800 1,300 500"
        )
        self.assertIsNone(extract_budget(revenue + "\f" + table, PROJECT, 2026))

    def test_no_unit_conflicting_unit_and_cross_page_totals(self):
        row = f"\n{PROJECT}\n   1,300 1,800 500"
        self.assertIsNone(extract_budget(SEOUL_BASE.split("(단위")[0] + row, PROJECT, 2026))
        self.assertIsNone(extract_budget(SEOUL_BASE + "\n(단위: 원)" + row, PROJECT, 2026))
        self.assertIsNone(extract_budget(SEOUL_BASE + row.replace("\n   ", "\f   "), PROJECT, 2026))
        self.assertIsNone(extract_budget(SEOUL_BASE + row.replace(" 500", " 600"), PROJECT, 2026))

    def test_unit_million_and_reversed_year_columns(self):
        text = f"{SEOUL_BASE.replace('2025     2026', '2026     2025').replace('천원', '백만원')}\n{PROJECT}    30 50 △20"
        self.assertEqual(extract_budget(text, PROJECT, 2026)["amount_won"], 30_000_000)

    def test_conventional_amendment_with_funding_changes_and_fiscal_cover(self):
        header = "부서ㆍ정책ㆍ단위(회계)ㆍ세부사업ㆍ편성목     예산액    기 정액    비교증감 (단위:천원)"
        text = (
            f"2026년도 제2회\n추가경정예산서\f{header}\n"
            f"  {PROJECT}   5,100  3,800  1,300\n"
            "                     기   3,000  2,000  1,000\n"
            "                     시   2,100  1,800  300\n"
            f"   {PROJECT}  5,100  3,800  1,300\n"
            f"    ○{PROJECT}  5,100  3,800  1,300\n"
        )
        item = extract_budget(text, PROJECT, 2026, amendment=True)
        self.assertEqual(item["amount_won"], 5_100_000)
        self.assertEqual(item["prior_won"], 3_800_000)
        self.assertIsNone(extract_budget(text, PROJECT, 2027, amendment=True))
