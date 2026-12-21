"""Keep the evidence and the seller's intent together through the overseas workflow."""
from datetime import date
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import src  # noqa: F401
import distributor_finder
import world
from world_report import render


class ShopifyReviewTest(unittest.TestCase):
    def test_confirmed_secondary_source_reaches_implementation_draft_and_note(self):
        url = "https://partner.example.org/services"
        passage = "We configure returns and exchanges."
        selected = {
            "ref": 2, "company": "Example Agency", "country": "GB", "role": "partner",
            "status": "review", "title": "App integrations", "stage": "Directory",
            "quote": "App implementation services",
            "evidence_url": "https://www.shopify.com/partners/directory/partner/example",
            "next_step": "Ask who implements apps.",
        }
        pending = {
            "review_state": "pending", "as_of": date.today().isoformat(), "excluded": 0,
            "product": "Shopify returns app",
            "channels": [{"id": "shopify", "countries": ["GB"], "initial_countries": ["GB"],
                          "terms": ["integrations"], "reason": "UK agencies", "original_reason": "UK agencies", "signal": "Returns",
                          "warnings": [], "rows": [selected]}],
        }
        with patch.object(world.world_web.web, "fetch", return_value=f"<h1>Services</h1><p>{passage}</p>".encode()):
            report = world.shortlist(pending, {2}, {"2": {"fit": "Check the return workflow.",
                                                        "url": url, "quote": passage}})
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "reviewed.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            result = distributor_finder.run_distributor_pipeline(
                {"product": "Shopify returns app", "sender_name": "Mina Kim", "sender_company": "Return Desk"},
                mode="distributor", exhibitors_file=path, vault=temporary,
            )
            rendered = render([report])
            candidate = result["items"][0]["candidate"]
            draft = result["items"][0]["outreach"]
            note = next((Path(temporary) / "Distributors" / "Candidates").glob("*.md")).read_text()
        self.assertIn(url, rendered)
        self.assertEqual(candidate["source_url"], selected["evidence_url"])
        self.assertEqual(candidate["supplemental_url"], url)
        self.assertIn(url, note)
        self.assertIn(passage, note)
        self.assertIn("Shopify 구축 협력", note)
        self.assertEqual(draft["subject"], "Shopify app implementation partnership")
        self.assertIn("Shopify’s Partner Directory", draft["touch_1"])
        self.assertIn("Shopify client projects", draft["touch_2"])
        self.assertTrue(draft["qa_touch_1"]["passed"])
        self.assertTrue(draft["qa_touch_2"]["passed"])
        self.assertNotIn(passage, draft["touch_1"])

    def test_unverified_secondary_source_is_rejected(self):
        with patch.object(world.world_web.web, "fetch", return_value=b"<p>Something else.</p>"):
            with self.assertRaisesRegex(ValueError, "원문에서"):
                world.review_note({"fit": "", "url": "https://example.org/services",
                                   "quote": "Unverified claim in the source."})
        self.assertEqual(world.review_note("Legacy note."), {"fit": "Legacy note."})

    def test_outreach_merges_installed_and_explicit_do_not_contact(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary).resolve()
            leads = home / "partners.json"
            leads.write_text(json.dumps([{"company": name, "country": "GB"}
                                         for name in ("Installed Block", "Config Block", "Allowed")]))
            (home / "outbound-profile.json").write_text(json.dumps({"do_not_contact": ["Installed Block"]}))
            config = {"product": "Shopify returns app", "sender_name": "Mina Kim",
                      "sender_company": "Return Desk", "do_not_contact": "Config Block"}
            with patch.dict("os.environ", {"HERMES_HOME": str(home)}):
                result = distributor_finder.run_distributor_pipeline(
                    config, mode="distributor", exhibitors_file=leads,
                )
        self.assertEqual(result["skipped_dnc"], ["Installed Block", "Config Block"])
        self.assertEqual(result["items"][0]["candidate"]["company"], "Allowed")

    def test_reexport_keeps_edited_notes_and_links_latest_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary).resolve()
            vault = home / "sales"
            leads = home / "partners.json"
            leads.write_text(json.dumps([{"company": "Example Agency", "country": "GB",
                                           "source_url": "https://agency.example.org/old"}]))
            profile = {"product": "Shopify returns app", "sender_name": "Mina Kim",
                       "sender_company": "Return Desk"}

            def run():
                return distributor_finder.run_distributor_pipeline(
                    profile, mode="distributor", exhibitors_file=leads, vault=vault, home=home,
                )["vault"]

            first = run()
            self.assertEqual(first, run())
            candidate = vault / "Distributors/Candidates/GB-Example-Agency.md"
            board = Path(first["pipeline"])
            edited_candidate = candidate.read_bytes() + "미팅 예약 기록\n".encode()
            edited_board = board.read_bytes() + "사용자가 추가한 영업 노트\n".encode()
            candidate.write_bytes(edited_candidate)
            board.write_bytes(edited_board)
            leads.write_text(json.dumps([{"company": "Example Agency", "country": "GB",
                                          "source_url": "https://agency.example.org/new"},
                                         {"company": "New Agency", "country": "US"}]))

            second = run()
            paths = sorted(vault.rglob("*.md"))
            self.assertEqual(second, run())
            self.assertEqual(paths, sorted(vault.rglob("*.md")))
            self.assertEqual(candidate.read_bytes(), edited_candidate)
            self.assertEqual(board.read_bytes(), edited_board)
            self.assertEqual(Path(second["original_pipeline"]), board)
            latest_board = Path(second["pipeline"])
            self.assertNotEqual(latest_board, board)
            revised = next((vault / "Distributors/Updates").glob("GB-Example-Agency-*.md"))
            self.assertIn("https://agency.example.org/new", revised.read_text())
            self.assertIn(f"[[Distributors/Updates/{revised.stem}", latest_board.read_text())
            self.assertIn("[[Distributors/Candidates/US-New-Agency", latest_board.read_text())

    def test_reexport_rejects_symlink_notes_and_directories(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary).resolve()
            vault = home / "sales"
            folder = vault / "Distributors"
            folder.mkdir(parents=True)
            outside = home / "untouched.md"
            outside.write_text("original")
            (folder / "Pipeline.md").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "일반 볼트 파일"):
                distributor_finder.export_distributors_to_vault([], vault, mode="distributor")
            (folder / "Pipeline.md").unlink()
            (folder / "Updates").symlink_to(home, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "일반 볼트 폴더"):
                distributor_finder.export_distributors_to_vault([], vault, mode="distributor")
            self.assertEqual(outside.read_text(), "original")
