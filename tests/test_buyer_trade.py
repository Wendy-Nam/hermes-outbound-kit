from datetime import date
from html import escape
import unittest
from unittest.mock import patch

import src  # noqa: F401
import buyer_trade


TODAY = date(2026, 12, 21)
URL = "https://www.importinfo.com/example-seaweed"
MANIFEST = "https://www.importinfo.com/manifest/202612200070988"
TERMS = ["roasted seaweed", "sushi nori"]


def fields(**entries):
    return "<table>" + "".join(
        f"<tr><th>{escape(label.replace('_', ' '))}</th><td>{escape(value)}</td></tr>"
        for label, value in entries.items()
    ) + "</table>"


def trade_history(*records):
    labels = ["Consignee", "Commodity", "Foreign Port", "US Port", "Arrival Date"]
    head = "<tr>" + "".join(f"<th>{label}</th>" for label in labels) + "</tr>"
    body = "".join("<tr>" + "".join(f"<td>{value}</td>" for value in row) + "</tr>" for row in records)
    return f"<table>{head}{body}</table>"


SHIPMENT = fields(Actual_Arrival_Date="2026-12-18") + fields(**{
    "Master BOL #": "MASTER123",
    "Foreign Port of Lading": "Pusan South Korea",
    "Port of Unlading": "LOS ANGELES, CALIFORNIA",
    "Commodity Description": "Roasted seaweed",
}) + fields(Shipper_Name="Ocean Food Co.") + fields(
    Consignee_Name="Example Imports Inc.", Country_Code="US", Contact_Name="Private Contact",
    COMM_Number="415-555-0123",
)


class BuyerTradeTest(unittest.TestCase):
    def test_history_uses_arrival_and_does_not_borrow_origin_from_another_cargo(self):
        page = trade_history(
            ("Example Imports Inc.", "Roasted seaweed", "Pusan South Korea", "LOS ANGELES", "2026-11-30"),
            ("Example Imports Inc.", "Roasted seaweed", "Pusan South Korea", "LOS ANGELES", "2027-01-01"),
            ("Example Imports Inc.", "Roasted seaweed", "Pusan South Korea", "LOS ANGELES", "2023-01-01"),
            ("Different Markets Inc.", "Roasted seaweed", "KOBE JAPAN", "SEATTLE", "2026-11-29"),
            ("Hidden Inc.", '<span>Moon cakes</span>', "Pusan South Korea", "LOS ANGELES", "2026-11-30"),
            ("TO ORDER", "Roasted seaweed", "Pusan South Korea", "LOS ANGELES", "2026-11-30"),
            ("Example Freight Forwarding", "Roasted seaweed", "Pusan South Korea", "LOS ANGELES", "2026-11-30"),
        ) + SHIPMENT + fields(**{"Cargo Description 1": "Moon cakes", "Marks and Numbers 1": "MADE IN KOREA"})
        rows = buyer_trade.parse_importinfo(page, URL, TERMS, TODAY)
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["company"] for r in rows}, {"Example Imports Inc."})
        self.assertEqual({r["origin"] for r in rows}, {"shipped_kr"})
        self.assertEqual({r["date"] for r in rows}, {"2026-12-18", "2026-11-30"})
        self.assertNotIn("Private Contact", str(rows))
        self.assertNotIn("415-555-0123", str(rows))

    def test_cargo_origin_follows_matching_container_and_sanitizes_url(self):
        page = SHIPMENT + fields(**{"Cargo Description 1": "Roasted seaweed",
                                  "Marks and Numbers 1": "PRODUCT LOT 45; MADE IN KOREA"})
        rows = buyer_trade.parse_importinfo(page, MANIFEST + "?ref=public#cargo", TERMS, TODAY)
        best = [r for r in rows if r["origin"] == "marked_kr"][0]
        self.assertEqual(best["evidence_url"], MANIFEST)
        self.assertIn("MADE IN KOREA", best["quote"])
        self.assertEqual(best["shipper"], "Ocean Food Co.")
        self.assertEqual(best["company"], "Example Imports Inc.")
        self.assertEqual(best["country"], "US")

    def test_search_hit_needs_matching_public_source_and_hides_cells_with_blur(self):
        html = SHIPMENT + fields(**{"Cargo Description 1": "Roasted seaweed",
                                  "Marks and Numbers 1": "MADE IN KOREA"})
        html = html.replace("<td>MADE IN KOREA</td>", '<td class="blur">MADE IN KOREA</td>')
        with patch.object(buyer_trade.radar_web, "search", return_value=[
            ("https://www.importinfo.com.evil.example/fake-page", "Made in Korea"),
            ("https://example.com/fake-page", "Made in Korea"),
            (URL, "Made in Korea"),
        ]) as search, patch.object(buyer_trade.radar_web, "fetch", return_value=html.encode()) as fetch:
            rows, warnings = buyer_trade.collect(TERMS, 4, TODAY)
        self.assertGreater(search.call_count, 0)
        fetch.assert_called_once_with(URL, max_bytes=2_000_000, same_host=True)
        self.assertEqual(rows[0]["origin"], "shipped_kr")
        self.assertEqual(warnings, [])

    def test_agent_contributed_url_is_fetched_and_failure_is_visible(self):
        html = SHIPMENT + fields(**{"Cargo Description 1": "Roasted seaweed",
                                  "Marks and Numbers 1": "MADE IN KOREA"})
        with patch.object(buyer_trade.radar_web, "search", side_effect=ValueError), patch.object(
            buyer_trade.radar_web, "fetch", return_value=html.encode()
        ) as fetch:
            rows, warnings = buyer_trade.collect(TERMS, 1, TODAY, urls=[MANIFEST])
        self.assertEqual(rows[0]["origin"], "marked_kr")
        self.assertTrue(warnings)
        fetch.assert_called_once_with(MANIFEST, max_bytes=2_000_000, same_host=True)

    def test_host_access_restriction_keeps_prior_evidence_and_stops(self):
        blocked = "https://www.importinfo.com/blocked-record"
        next_url = "https://www.importinfo.com/next-record"
        for status in (401, 403, 429):
            with self.subTest(status=status), patch.object(
                buyer_trade.radar_web, "search", return_value=[(next_url, "Roasted seaweed")]
            ), patch.object(buyer_trade.radar_web, "fetch", side_effect=[
                SHIPMENT.encode(), ValueError(f"HTTP {status}"),
            ]) as fetch:
                rows, warnings = buyer_trade.collect(TERMS, 4, TODAY, urls=[URL, blocked])
            self.assertEqual([call.args[0] for call in fetch.call_args_list], [URL, blocked])
            self.assertEqual(rows[0]["evidence_url"], URL)
            self.assertIn("열람을 제한", warnings[0])
