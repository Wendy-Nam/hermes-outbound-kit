import json
import unittest
from unittest.mock import patch

import src  # noqa: F401
import buyer_discovery as discovery


TERMS = ["face serum", "serum"]
URL = "https://skincareexample.com/products/a"

def page(*, name="Skincare Example", title="Water Face Serum", locale="en-GB",
         currency="GBP", origin="Made in South Korea", description=None):
    summary = description or "Fragrance free. " + "Water based. " * 30 + origin
    payload = json.dumps({"@type": "Product", "name": title, "description": summary,
                          "offers": [{"priceCurrency": currency}]})
    return (f'<html lang="{locale}"><title>{title} | {name}</title>'
            f'<meta property="og:site_name" content="{name}">'
            f'<script type="application/ld+json">{payload}</script>'
            f'<h1>{title}</h1><p>{description or "Fragrance free. " + "Water based. " * 30}</p>'
            f'<p>{origin}</p></html>')


class BuyerDiscoveryTest(unittest.TestCase):
    def test_verifies_same_product_on_original_public_store(self):
        with patch.object(discovery.web, "search", return_value=[(URL, "untrusted search snippet")]), patch.object(
            discovery.sites, "read", return_value=page()
        ) as read:
            rows, warnings = discovery.discover(TERMS)
        self.assertEqual(rows, [{"company": "Skincare Example", "country": "GB",
                                "website": "https://skincareexample.com/", "pages": [URL]}])
        self.assertEqual(warnings, [])
        read.assert_called_once_with(URL)

    def test_korea_must_be_source_not_customer_market(self):
        for sentence in ("Our seaweed is imported from China for resale in South Korea.",
                         "We purchase seaweed from China and sell it in South Korea.",
                         "We import seaweed into South Korea."):
            self.assertEqual(discovery.sites.evidence(sentence, ["seaweed"])["type"], "catalog")
        self.assertEqual(discovery.sites.evidence("We import seaweed from South Korea.", ["seaweed"])["type"], "sourcing")

    def test_rejects_wrong_company_or_market_or_origin(self):
        for fixture in (page(name="Unrelated Company"), page(currency="USD"),
                        page(origin="Made in China"), page(origin="Not made in South Korea")):
            self.assertIsNone(discovery._check(URL, fixture, TERMS, set()))
        self.assertIsNone(discovery._check(URL, page(), TERMS, {"US"}))
        self.assertIsNone(discovery._check(URL, page(origin="Made in Korea").replace(
            "<h1>Water Face Serum</h1>", "<h1>Different item</h1>"), TERMS, set()))

    def test_does_not_borrow_origin_from_another_product(self):
        match = discovery.sites.product_evidence("https://seller.example/about",
            "<p>Turbine seals are made in Germany. Our lunchroom snacks are made in South Korea.</p>",
            ["turbine seals"])
        self.assertEqual(match["type"], "catalog")
        for description in (
            "<p>Our other product is made in South Korea.</p>",
            "<h2>Related Products</h2><p>Made in South Korea</p>",
            "<p>Not made in South Korea.</p>",
        ):
            self.assertEqual(discovery.sites.product_evidence(
                URL, "<title>Face Serum | Store</title><h1>Face Serum</h1>" + description, TERMS
            )["type"], "catalog")

    def test_reads_separate_country_field_for_exact_product(self):
        record = discovery.sites.product_evidence(URL,
            "<title>Face Serum | Store</title><h1>Face Serum</h1><dl>"
            "<dt>Country of Origin</dt><dd>South Korea</dd></dl>", TERMS)
        self.assertEqual(record, dict(type="origin_text", term="face serum", title="Face Serum",
                                      quote="Face Serum … Country of Origin South Korea"))

    def test_filters_directories_limits_fetch_and_reports_failure(self):
        links = [("https://www.importinfo.com/example-site", "Shipment")] + [
            (f"https://example{i}.com/item", "store") for i in range(16)]
        with patch.object(discovery.web, "search", return_value=links), patch.object(
            discovery.sites, "read", return_value=""
        ) as read:
            rows, warnings = discovery.discover(TERMS)
        self.assertEqual(read.call_count, 8)
        self.assertFalse(any("importinfo" in call.args[0] for call in read.call_args_list))
        self.assertFalse(rows)
        self.assertTrue(warnings)
