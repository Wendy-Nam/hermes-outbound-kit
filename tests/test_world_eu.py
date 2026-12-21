import datetime as dt
import unittest
from unittest.mock import patch

import src  # noqa: F401
import world_eu


NOW = dt.date(2026, 12, 21)
EEN_URL = "https://een.ec.europa.eu/partnering-opportunities/example-blister-packs"
EEN_DOC = """
<title>Request for recyclable blister packs | Enterprise Europe Network</title>
<dl>
<dt>Profile Type</dt><dd>Business request</dd>
<dt>POD Reference</dt><dd>BRDK20261110001</dd>
<dt>Term of Validity</dt><dd>10 November 2026 - 10 May 2027</dd>
<dt>Company&#039;s Country</dt><dd><ul><li>Denmark</li></ul></dd>
<dt>Targeted Countries</dt><dd><ul><li>North Korea</li><li>France</li></ul></dd>
<dt>Short Summary</dt><dd>Seeking recyclable blister packs for food supplements.</dd>
</dl>
"""
CORDIS_DOC = """
<h1 class="c-header-project__title">Leak detection in water networks</h1>
<div><span>Start date</span> 1 August 2026 </div>
<div><span>End date</span> 31 July 2028 </div>
<p class="coordinated coordinated-name">Example Research SA<br/>Portugal</p>
<div id="c-objective"><h2>Objective</h2><p>Trial leak detection in water networks.</p></div>
"""
TED_NOTICE = {
    "publication-number": "118500-2026",
    "publication-date": "2026-11-10+01:00",
    "title-proc": {"eng": "Leak detection on public water pipes"},
    "buyer-country": ["PRT"], "buyer-name": {"por": ["Example Municipality"]},
    "notice-type": "cn-standard", "deadline-receipt-tender-date-lot": ["2027-01-05Z"],
}


class TestWorldEU(unittest.TestCase):
    def test_een_public_search_and_original_validation(self):
        listing = f'<a href="{EEN_URL.split(world_eu.EEN)[1]}">source</a>'
        with patch("world_eu._fetch", side_effect=lambda url: EEN_DOC if url == EEN_URL else listing) as get:
            rows, warnings = world_eu.een(["recyclable blister packs"], ["DK"], 2, NOW)
        self.assertEqual(warnings, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["role"], "anonymous")
        self.assertEqual(rows[0]["status"], "review")
        self.assertEqual(rows[0]["evidence_url"], EEN_URL)
        self.assertIn("recyclable+blister+packs", get.call_args_list[0].args[0])
        self.assertIsNone(world_eu._een_record(EEN_DOC, EEN_URL, ["blister packs"], ["SE"], NOW))
        self.assertIsNone(world_eu._een_record(EEN_DOC.replace("Business request", "Business Offer"),
                                               EEN_URL, ["blister packs"], ["DK"], NOW))
        self.assertEqual(world_eu._een_record(EEN_DOC, EEN_URL, ["blister packs"], ["DK"],
                                              dt.date(2028, 1, 1))["status"], "closed")

    def test_target_country_must_include_south_korea(self):
        record = world_eu._een_record(EEN_DOC.replace("North Korea", "South Korea"), EEN_URL,
                                      ["blister packs"], ["DK"], NOW)
        self.assertEqual(record["status"], "watch")

    def test_participation_and_manufacturing_location_are_distinct(self):
        page = EEN_DOC.replace("North Korea", "South Korea")
        row = world_eu._een_record(page, EEN_URL, ["blister packs"], ["DK"], NOW)
        self.assertIn("생산 의무는 미확인", row["details"])
        page = page.replace("</dl>", "<dt>Full Description</dt><dd>Must be made in Europe.</dd></dl>")
        row = world_eu._een_record(page, EEN_URL, ["blister packs"], ["DK"], NOW)
        self.assertEqual(row["status"], "review")
        self.assertIn("필수 조건인지", row["details"])

    def test_een_scope_uses_country_entries_and_keeps_buyer_requirements(self):
        for country in ("Democratic People's Republic of Korea", "Korea, Democratic People's Republic of"):
            page = EEN_DOC.replace("North Korea", country)
            rec = world_eu._een_record(page, EEN_URL, ["blister packs"], ["DK"], NOW)
            self.assertEqual(rec["status"], "review")
        page = EEN_DOC.replace("North Korea", "Korea, Republic of").replace(
            "Seeking recyclable blister packs for food supplements.",
            "Need plant-based, oil-resistant material and smaller production batches.")
        rec = world_eu._een_record(page, EEN_URL, ["blister packs"], ["DK"], NOW)
        self.assertEqual(rec["status"], "watch")
        self.assertIn("smaller production batches", rec["quote"])
        with patch("world_eu._scan", return_value=([], [])) as scan:
            world_eu.een(["injection molding"], ["DK"], 5, NOW)
        self.assertIn("injection moulding", scan.call_args.args[4])

    def test_cordis_retains_original_coordinator_and_project_dates(self):
        url = world_eu.CORDIS + "/project/id/123456"
        with patch("world_eu._fetch", side_effect=lambda link: CORDIS_DOC if link == url else
                   '<a href="/project/id/123456">Project</a>'):
            rows, failure = world_eu.cordis(["leak detection"], ["PT"], 3, NOW)
        self.assertEqual(failure, [])
        self.assertEqual(rows[0]["company"], "Example Research SA")
        self.assertEqual(rows[0]["role"], "partner")
        self.assertEqual(rows[0]["date"], "2026-08-01")
        self.assertIsNone(world_eu._cordis_record(CORDIS_DOC, url, ["lathe"], ["PT"], NOW))

    def test_ted_expired_tender_and_award_are_closed(self):
        award = dict(TED_NOTICE, **{"notice-type": "can-standard", "winner-name": {"eng": ["Supplier SA"]},
                                    "winner-country": ["ESP"]})
        past = dict(TED_NOTICE, **{"publication-number": "886128-2026",
                                   "deadline-receipt-tender-date-lot": ["2026-12-11Z"]})
        with patch("world_eu._ted_request", return_value=[TED_NOTICE, past, award]) as get:
            rows, warnings = world_eu.ted(["leak detection"], ["ES", "PT"], 4, NOW)
        self.assertEqual(warnings, [])
        self.assertIn("buyer-country IN (ESP PRT)", get.call_args.args[0])
        self.assertRegex(get.call_args.args[0], r"publication-date>=\d{8}\b")
        self.assertEqual([row["status"] for row in rows], ["review", "closed"])
        winner = world_eu._ted_record(award, ["leak detection"], ["ES", "PT"], NOW)
        self.assertEqual((winner["country"], winner["role"], winner["status"]), ("ES", "partner", "closed"))
        self.assertIsNone(world_eu._ted_record(award, ["leak detection"], ["PT"], NOW))

    def test_ted_first_participation_deadline_and_missing_deadline(self):
        notice = dict(TED_NOTICE, **{"deadline-receipt-request-date-lot": ["2026-12-20+01:00"]})
        rec = world_eu._ted_record(notice, ["leak detection"], ["PT"], NOW)
        self.assertEqual((rec["deadline"], rec["status"]), ("2026-12-20", "closed"))
        notice = dict(TED_NOTICE, **{"deadline-receipt-tender-date-lot": ["2026-12-21Z", "2027-01-24Z"]})
        rec = world_eu._ted_record(notice, ["leak detection"], ["PT"], NOW)
        self.assertEqual((rec["deadline"], rec["status"]), ("2026-12-21", "closed"))
        notice = dict(TED_NOTICE)
        del notice["deadline-receipt-tender-date-lot"]
        rec = world_eu._ted_record(notice, ["leak detection"], ["PT"], NOW)
        self.assertEqual((rec["status"], rec["role"]), ("closed", "context"))
        self.assertNotIn("deadline", rec)
        self.assertIn("미확인", rec["stage"])

    def test_irrelevant_ted_full_text_and_invalid_terms(self):
        self.assertIsNone(world_eu._ted_record(TED_NOTICE, ["water purifier"], ["PT"], NOW))
        with patch("world_eu._fetch", side_effect=AssertionError):
            self.assertEqual(world_eu.een(["https://localhost", "a@example.com", "project sk-test"], ["DK"], 3, NOW),
                             ([], []))
        with patch("world_eu._ted_request", side_effect=OSError):
            rows, warnings = world_eu.ted(["leak detection"], ["PT"], 3, NOW)
            self.assertEqual(rows, [])
            self.assertTrue(warnings)
