"""README shopping-mall journey, without external accounts or live job boards."""
import unittest
from datetime import date
from types import SimpleNamespace

import src  # noqa: F401
import linkedin_outbound
import meeting_and_health
import radar_business


class ShopFlow(unittest.TestCase):
    def test_job_body_can_match_but_expired_and_unrelated_jobs_do_not_rank(self):
        sample = dict(company="예시몰", title="쇼핑몰 운영", description="고객 상담",
                      url="https://example.com/jobs", source="saramin",
                      deadline_at="2027-01-02", published_at="2026-12-03")
        result = SimpleNamespace(status="ok", records=[
            dict(sample, deadline_at="2026-12-05"), dict(sample, description="광고 기획"), sample,
        ], metadata={"partial_failures": [{"source": "other", "status": "blocked"}]})
        rows, warnings = radar_business._rows(result, ["쇼핑몰 고객상담"], date(2026, 12, 21), hiring=True)
        self.assertEqual([row["status"] for row in rows], ["review", "closed"])
        self.assertEqual(rows[0]["date"], "2026-12-03")
        self.assertIn("blocked", warnings[0])

    def test_funding_date_is_not_a_deadline(self):
        item = dict(company="예시몰", title="예시몰 투자 유치", excerpt="물류센터 확장",
                    url="https://example.com/news", published_at="2026-12-01")
        result = SimpleNamespace(status="ok", records=[item], metadata={})
        rows, _ = radar_business._rows(result, ["물류센터"], date(2026, 12, 21), hiring=False)
        self.assertEqual(rows[0]["stage"], "투자 유치")
        self.assertNotIn("마감", rows[0]["details"])

    def test_decision_maker_and_user_question_are_preserved(self):
        profile = dict(product="상담 프로그램", customer="국내 쇼핑몰 상담 직원", buyer_persona="고객센터장",
                       sender_company="예시", sender_name="홍길동", sender_cta="이전 상담 내용은 어떻게 찾으세요?")
        icp = linkedin_outbound.build_linkedin_icp(profile, companies=["예시몰"])
        self.assertEqual(icp["roles"], ["고객센터장"])
        self.assertFalse(icp["locations"])
        plan = linkedin_outbound.build_linkedin_plan(dict(company="예시몰", title="고객센터장"), profile)
        self.assertIn(profile["sender_cta"], plan["dm_touch_1"])
        self.assertNotIn("자료 1장", plan["dm_touch_1"])
        self.assertNotIn("프로그램를", plan["dm_touch_1"])
        self.assertFalse(plan["automatic_send"])
        prep = meeting_and_health.generate_meeting_prep("예시몰", config=profile)
        self.assertIn(profile["sender_cta"], prep["markdown"])

    def test_commitments_are_separate_from_undecided_and_declined_actions(self):
        notes = ("화요일까지 내가 연동 안내서를 보내고 금요일까지 상대가 시험 일정을 알려주기로 했어. "
                 "이번 분기에는 견적을 요청하지 않기로 했습니다. 회신 일정은 미정입니다.")
        recap = meeting_and_health.generate_post_meeting("예시몰", notes)
        self.assertEqual(len(recap["next_steps"]), 2)
        self.assertEqual(len(recap["deferred"]), 2)
        self.assertNotIn("미정", recap["recap_email"])
        self.assertNotIn("견적", recap["recap_email"])
        self.assertIn("화요일", recap["recap_email"])
        self.assertIn("금요일", recap["recap_email"])
        self.assertFalse(recap["automatic_send"])

    def test_null_mx_and_disabled_sending_do_not_pass(self):
        def resolve(host, kind):
            if kind == "MX":
                return ["0 ."]
            if "._domainkey." in host:
                return ["v=DKIM1; p="]
            return ["v=spf1 -all"]
        result = meeting_and_health.check_domain_health("example.com", resolver=resolve)
        for key in ("mx", "spf", "dkim"):
            self.assertFalse(result["checks"][key]["ok"])
