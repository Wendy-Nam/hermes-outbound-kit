"""Regression coverage for joining the public-sales evidence and G2B monitor."""
from __future__ import annotations

from datetime import date, datetime, timezone
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import src  # noqa: F401
from public_g2b import match_g2b
from g2b_monitor import _parse_response, normalize_g2b_record, run_g2b_monitor


AS_OF = date(2027, 1, 15)
AGENCY = "가온시청"
PROJECT = "민원 분류 시스템"


def notice(**values):
    return {
        "stage": "bid_notice", "agency": AGENCY, "title": PROJECT,
        "url": "https://www.g2b.go.kr/link/view?id=SAMPLE",
        "notice_no": "SAMPLE", "notice_seq": "00", "fiscal_year": 2027,
        "posted_at": "2027-01-10", "expected_period": "2027-02-05 10:00:00",
        "budget": "150000000", "conditions": "제안요청서 참조",
        **values,
    }


def matches(*records):
    return match_g2b({"records": list(records)}, AGENCY, PROJECT, 2027, AS_OF)


class TestPublicG2b(unittest.TestCase):
    def test_stage_status_and_exact_match(self):
        result = matches(
            notice(stage="order_plan", expected_period="202702"),
            notice(stage="prespec", expected_period="2027-01-11"),
            notice(agency=" 가온 시청 ", title="민원 분류　시스템"),
            notice(agency="가온시청 민원과", notice_no="OTHER"),
            notice(title="민원 분류 시스템 유지보수", notice_no="OTHER2"),
            notice(fiscal_year=2026, notice_no="OLD"),
        )
        self.assertEqual([row["status"] for row in result], ["open", "prespec", "planned"])
        self.assertEqual(result[0]["conditions"], "제안요청서 참조")

    def test_revision_and_cancellation(self):
        amend = notice(notice_seq="01", expected_period="202701141000")
        cancel = notice(notice_seq="02", notice_kind="취소공고", expected_period="")
        self.assertEqual([row["status"] for row in matches(amend, notice())], ["closed"])
        self.assertEqual([row["status"] for row in matches(amend, cancel, notice())], ["cancelled"])
        self.assertEqual(matches(notice(), {**amend, "title": "변경된 사업"}), [])
        self.assertEqual([row["status"] for row in matches(
            notice(), {**cancel, "revised_at": "2027-01-16"}
        )], ["open"])

    def test_unknown_and_unsafe_records(self):
        for raw in (
            notice(expected_period=""),
            notice(expected_period="2027-01-15 23:00"),
            notice(expected_period="2027-02-05 99:00"),
            notice(url="https://www.g2b.go.kr.evil.example/"),
            notice(url="https://foo@www.g2b.go.kr/"),
            notice(url="https://www.g2b.go.kr/link/view?serviceKey=placeholder"),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(matches(raw)[0]["status"], "unknown")
        self.assertEqual(matches(notice(fiscal_year="", expected_period="2028-02-05")), [])
        self.assertEqual(matches(notice(posted_at="2027-01-16")), [])
        old_state = {"items": {"old": {
            "stage": "bid_notice", "title": "2027년 " + PROJECT, "agency": AGENCY,
            "posted_at": "2027-01-10",
        }}}
        result = match_g2b(old_state, AGENCY, "2027년 " + PROJECT, 2027, AS_OF)
        self.assertEqual(result[0]["status"], "unknown")

    def test_g2b_monitor_state_and_report_roundtrip(self):
        with TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "state.json"
            fixtures = [{
                "_stage": "bid_notice", "bidNtceNo": "SAMPLE",
                "bidNtceOrd": "00", "bidNtceNm": PROJECT, "dminsttNm": AGENCY,
                "bidNtceDt": "2027-01-10 08:30:00", "bidClseDt": "2027-02-05 10:00:00",
                "asignBdgtAmt": "150000000",
            }]
            report = run_g2b_monitor(
                keywords=["민원"], stages=["bid_notice"], state_path=state_path,
                fixture_items=fixtures,
            )
            state = json.loads(state_path.read_text(encoding="utf-8"))
            expected = match_g2b(report, AGENCY, PROJECT, 2027, AS_OF)
            self.assertEqual(len(expected), 1)
            self.assertEqual(expected[0]["status"], "open")
            self.assertEqual(expected[0]["budget"], "150000000")
            self.assertIn("bidPbancNo=SAMPLE", expected[0]["url"])
            self.assertEqual(match_g2b(state, AGENCY, PROJECT, 2027, AS_OF), expected)

            fixtures.append({**fixtures[0], "ntceKindNm": "취소공고", "rgstDt": "2027-01-12 08:30"})
            run_g2b_monitor(
                keywords=["민원"], stages=["bid_notice"], state_path=state_path,
                fixture_items=fixtures,
            )
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(match_g2b(state, AGENCY, PROJECT, 2027, AS_OF)[0]["status"], "cancelled")

    def test_stage_uses_own_dates_and_title_and_public_conditions(self):
        result = normalize_g2b_record({
            "bidNtceNm": PROJECT, "prdctClsfcNoNm": "서비스", "rgstDt": "2027-01-03",
            "bidNtceDt": "2027-01-05", "chgDt": "2027-01-07", "bidClseDt": "2027-02-01",
            "cntrctCnclsMthdNm": "제한경쟁", "bidMethdNm": "전자입찰",
        }, "bid_notice")
        self.assertEqual(result["title"], PROJECT)
        self.assertEqual(result["posted_at"], "2027-01-05")
        self.assertEqual(result["revised_at"], "2027-01-07")
        self.assertEqual(result["expected_period"], "2027-02-01")
        self.assertEqual(result["conditions"], "입찰방식 전자입찰 · 계약체결 제한경쟁")
        plan = normalize_g2b_record({"orderYear": "2027", "orderMnth": "3"}, "order_plan")
        self.assertEqual(plan["expected_period"], "2027-03")

    def test_search_operations_chunk_ranges_and_page(self):
        calls = []
        bid = {"bidNtceNm": PROJECT, "bidNtceNo": "B-2", "bidClseDt": "2027-01-28",
               "dminsttNm": AGENCY, "bidNtceDt": "2027-01-15"}

        class Opener:
            def open(self, request, timeout):
                url = urlsplit(request.full_url)
                query = {key: values[0] for key, values in parse_qs(url.query).items()}
                calls.append((url.path, query))
                second_page = query["pageNo"] == "2"
                paged = "BidPublicInfoService02" in url.path and query["inqryBgnDt"] == "202701150000"
                body = {"totalCount": "101" if paged else "0", "numOfRows": "100",
                        "items": {"item": bid} if paged and second_page else []}
                return io.BytesIO(json.dumps({
                    "response": {"header": {"resultCode": "00"}, "body": body},
                }).encode())

        class FixedDatetime(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime(2027, 1, 14, 16, tzinfo=timezone.utc).astimezone(tz)

        with TemporaryDirectory() as tmp, patch("g2b_monitor.datetime", FixedDatetime), patch(
            "g2b_monitor.web_extract.resolve_env_key", return_value="placeholder%2Bkey",
        ):
            report = run_g2b_monitor(
                keywords=["민원"], stages=["order_plan", "prespec", "bid_notice"],
                state_path=Path(tmp) / "state.json", posted_from="2027-01-08", opener=Opener(),
                min_interval=0,
            )
        self.assertEqual(report["status"], "ok")
        self.assertEqual(len(calls), 7)
        self.assertEqual(report["new_actionable"][0]["notice_no"], "B-2")
        endpoints = {
            "/1230000/ao/OrderPlanSttusService/getOrderPlanSttusListServcPPSSrch": "bizNm",
            "/1230000/ao/HrcspSsstndrdInfoService/getPublicPrcureThngInfoServcPPSSrch": "prdctClsfcNoNm",
            "/1230000/ad/BidPublicInfoService02/getBidPblancListInfoServcPPSSrch02": "bidNtceNm",
        }
        for path, query in calls:
            keyword = endpoints[path]
            self.assertEqual(query[keyword], "민원")
            self.assertEqual(query["serviceKey"], "placeholder+key")
            self.assertEqual(query.get("inqryDiv"), None if keyword == "bizNm" else "1")
            self.assertIn((query["inqryBgnDt"], query["inqryEndDt"]),
                          {("202701080000", "202701142359"), ("202701150000", "202701152359")})

    def test_gateway_error_does_not_replace_state_or_expose_key(self):
        class ErrorOpener:
            def open(self, request, timeout):
                return io.BytesIO(b"""<OpenAPI_ServiceResponse><cmmMsgHeader>
                <returnReasonCode>30</returnReasonCode>
                <errMsg>placeholder</errMsg></cmmMsgHeader></OpenAPI_ServiceResponse>""")

        with TemporaryDirectory() as tmp, patch(
            "g2b_monitor.web_extract.resolve_env_key", return_value="placeholder",
        ):
            state = Path(tmp) / "state.json"
            state.write_text('{"items":{"original":{}}}', encoding="utf-8")
            report = run_g2b_monitor(
                keywords=["민원"], state_path=state, initialize=True, opener=ErrorOpener(),
                min_interval=0,
            )
            self.assertEqual(report["status"], "error")
            self.assertEqual(json.loads(state.read_text())["items"], {"original": {}})
            self.assertIn("오류 코드 30", str(report))
            self.assertNotIn("placeholder", str(report))
            invalid = run_g2b_monitor(
                keywords=["민원"], posted_from="2027-02-30", state_path=state,
                opener=ErrorOpener(),
            )
            self.assertEqual(invalid["status"], "invalid_range")
        self.assertEqual(_parse_response(b'{"response":{"header":{"resultCode":"03"}}}')[0], "ok")

    def test_existing_tender_workflow_uses_new_search_route(self):
        import sources_signals
        calls = []
        payload = {"response": {"header": {"resultCode": "00"}, "body": {"items": [{
            "bidNtceNm": PROJECT, "dminsttNm": AGENCY, "bidNtceNo": "DEMO",
            "bidNtceDt": "2027-01-12 11:00:00", "bidClseDt": "2027-01-27",
        }]}}}

        def fake_read(url, *args, **kwargs):
            calls.append(urlsplit(url))
            return "ok", json.dumps(payload).encode(), None

        with patch.object(sources_signals, "_read_env_key", return_value="placeholder"), patch.object(
            sources_signals, "fetch_bytes", side_effect=fake_read
        ):
            result = sources_signals.collect_tenders_g2b("민원", "2027-01-15T10:00:00Z", days=14)
        self.assertEqual(len(result.records), 1)
        self.assertEqual(len(calls), 3)
        for url in calls:
            self.assertTrue(url.path.endswith("BidPublicInfoService02/getBidPblancListInfoServcPPSSrch02"))
            args = parse_qs(url.query)
            self.assertEqual(args["bidNtceNm"], ["민원"])
            begin = date.fromisoformat(args["inqryBgnDt"][0][:8])
            end = date.fromisoformat(args["inqryEndDt"][0][:8])
            self.assertLess((end - begin).days, 7)
