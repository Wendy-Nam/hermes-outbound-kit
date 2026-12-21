"""Buyer discovery through official evidence, outreach review and saved outputs."""
from contextlib import redirect_stdout
import csv
from datetime import date
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import src  # noqa: F401
import buyers
import buyer_report
import outbound


TODAY = date(2026, 12, 21)
COMPANY = "Example Imports"
HOME = "https://exampleimports.example/"
PRODUCT = HOME + "products/roasted-seaweed/"
TEAM = HOME + "our-team/"
CONTACT = HOME + "contact/"
LEGAL = HOME + "terms/"
TERM = "roasted seaweed"
CONTACT_MARKUP = """<h1>Contact Example Imports</h1><form><textarea name="message"></textarea></form>
<a href="tel:+1-415-555-0100">Phone</a><a href="mailto:address@exampleimports.example">Email</a>"""
PRODUCT_MARKUP = """<title>Harbour Roasted Seaweed</title><h1>Harbour Roasted Seaweed</h1><p>Made in South Korea</p>"""
BILL = ["2026-12-18", "MASTER123", "HOUSE123", "081", "House Bill", "SCAC", "0123456", "VESSEL",
        "2026-12-17", "LONG BEACH, CALIFORNIA", "PUSAN SOUTH KOREA", "10 CTN", "100 K", "Pier to Pier",
        "Example Exporter", "Example Imports North America", "", "ROASTED SEAWEED"]


def public_row(fields=BILL, legal=LEGAL):
    return {"url": "https://www.importinfo.com/example-exporter",
            "line": " | ".join(fields), "legal_url": legal}


class BuyersPipelineTest(unittest.TestCase):
    def setUp(self):
        self.pages = {
            HOME: """<h1>Example Imports</h1><a href="/our-team/">Our Team</a>
                  <a href="/products/roasted-seaweed/">Roasted seaweed</a><a href="/contact/">Contact</a>""",
            PRODUCT: PRODUCT_MARKUP,
            TEAM: "<h1>Our Team</h1><p>Jane Morgan — Procurement Director</p>",
            CONTACT: CONTACT_MARKUP,
            LEGAL: "<p>Example Imports North America operates Example Imports.</p>",
        }
        self.entry = {"company": COMPANY, "country": "US", "website": HOME, "pages": [PRODUCT, TEAM, CONTACT, LEGAL]}
        fake_fetch = patch("radar_web.fetch", side_effect=lambda url, **_kwargs: self.pages.get(url, "").encode())
        self.fetch = fake_fetch.start()
        self.addCleanup(fake_fetch.stop)
        forbid_live_search = patch("radar_web.search", side_effect=AssertionError("Unexpected web search"))
        forbid_live_search.start()
        self.addCleanup(forbid_live_search.stop)

    def run_research(self, **kwargs):
        return buyers.run("한국산 구운 김", [TERM], sources={"sites": [self.entry]},
                          today=TODAY, official_only=True, **kwargs)

    def test_official_role_and_company_contact_reach_draft_and_files(self):
        report = self.run_research()
        row = report["rows"][0]
        self.assertEqual(row["status"], "buyer")
        self.assertEqual(row["person"]["name"], "Jane Morgan")
        self.assertEqual(row["person"]["url"], TEAM)
        self.assertEqual(row["origin"], "origin_text")
        self.assertIsNone(row["trade"])
        self.assertEqual(row["contacts"][0]["url"], CONTACT)
        self.assertNotIn("address@exampleimports.example", json.dumps(report))
        self.assertTrue(row["draft"]["qa"]["passed"])
        self.assertIn("Hello Jane Morgan", row["draft"]["body"])
        self.assertIn("Harbour Roasted Seaweed", row["draft"]["body"])
        self.assertTrue(row["draft"]["signature_needed"])
        self.assertFalse(report["automatic_send"])

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report"
            buyer_report.save(report, path)
            data = json.loads((path / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(data, report)
            html = (path / "index.html").read_text(encoding="utf-8")
            self.assertIn(TEAM, html)
            self.assertIn(CONTACT, html)
            with (path / "buyers.csv").open(newline="", encoding="utf-8-sig") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(rows[0]["발송"], "미발송")
            self.assertEqual(rows[0]["공식 연락처"], "'+14155550100")
            with self.assertRaises(FileExistsError):
                buyer_report.save({}, path)
            self.assertEqual((path / "index.html").read_text(encoding="utf-8"), html)

    def test_external_unverified_role_routes_to_the_team(self):
        self.pages[TEAM] = "<h1>Our Team</h1><p>Careers and openings</p>"
        self.entry.update(reference="https://theorg.com/org/example-imports/person/kai-lin",
                          role_hint="Kai Lin · Buying Manager")
        row = self.run_research()["rows"][0]
        self.assertEqual(row["status"], "route")
        self.assertIsNone(row["person"])
        self.assertIn("Hello Example Imports team", row["draft"]["body"])
        self.assertNotIn("Kai Lin", row["draft"]["body"])

    def test_hold_if_product_origin_or_contact_cannot_be_verified(self):
        base_pages = self.pages.copy()
        for label, changed in (
            ("product", {PRODUCT: "<p>Paper boxes</p>", HOME: f"<h1>{COMPANY}</h1>"}),
            ("origin", {PRODUCT: "<h1>Harbour Roasted Seaweed</h1>"}),
            ("contact", {CONTACT: "<p>Warehouse hours</p>", HOME: f"<h1>{COMPANY}</h1>"}),
        ):
            with self.subTest(missing=label):
                self.pages = {**base_pages, **changed}
                if label == "contact":
                    self.entry["pages"] = [PRODUCT, TEAM]
                row = self.run_research()["rows"][0]
                self.assertEqual(row["status"], "hold")
                self.assertIsNone(row["draft"])

    def test_existing_exclusions_apply_before_official_fetch(self):
        self.assertEqual(self.run_research(config={"do_not_contact": [COMPANY]})["rows"], [])
        self.fetch.assert_not_called()

    def test_public_bill_row_matches_arrival_company_and_item(self):
        self.entry["public_row"] = public_row()
        row = self.run_research()["rows"][0]
        self.assertEqual(row["trade"]["company"], "Example Imports North America")
        self.assertEqual(row["trade"]["date"], "2026-12-17")
        self.assertEqual(row["trade"]["origin"], "shipped_kr")
        self.assertEqual(row["trade"]["method"], "agent")
        self.assertEqual(row["trade"]["evidence_url"], public_row()["url"])
        self.assertTrue(all("importinfo" not in call.args[0] for call in self.fetch.call_args_list))

        for index, field in ((8, "2027-12-17"), (8, "2023-12-17"), (-3, "Unrelated Imports"), (-1, "FRUIT PUREE")):
            with self.subTest(index=index, field=field):
                invalid = BILL.copy()
                invalid[index] = field
                self.entry["public_row"] = public_row(invalid)
                report = self.run_research()
                self.assertIsNone(report["rows"][0]["trade"])
                self.assertTrue(report["warnings"])

    def test_cli_without_candidate_file_collects_and_writes(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
            buyers.buyer_discovery, "discover", return_value=([self.entry], [])
        ) as discover, patch.object(
            buyers.buyer_trade, "collect", return_value=([], [])
        ) as collect, patch.object(buyers, "load_search_profile", return_value={}):
            folder = Path(directory) / "campaign"
            output = StringIO()
            with redirect_stdout(output):
                status = outbound.main(["overseas", "buyers", "--product", TERM, "--out", str(folder), "--json"])
            self.assertEqual(status, 0)
            self.assertEqual(json.loads(output.getvalue())["index"], str(folder.resolve() / "index.html"))
            self.assertTrue((folder / "index.html").is_file())
            self.assertEqual(discover.call_args.args[0], [TERM])
            self.assertEqual(collect.call_args.args[0], [TERM])

    def test_unverified_bill_alone_is_not_evidence_for_email(self):
        self.entry["public_row"] = public_row()
        self.pages[PRODUCT] = "<p>We stock roasted seaweed</p>"
        row = self.run_research()["rows"][0]
        self.assertEqual(row["status"], "hold")
        self.assertIsNone(row["draft"])

    def test_category_scopes_which_buyer_gets_the_letter(self):
        self.pages[TEAM] = "<p>Jane Morgan — Bakery Buyer</p><p>Sam Smith — Seafood Buyer</p>"
        self.assertEqual(self.run_research()["rows"][0]["status"], "route")
        self.entry["category"] = "seafood"
        self.assertEqual(self.run_research()["rows"][0]["person"]["name"], "Sam Smith")

    def test_closed_supplier_program_and_unrelated_job(self):
        self.pages[TEAM] = "<p>Jane Morgan — Senior Media Buyer</p>"
        row = self.run_research()["rows"][0]
        self.assertIsNone(row["person"])
        self.assertEqual(row["status"], "route")
        form = HOME + "supplier-registration/"
        self.pages[form] = "<p>We are not currently accepting new suppliers.</p>"
        self.entry["pages"].append(form)
        self.assertIsNone(self.run_research()["rows"][0]["draft"])

    def test_product_review_form_is_not_a_contact(self):
        self.pages[PRODUCT] += "<form><textarea></textarea></form><footer>Contact us</footer>"
        self.pages[CONTACT] = "<p>Warehouse hours</p>"
        row = self.run_research()["rows"][0]
        self.assertFalse(row["contacts"])
        self.assertIsNone(row["draft"])

    def test_cross_company_product_page_is_rejected(self):
        self.entry["pages"] = ["https://unrelated.example/roasted-seaweed/"]
        with self.assertRaises(ValueError):
            self.run_research()
        self.fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
