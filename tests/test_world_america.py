import json
import unittest
from datetime import date
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import src  # noqa: F401
from world_america import canada, epa

NOW = date(2026, 12, 21)

IMPORT = """
<h1>842121 - Filtering machinery for water - Canadian Importers Database (CID)</h1>
<table><caption>Major Canadian importers <sup>1</sup> in 2024</caption>
  <tr><td>Sample Water Company</td><td>Kingston</td><td>Ontario</td><td>K7K 1A2</td></tr>
  <tr><td>Example Company</td><td>Buffalo</td><td>New York</td><td>14202</td></tr>
  <tr><td>Sample Inc.</td><td>call 416-555-0100</td><td>Ontario</td></tr>
</table>
"""

FACILITY = {
    "REGISTRY_ID": "110000000123", "FAC_NAME": "EXAMPLE WASTEWATER TREATMENT WORKS",
    "FAC_CITY": "EXAMPLE", "FAC_STATE": "CA", "FAC_ACTIVE_FLAG": "Y",
    "FAC_MAJOR_FLAG": "Y", "CWA_NAICS": "221320 311999", "NPDES_IDS": "CA0000123",
}


class AmericaCollectorsTests(unittest.TestCase):
    def test_cid_checks_report_classification_and_date_without_address(self):
        with patch("world_america.fetch", return_value=IMPORT.encode()) as fetch:
            rows, warnings = canada(["HS 842121"], ["CA"], 5, NOW)
            self.assertEqual(warnings, [])
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["role"], "context")
            self.assertEqual(rows[0]["status"], "review")
            self.assertEqual(rows[0]["date"], "")
            self.assertIn("2024", rows[0]["quote"])
            self.assertNotIn("K7K", str(rows))
            self.assertNotIn("Buffalo", str(rows))
            self.assertIn("hsCode=842121", fetch.call_args.args[0])
        with patch("world_america.fetch", return_value=IMPORT.encode()):
            rows, warnings = canada(["841999"], ["CA"], 5, NOW)
            self.assertEqual(rows, [])
            self.assertTrue(warnings)

    def test_cid_searches_english_name_using_public_form(self):
        class Read:
            def __init__(self, response):
                self.response = response
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, _size):
                return self.response

        with patch("world_america.build_opener") as builder, patch("world_america.fetch", return_value=IMPORT.encode()):
            opener = builder.return_value
            opener.open.side_effect = [Read(b'<input type="hidden" name="_csrf" value="sample_token"/>'),
                                       Read(b'<a href="/app/ixb/cid-bdic/productReport.html?hsCode=842121">')]
            rows, warnings = canada(["Water filtering machinery"], ["CA"], 4, NOW)
        form = opener.open.call_args.args[0]
        self.assertEqual(form.get_method(), "POST")
        self.assertEqual(parse_qs(form.data.decode())["keywords"], ["Water filtering machinery"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(warnings, [])

    def test_epa_requires_matching_facility_and_active_registration(self):
        def entry(**overrides):
            return {"attributes": dict(FACILITY, **overrides)}
        body = {"features": [
            entry(), entry(FAC_ACTIVE_FLAG="N", REGISTRY_ID="110000000456"),
            entry(CWA_NAICS="312999", REGISTRY_ID="110000000675"),
            entry(FAC_NAME="EXAMPLE PRIVATE RESIDENCE", REGISTRY_ID="110000000904"),
        ]}
        with patch("world_america.fetch", return_value=json.dumps(body).encode()) as fetch:
            rows, warnings = epa(["NAICS 311"], ["US"], 4, NOW)
        self.assertEqual(warnings, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["company"], FACILITY["FAC_NAME"])
        self.assertEqual(rows[0]["role"], "context")
        self.assertTrue(rows[0]["evidence_url"].endswith("fid=110000000123"))
        query = parse_qs(urlsplit(fetch.call_args.args[0]).query)
        self.assertIn("CWA_NAICS LIKE '%311%'", query["where"][0])
        self.assertEqual(query["returnGeometry"], ["false"])

    def test_epa_match_name_and_distinguish_remote_error_from_empty(self):
        with patch("world_america.fetch", return_value=json.dumps({"features": [{"attributes": FACILITY}]}).encode()):
            rows, warnings = epa(["wastewater treatment"], ["US"], 4, NOW)
        self.assertEqual(warnings, [])
        self.assertEqual(len(rows), 1)
        with patch("world_america.fetch", return_value=b'{"error":{"code":500}}'):
            rows, warnings = epa(["221320"], ["US"], 4, NOW)
        self.assertEqual(rows, [])
        self.assertTrue(warnings)

    def test_country_scope(self):
        with patch("world_america.fetch", side_effect=AssertionError):
            self.assertEqual(epa(["311"], ["CA"], 4, NOW), ([], []))
            self.assertEqual(canada(["842121"], ["US"], 4, NOW), ([], []))


if __name__ == "__main__":
    unittest.main()
