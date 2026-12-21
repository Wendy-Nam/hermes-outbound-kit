"""Exercise the public-sales command without a live account or external requests."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import outbound
import daily_briefing
import public_sales as sales

PROJECT = "민원 자동 분류 시스템"
BASE = ["public", "check", "--agency", "해솔시", "--year", "2027", "--project", PROJECT, "--as-of", "2027-03-05"]
ROW = f"{PROJECT} 150,000,000원"


def run(args, code=0):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = outbound.main([*args, "--json"])
    if rc != code:
        raise AssertionError((rc, out.getvalue(), err.getvalue()))
    return json.loads(out.getvalue()) if out.getvalue() else err.getvalue()


class PublicSales(TestCase):
    def test_demo(self):
        with TemporaryDirectory() as temp:
            dest = Path(temp) / "demo.html"
            data = run(["public", "demo", "--html", str(dest)])
            self.assertTrue(data["demo"])
            self.assertEqual(data["action"], "입찰 요건 검토")
            self.assertFalse(data["sent"])
            self.assertEqual(data["eligibility_status"], "not_assessed")
            html = dest.read_text(encoding="utf8")
            for phrase in ("2억 원", "150,000,000원", "145,000,000원", "공동수급 불허", "가상 자료"):
                self.assertIn(phrase, html)
            self.assertNotIn("href=", html)

    def test_budget_requires_explicit_review_and_exact_line(self):
        args = BASE + ["--plan", str(sales.SAMPLES/"plan.md"), "--budget", str(sales.SAMPLES/"budget.md")]
        for line in ("", ROW.replace("150", "250"), "민원 자동 분류 시스템"):
            res = run(args + ["--budget-line", line])
            self.assertEqual(res["action"], "예산 확인")
        self.assertEqual(run(args + ["--budget-line", ROW])["action"], "발주 여부 확인")

    def test_wrong_budget_or_wrong_year(self):
        for heading in ("해솔시 2027년도 본예산서(안)", "누리시 2027년 예산서", "해솔시 2026년 예산서 2027년 참고",
                        "해솔시 2027년 예산안 심의 회의록", "해솔시 2027년도 예산 요구서"):
            with patch.object(sales, "read_document", return_value=f"{heading} {ROW}"):
                res = run(BASE+["--budget", "b.txt", "--budget-line", ROW])
                self.assertEqual(res["docs"]["budget"]["status"], "미확인", heading)

    def test_completed_is_not_a_new_purchase(self):
        for message, decision in [("이미 구입했습니다.", "신규 구매 제외"),
                                  ("현재 사용 중입니다. 교체 예산을 요청했습니다.", "교체·증설 검토"),
                                  ("예산 2억 원을 요청했습니다.", "사업계획 확인")]:
            with patch.object(sales, "read_document", return_value=f"해솔시의회 {PROJECT} {message}"):
                out = run(BASE+["--minutes", "m.txt"] + ([] if decision == "사업계획 확인" else ["--existing-reviewed"]))
                self.assertEqual(out["action"], decision)
                self.assertEqual(out["docs"]["budget"]["status"], "미확인")

    def test_other_city_and_budget_category(self):
        for body, line in [("새해솔시 2027년 확정예산서 " + ROW, ROW),
                           ("해솔시 2027년 확정예산서 " + PROJECT + " 유지보수 150,000원", PROJECT + " 유지보수 150,000원")]:
            with patch.object(sales, "read_document", return_value=body):
                res = run(BASE+["--budget","b.txt","--budget-line",line])
                self.assertEqual(res["docs"]["budget"]["status"], "미확인")
        line = PROJECT + " 150,000"
        with patch.object(sales, "read_document", return_value=f"해솔시 2027년 확정예산서 (단위: 천원) {line}"):
            res = run(BASE+["--budget","b.txt","--budget-line",line])
            self.assertIn("천원", res["docs"]["budget"]["quotes"][0])
            self.assertEqual(res["docs"]["budget"]["status"], "검토 행 일치")

    def test_other_city_operating_does_not_exclude_a_new_project(self):
        with patch.object(sales, "read_document", return_value=f"해솔시의회 {PROJECT}을 운영 중인 인근 새봄시 사례처럼 우리도 도입을 추진합니다."):
            self.assertEqual(run(BASE+["--minutes","m.txt"])["action"], "기존 사용 여부 확인")
            args = BASE+["--minutes","m.txt","--g2b", str(sales.SAMPLES/"records.json")]
            self.assertEqual(run(args)["action"], "입찰 요건 검토")

    def test_unrelated_keyword_not_combined(self):
        with patch.object(sales, "read_document", return_value="해솔시의회 장비 사용 중입니다."):
            out = run(BASE+["--minutes", "m.txt", "--keyword", "장비"])
            self.assertEqual(out["action"], "자료 보완")

    def test_bad_source_is_not_an_empty_search(self):
        for source in ("https://a.go.kr/doc?serviceKey=test", "https://example.org/file", "/no-such-doc.xyz"):
            res = run(BASE+["--plan", source], 1)
            self.assertEqual(res["docs"]["plan"]["status"], "열람 실패")
            self.assertNotIn("serviceKey=test", json.dumps(res))

    def test_vault_round_trip_and_no_duplicate(self):
        with TemporaryDirectory() as tmp:
            proc = Path(tmp)/sales.PROC
            proc.mkdir(parents=True)
            (proc/".g2b-order-plan-state.json").write_bytes((sales.SAMPLES/"records.json").read_bytes())
            args = BASE+["--vault", tmp]
            report = run(args)
            self.assertEqual(run(args)["note"], report["note"])
            self.assertEqual(len(list((proc/"Public").glob("*.md"))), 1)
            self.assertIn("입찰 요건 검토", Path(report["note"]).read_text(encoding="utf8"))
            briefing = daily_briefing.build_daily_briefing(tmp)
            self.assertEqual(briefing["metrics"]["public_projects"], 1)
            self.assertEqual(briefing["metrics"]["live_leads"], 0)
            self.assertIn(PROJECT, Path(briefing["briefing_note"]).read_text(encoding="utf8"))

    def test_closed_and_forecast_are_distinct(self):
        data = json.loads((sales.SAMPLES/"records.json").read_text(encoding="utf8"))
        with patch.object(sales, "load_g2b", return_value=data):
            self.assertEqual(run(BASE+["--g2b","x","--as-of","2027-03-20"])["action"], "마감·취소")
            self.assertEqual(run(BASE+["--g2b","x","--as-of","2027-03-19"])["action"], "공고 상태 대조")
            self.assertEqual(run(BASE+["--g2b","x","--as-of","2027-02-01"])["action"], "발주계획 추적")

    def test_html_safety_and_input_preserved(self):
        with TemporaryDirectory() as tmp:
            src, dest = Path(tmp)/"meeting.html", Path(tmp)/"report.html"
            src.write_text(f"<html><body>해솔시의회 {PROJECT} &lt;script&gt;</body></html>", encoding="utf8")
            before = src.read_bytes()
            run(BASE+["--minutes", str(src), "--html", str(src)], 2)
            self.assertEqual(src.read_bytes(), before)
            run(BASE+["--minutes", str(src), "--html", str(dest)])
            page = dest.read_text(encoding="utf8")
            self.assertNotIn("<script>", page)
            self.assertIn("&lt;script&gt;", page)
