"""Offline acceptance checks for overseas discovery, collection, and review."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import date, timedelta
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import src  # noqa: F401
import outbound
import world


PROFILE = {"product": "퇴비화 화장품 용기 OEM", "customer": "화장품 브랜드"}
PLAN = {
    "use": "소량의 퇴비화 용기를 위탁 생산",
    "buyer": "화장품 제조사",
    "avoid": "원료만 찾는 곳",
    "question": "",
    "channels": [
        {
            "id": "een", "countries": ["CZ"], "terms": ["compostable jar"],
            "reason": "유럽 브랜드의 위탁 생산 요청 확인",
            "signal": "소량 생산과 소재 인증 조건",
        },
    ],
}


def record(name, *, country="CZ", **changes):
    data = {
        "company": name, "country": country, "title": "Cosmetic jar request",
        "stage": "Original request", "quote": "Small-batch compostable containers",
        "evidence_url": "https://een.ec.europa.eu/partnering-opportunities/" + name.replace(" ", "-"),
        "next_step": "확정 주문량과 인증 요건 확인",
        "role": "anonymous", "status": "review",
    }
    return dict(data, **changes)


class OverseasDiscoveryTest(unittest.TestCase):
    def cli(self, args, *, stdin=""):
        output = StringIO()
        with redirect_stdout(output), patch("sys.stdin", StringIO(stdin)):
            code = outbound.main(["overseas", "discover", *args])
        return code, json.loads(output.getvalue())

    def test_anonymous_inquiry_is_separate_from_direct_outreach(self):
        import distributor_finder as finder
        from world_report import render
        row = record("익명 기업 (BRCZ20261110001)", date=date.today().isoformat(),
                     deadline=(date.today()+timedelta(days=20)).isoformat(),
                     evidence_url="https://een.ec.europa.eu/partnering-opportunities/short-request")
        with patch.dict(world.COLLECT, {"een": lambda *a: ([row], [])}):
            report = world.shortlist(world.gather(PROFILE, PLAN), {1})
        self.assertIn("공고 유효기간 종료일", render([report]))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.json"
            def run(mode="een_inquiry", **extra):
                path.write_text(json.dumps(report), encoding="utf-8")
                return finder.run_distributor_pipeline(
                    dict(PROFILE, sender_company="Test Labs", sender_name="Jin Kim") | extra,
                    home=Path(tmp).resolve(), mode=mode, exhibitors_file=path, product_names={"en": "compostable jars"})
            self.assertFalse(run("end_user")["items"])
            self.assertFalse(run("distributor")["items"])
            result = run()
            self.assertFalse(result["automatic_send"])
            self.assertIsNone(result["linkedin_handoff"])
            mail = result["items"][0]["outreach"]
            self.assertIn("BRCZ20261110001", mail["subject"])
            self.assertIn("South Korea", mail["touch_1"])
            self.assertIn("production in Europe", mail["touch_1"])
            self.assertTrue(mail["qa_touch_1"]["passed"])
            self.assertFalse(run(do_not_contact=["EEN"])["items"])
            with self.assertRaises(ValueError):
                run(product="다른 제품")
            with self.assertRaises(ValueError):
                run(sender_company="")
            world.rows_of(report)[0]["deadline"] = (date.today()-timedelta(days=1)).isoformat()
            self.assertFalse(run()["items"])
            report["review_state"] = "pending"
            with self.assertRaises(ValueError):
                run()

    def test_cli_brief_and_preview_do_not_collect(self):
        with patch.dict(world.COLLECT, {"een": lambda *args: self.fail("preview must not collect")}):
            rc, brief = self.cli(["--product", PROFILE["product"], "--brief"])
            self.assertEqual(rc, 0)
            self.assertEqual(set(brief["schema"]["required"]), set(PLAN))
            self.assertIn(PROFILE["product"], brief["task"])
            rc, report = self.cli(
                ["--product", PROFILE["product"], "--strategy", "-", "--plan", "--json"],
                stdin=json.dumps(PLAN),
            )
        self.assertEqual(rc, 0)
        self.assertEqual(report["review_state"], "plan")
        self.assertEqual(report["channels"][0]["rows"], [])

    def test_cli_collect_then_review_writes_report_and_vault(self):
        with TemporaryDirectory() as folder:
            folder = Path(folder)
            pending = folder / "pending.json"
            page = folder / "review.html"
            notes_file = folder / "notes.json"
            notes_file.write_text(json.dumps({"1": "소량 생산이 원문과 일치합니다."}), encoding="utf-8")
            vault = folder / "vault"
            with patch.dict(world.COLLECT, {"een": lambda *args: ([record("Eligible")], [])}):
                rc, report = self.cli(
                    ["--product", PROFILE["product"], "--strategy", "-", "--json",
                     "--save", str(pending), "--vault", str(vault)],
                    stdin=json.dumps(PLAN),
                )
            self.assertEqual(rc, 0)
            self.assertEqual(report["review_state"], "pending")
            self.assertFalse(vault.exists())
            rc, reviewed = self.cli(
                ["--review", str(pending), "--keep", "1", "--notes", str(notes_file), "--json",
                 "--html", str(page), "--vault", str(vault)],
            )
            self.assertEqual(rc, 0)
            self.assertEqual(reviewed["review_state"], "reviewed")
            self.assertIn(record("Eligible")["evidence_url"], page.read_text())
            self.assertIn("소량 생산이 원문과 일치합니다.", page.read_text())
            self.assertEqual(world.rows_of(reviewed)[0]["quote"], record("Eligible")["quote"])
            notes = list(vault.glob("Market Intelligence/Radar/*.md"))
            self.assertEqual(len(notes), 1)
            self.assertIn("[원문](", notes[0].read_text())

    def test_market_expands_only_without_explicit_restriction(self):
        results = [record("Czech"), record("French", country="FR")]
        with patch.dict(world.COLLECT, {"een": lambda *args: (results, [])}):
            open_report = world.gather(PROFILE, PLAN)
            restricted = world.gather(PROFILE, PLAN, restriction={"CZ"})
        self.assertEqual({r["country"] for r in world.rows_of(open_report)}, {"CZ", "FR"})
        self.assertEqual({r["country"] for r in world.rows_of(restricted)}, {"CZ"})

    def test_dnc_exclusions_bad_provenance_and_duplicate_records_are_filtered(self):
        results = [
            record("Hold Company"), record("Retired", quote="Old mold only"),
            record("Wrong Source", evidence_url="https://example.org/request"),
            record("Private", quote="sales@example.org"),
            record("Secret Link", evidence_url="https://een.ec.europa.eu?access_token=not-public"),
            record("Authenticated Link", evidence_url="https://een.ec.europa.eu?auth=not-public"),
            record("Eligible"), record("Eligible"),
        ]
        profile = dict(PROFILE, do_not_contact=["Hold Company"], exclude_keywords=["Old mold"])
        with patch.dict(world.COLLECT, {"een": lambda *args: (results, [])}):
            report = world.gather(profile, PLAN)
        self.assertEqual([r["company"] for r in world.rows_of(report)], ["Eligible"])
        self.assertEqual(report["excluded"], 7)

    def test_expired_results_cannot_be_approved(self):
        deadline = (date.today() - timedelta(days=2)).isoformat()
        with patch.dict(world.COLLECT, {"een": lambda *args: ([record("Expired", deadline=deadline)], [])}):
            pending = world.gather(PROFILE, PLAN)
        self.assertEqual(world.rows_of(pending)[0]["status"], "closed")
        with self.assertRaises(ValueError):
            world.shortlist(pending, {1})
        reviewed = world.shortlist(pending, set())
        self.assertEqual(world.rows_of(reviewed), [])
        self.assertEqual(reviewed["closed_count"], 1)

    def test_collection_from_a_prior_day_cannot_be_approved(self):
        with patch.dict(world.COLLECT, {"een": lambda *args: ([record("Eligible")], [])}):
            pending = world.gather(PROFILE, PLAN)
        pending["as_of"] = (date.today() - timedelta(days=1)).isoformat()
        with self.assertRaises(ValueError):
            world.shortlist(pending, {1})

    def test_invalid_plan_cannot_collect(self):
        for key, value in (
            ("countries", ["EU"]), ("terms", ["https://example.org/p"]), ("terms", ["secret batch"]),
        ):
            with self.subTest(key=key, value=value):
                plan = deepcopy(PLAN)
                plan["channels"][0][key] = value
                with patch.dict(world.COLLECT, {"een": lambda *args: self.fail("invalid plan reached collection")}):
                    with self.assertRaises(ValueError):
                        world.gather(PROFILE, plan)

    def test_cli_rejects_an_unknown_review_number(self):
        with TemporaryDirectory() as folder:
            pending = Path(folder) / "pending.json"
            with patch.dict(world.COLLECT, {"een": lambda *args: ([record("Eligible")], [])}):
                pending.write_text(json.dumps(world.gather(PROFILE, PLAN)), encoding="utf-8")
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as failure:
                outbound.main(["overseas", "discover", "--review", str(pending), "--keep", "99"])
        self.assertEqual(failure.exception.code, 2)

    def test_model_keeps_named_distributor_only_from_selected_case(self):
        plan = deepcopy(PLAN)
        plan["channels"][0]["id"] = "cases"
        url = "https://example.org/case-studies/reference"
        records = [record("Operator", role="buyer", evidence_url=url),
                   record("Distributor", role="distributor", evidence_url=url),
                   record("Other", role="distributor", evidence_url=url + "-other")]
        with patch.dict(world.COLLECT, {"cases": lambda *_: (records, [])}), patch.object(
                world.strategy, "infer", return_value={"keep": [1]}):
            pending = world.gather(PROFILE, plan)
            result = world.model_review((1, "model"), pending)
        self.assertEqual([r["company"] for r in world.rows_of(result)], ["Operator", "Distributor"])

    def test_local_model_replans_after_first_search_is_empty(self):
        next_plan = deepcopy(PLAN)
        next_plan["channels"][0]["terms"] = ["PHA container"]

        def collect(terms, *args):
            return ([record("Eligible")] if terms == ["PHA container"] else [], [])

        with patch.dict(world.COLLECT, {"een": collect}), patch.object(
            world.strategy, "infer", side_effect=[PLAN, next_plan, {"keep": [1]}],
        ) as infer:
            report = world.automate((1, "local-test"), PROFILE)
        self.assertEqual(infer.call_count, 3)
        self.assertEqual(report["review_state"], "reviewed")
        self.assertEqual([r["company"] for r in world.rows_of(report)], ["Eligible"])
