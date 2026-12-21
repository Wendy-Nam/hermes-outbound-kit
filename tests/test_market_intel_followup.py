"""Article evidence excludes navigation links and survives briefing without new broken links."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import outbound  # Load modules through the CLI import path.
import crm_board
import daily_briefing
import market_intel

PAGE = "https://supplier.example/case-studies/city-of-goodyear/"
ARTICLE = """
<meta content="article" property="og:type">
<meta content="A case about water leak detection." property="og:description">
<nav><a href="/news/release">Navigation announcement</a></nav>
<article><header><h1>City of Goodyear | Leak Locate</h1></header>
<a href="/case-studies/">All customer stories</a>
<a href="/news/cookie-policy">Cookie policy details</a>
<a href="https://external.example/case-studies/story">External article</a>
</article>
<footer><a href="/privacy">Privacy and cookie policy</a></footer>
"""


class MarketIntelFollowupTests(unittest.TestCase):
    def test_direct_article_records_subject_and_excludes_chrome(self):
        results = market_intel.parse_html_case_studies(ARTICLE, PAGE)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "City of Goodyear | Leak Locate")
        self.assertEqual(results[0]["url"], PAGE)
        self.assertIn("water leak detection", results[0]["summary"])

    def test_list_and_rendered_markdown_apply_same_link_rules(self):
        markup = '<main><a href="/case-studies/real-customer">Real customer case</a>' \
                 '<a href="/privacy">Privacy and cookie policy</a></main>'
        found = market_intel.parse_html_case_studies(markup, "https://supplier.example/case-studies/")
        self.assertEqual([r["title"] for r in found], ["Real customer case"])
        rendered = {"status": "ok", "markdown": "[Privacy and cookie policy](/privacy)\n"
                    "[Real customer case](/case-studies/real-customer)"}
        with patch.object(market_intel.sources, "fetch_bytes", return_value=("ok", b"<html>placeholder</html>", "")), patch.object(
            market_intel.web_extract, "render_js_page", return_value=rendered
        ):
            found, failures = market_intel.fetch_competitor_pages([PAGE], render_js=True)
        self.assertEqual([r["title"] for r in found], ["Real customer case"])
        self.assertEqual(failures, [])

    def test_generated_g2b_reference_tracks_existing_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            loaded = market_intel.load_competitor_signals(records=market_intel.parse_html_case_studies(ARTICLE, PAGE))
            result = market_intel.export_market_intel_to_vault(loaded, vault)
            self.assertIn("https://supplier.example/case-studies/city-of-goodyear", Path(result["ledger"]).read_text())
            index = vault / "Market Intelligence" / "README.md"
            self.assertIn("원장 생성 전", index.read_text())
            ledger = index.parent / "Procurement" / "G2B 발주계획 원장.md"
            ledger.parent.mkdir()
            ledger.write_text("# 발주계획\n", encoding="utf-8")
            index.write_text(index.read_text() + "내가 만든 메모\n", encoding="utf-8")
            market_intel.export_market_intel_to_vault(loaded, vault)
            self.assertIn("[[Procurement/G2B 발주계획 원장]]", index.read_text())
            self.assertIn("내가 만든 메모", index.read_text())
            ledger.unlink()
            market_intel.export_market_intel_to_vault(loaded, vault)
            self.assertNotIn("[[Procurement/G2B 발주계획 원장]]", index.read_text())
            self.assertEqual(crm_board.audit_vault(vault)["summary"]["broken_wikilinks"], 0)

    def test_briefing_keeps_broken_link_reports_as_plain_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            (vault / "Memo.md").write_text("See [[Missing]]\n", encoding="utf-8")
            result = daily_briefing.build_daily_briefing(vault, date_str="2026-12-21")
            note = Path(result["briefing_note"]).read_text()
            self.assertIn("조회 기록 없음", result["summary_text"])
            self.assertIn("&#91;&#91;Missing&#93;&#93;", note)
            self.assertEqual(crm_board.audit_vault(vault)["summary"]["broken_wikilinks"], 1)
