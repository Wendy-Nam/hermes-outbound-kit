"""Exercise overseas source parsing without external dependencies."""
from datetime import date
from unittest import TestCase
from unittest.mock import patch

import src  # noqa: F401
import world_partners as partners

TODAY = date(2026, 12, 21)


class WorldPartnersTests(TestCase):
    def test_shopify_localized_service_and_verified_location(self):
        homepage = '<a href="/kr/partners/directory/services/migrations">모든 파트너 보기</a>'
        category = """
        {"value":"US","label":"United States"}
        <a href="/partners/directory/partner/sample">Sample</a>
        <a href="https://third.example/partners/directory/partner/other">Third party</a>
        """
        profile = """
        <h1>Sample Agency</h1>
        <dt><span>Primary location</span></dt><dd>Denver, United States</dd>
        """
        with patch.object(partners, "_load", side_effect=[homepage, category, category, profile]) as fetch:
            rows, warnings = partners.shopify(["migration"], ["US"], 5, TODAY)
        self.assertEqual(warnings, [])
        self.assertEqual([r["company"] for r in rows], ["Sample Agency"])
        self.assertIn("location=US", fetch.call_args_list[2].args[0])
        self.assertTrue(rows[0]["evidence_url"].endswith("/partner/sample"))
        self.assertEqual(rows[0]["role"], "partner")

    def test_partner_market_is_not_primary_location(self):
        profile = """
        <h1>Agency</h1>
        <dt><span>Primary location</span></dt><dd>Toronto, Canada</dd>
        <dt>Markets</dt><dd>United States</dd>
        """
        with patch.object(partners, "_load", return_value=profile):
            rows = partners._shopify_profile(("https://www.shopify.com/example", "Migrations", ("US", "United States")))
        self.assertEqual(rows, [])

    def test_ofwat_reads_official_winner_facts_and_topic(self):
        listing = '<a href="/winners/test/?tracking=discard">Test</a>'
        detail = """
        <main><h1>Acoustic trial</h1><ul class="winner-details">
            <li>Led by: Example Water</li><li>Amount awarded: £500,000</li>
            <li>Project completion date: ongoing</li>
        </ul><p>The leak detection trial focuses on distribution pipes.</p></main>"""
        with patch.object(partners, "_load", side_effect=[listing, detail]):
            rows, warnings = partners.ofwat(["leak detection"], ["GB"], 4, TODAY)
        self.assertEqual(warnings, [])
        self.assertEqual(rows[0]["company"], "Example Water")
        self.assertEqual(rows[0]["status"], "review")
        self.assertFalse("?" in rows[0]["evidence_url"])

    def test_ofwat_does_not_attribute_related_projects_to_another_winner(self):
        detail = """<main><h1>Different project</h1><ul class="winner-details">
            <li>Led by: Example Water</li></ul><p>Reducing plastic waste</p>
            <section class="leggo related-content-custom"><h3>Leak detection using dark fibre</h3></section></main>"""
        with patch.object(partners, "_load", return_value=detail):
            self.assertEqual(partners._ofwat_award(("https://example.org/", ["leak detection"], TODAY)), [])

    def test_competitor_case_has_explicit_roles_and_publication_date(self):
        raw = """
        <meta property="article:published_time" content="2026-04-10T17:00:00Z">
        <h1>Example Water, Texas | Leak project</h1>
        <p class="article_details_name">Client</p><p class="article_details_value">Example Water</p>
        <p class="article_details_name">Featured product</p><a>Sensor</a>
        <p class="article_details_name">Delivery partner</p><p class="article_details_value">Pipe Supply</p>
        <p>The solution for leak detection was supplied by distributor Pipe Supply.</p>
        """
        url = "https://supplier.example/case-studies/sample/"
        with patch.object(partners, "_load", return_value=raw):
            rows = partners._case_page((url, ["leak detection"], ["US"], TODAY))
            no_country = partners._case_page((url, ["leak detection"], ["GB"], TODAY))
        self.assertFalse(no_country)
        self.assertEqual([(r["company"], r["role"]) for r in rows],
                         [("Example Water", "buyer"), ("Pipe Supply", "distributor")])
        self.assertEqual(rows[0]["date"], "2026-04-10")

    def test_external_case_links_and_errors(self):
        page = """
        <a href="https://supplier.example/case-studies/leak-a/">Leak detection</a>
        <a href="https://other.example/case-studies/leak-b/">Leak detection</a>
        """
        self.assertEqual(list(partners._case_links(page, "https://supplier.example/case-studies/",
                                                   ["leak detection"])),
                         ["https://supplier.example/case-studies/leak-a/"])
        with patch.object(partners, "_load", side_effect=OSError):
            rows, warnings = partners.ofwat(["leak detection"], ["GB"], 4, TODAY)
        self.assertFalse(rows)
        self.assertTrue(warnings)
