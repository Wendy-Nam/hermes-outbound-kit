"""Supplemental public web signals require first-party content and product evidence."""
import json
import unittest
from datetime import date
from unittest.mock import patch

import src  # noqa: F401
import world_web as web


TODAY = date(2026, 12, 21)


class WorldWebTests(unittest.TestCase):
    def test_all_source_evidence_types(self):
        fixtures = {
            "programs": ("/dealers", "US and Canada. Become a distributor of our water filters."),
            "offers": ("/offers", "United States. Save 15% on our water filters."),
            "stack": ("/case-studies/water", "United States project. Implemented water filters at a bottling plant."),
            "expo": ("/news/expo-2026", "Visit us at WEFTEC 2026 in New Orleans to see our water filters."),
            "local": ("/service-area", "Serving the greater United States region. We service water filters."),
        }
        for kind, (path, body) in fixtures.items():
            with self.subTest(kind=kind):
                row = web.parse(kind, "water filter", "US", "https://maker.example" + path,
                                f"<title>Company announcement</title><main>{body}</main>", TODAY)
                self.assertEqual(row["status"], "review")
                self.assertEqual(row["role"], "context")
                self.assertIn("water filter", row["quote"])

    def test_unrelated_signals_and_old_expo_are_rejected(self):
        self.assertIsNone(web.parse("stack", "water filter", "US", "https://maker.example/",
                                    "<title>Vendor</title>United States. Implemented water filters.", TODAY))
        body = ("<title>Vendor</title>United States. Water filters." + " irrelevant description " * 50
                + "Implemented unrelated shopping software.")
        self.assertIsNone(web.parse("stack", "water filter", "US", "https://maker.example/case-studies/a", body, TODAY))
        self.assertIsNone(web.parse("expo", "water filter", "US", "https://maker.example/trade/expo-2019",
                                    "<title>Expo</title>Visit us at Booth 3 in United States to see water filters.", TODAY))
        self.assertIsNone(web.parse("offers", "water filter", "US", "https://maker.example/offers",
                                    "<title>Clearance</title>Visit us for water filters.", TODAY))

    def test_secondary_index_only_discovers_links_and_original_confirms_signal(self):
        url = "https://maker.example/partners"
        html = ('<a href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fmaker.example%2Fpartners">'
                'Water filter dealer program</a>')
        original = "<title>Become a distributor</title>United States. Become a distributor of our water filter."

        def fetch(address, **kwargs):
            return (html if "duckduckgo.com/lite/" in address else original).encode()

        with patch("world_web.web.search", return_value=[]), patch("world_web.web.fetch", side_effect=fetch):
            rows, warnings = web.collect("programs", ["water filter"], ["US"], 3, TODAY)
            self.assertEqual(rows[0]["evidence_url"], url)
            self.assertEqual(warnings, [])
            original = "<title>Generic catalog</title>United States. Water filter."
            self.assertEqual(web.collect("programs", ["water filter"], ["US"], 3, TODAY)[0], [])

    def test_direct_public_job_api_and_country(self):
        url = "https://job-boards.greenhouse.io/acme/jobs/10002"
        payload = {"id": 10002, "title": "Process Engineer", "location": {"name": "United States"},
                   "updated_at": "2026-12-12T01:25:00Z", "content": "&lt;p&gt;Manage water filtration.&lt;/p&gt;"}
        with patch("world_web.web.search", return_value=[(url, "Snippet")]), \
                patch("world_web.web.fetch", return_value=json.dumps(payload).encode()) as fetch:
            rows, _ = web.collect("jobs", ["water filtration"], ["US"], 2, TODAY)
            fetch.assert_called_once_with("https://boards-api.greenhouse.io/v1/boards/acme/jobs/10002",
                                          max_bytes=420000)
        self.assertEqual(rows[0]["company"], "acme")
        self.assertEqual(rows[0]["date"], "2026-12-12")
        old_url = url.replace("job-boards.greenhouse.io", "boards.greenhouse.io")
        old_source = web.parse("jobs", "water filtration", "US", old_url, "<title>Role</title>water filtration",
                               TODAY, ("acme", "United States", "2026-12-12"))
        self.assertEqual(old_source["evidence_url"], url)
        self.assertIsNone(web.parse("jobs", "water filtration", "GB", url, "<title>Role</title>water filtration",
                                    TODAY, ("acme", "United States", "2026-12-12")))
