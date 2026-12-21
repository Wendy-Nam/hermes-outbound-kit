"""Product routing, original evidence, privacy changes and non-contact boundary."""
import io
import json
import os
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import src  # noqa: F401
import daily_briefing
import radar
import radar_privacy
import radar_web

DAY = date(2026, 12, 21)
NOTICE = "https://guide.example.com/notice"
ROW = {"company":"예시공업", "title":"생산라인 설비", "quote":"생산라인 설비 50백만원",
       "evidence_url":"https://example.com/fund", "stage":"시설 투자", "date":"2026-12-09",
       "next_step":"집행 여부 확인", "status":"review"}


class TestRadar(unittest.TestCase):
    def test_routes_without_sources(self):
        for product, expected in [
            ("공공기관 ISP 컨설팅", ["software"]),
            ("공공기관 SW 사업 BPR", ["software"]),
            ("지자체 민원 챗봇", ["software"]),
            ("공공기관 전산장비", ["software"]),
            ("치매안심센터 위탁 운영", ["outsourcing"]),
            ("복지관 공공 예약 시스템", ["outsourcing", "software"]),
            ("공장 자동화 설비와 물류창고 구축", ["investment", "industry"]),
            ("반도체 정밀가공 생산라인 장비", ["investment"]),
            ("기업용 고객 상담 이력 통합", ["privacy"]),
            ("이커머스 CRM 연동", ["privacy"]),
            ("Enterprise email signature management", []),
            ("민간 병의원 업무 배정 AI", []),
            ("운동화", [])]:
            with self.subTest(product=product):
                self.assertEqual([r["id"] for r in radar.route(product)], expected)

    def test_profile_and_offline_plan(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, HERMES_HOME=tmp):
            config = Path(tmp) / "outbound-profile.json"
            config.write_text(json.dumps({"product":"기밀브랜드 CRM", "customer":"민간기업",
                                          "sender_email":"hidden@example.org"}), encoding="utf-8")
            out = io.StringIO()
            with patch("radar_web.fetch", side_effect=AssertionError), redirect_stdout(out):
                self.assertEqual(radar.main(["--config", str(config), "--plan", "--json", "--planner", "rules"]), 0)
            data = json.loads(out.getvalue())
            self.assertNotIn("hidden", out.getvalue())
            self.assertEqual(data["channels"][0]["terms"], ["마케팅"])

    def test_filter_dnc_unrelated_and_incomplete(self):
        found = [ROW, ROW, dict(ROW, company="(주)금지회사"), dict(ROW, company="제외대상"),
                 dict(ROW, company="불명", evidence_url=""), dict(ROW, title="신축 공장 공사비")]
        with patch.dict(radar.COLLECT, investment=lambda *_: (found, [])):
            results = radar.investigate({"product":"생산라인 자동화 설비", "do_not_contact":["주식회사 금지회사"],
                                         "exclude_keywords":"제외대상"})
        self.assertEqual(len(results["channels"][0]["rows"]), 1)
        self.assertEqual(results["excluded"], 5)

    def test_one_channel_fails_no_secret_and_keep_other(self):
        def broken(*args):
            raise RuntimeError("hidden@example.org")
        with patch.dict(radar.COLLECT, industry=broken, investment=lambda *_: ([ROW], [])), \
                patch("radar.shutil.which", return_value="/bin/pdftotext"):
            report = radar.investigate({"product":"공장 자동화 설비"})
        self.assertIn("조회 실패", report["channels"][1]["warnings"][0])
        self.assertNotIn("hidden", str(report))
        self.assertEqual(len(report["channels"][0]["rows"]), 1)

    def test_briefing_without_contacts(self):
        with TemporaryDirectory() as tmp, patch.dict(radar.COLLECT, investment=lambda *_: ([ROW], [])):
            report = radar.investigate({"product":"생산라인 자동화 설비"})
            one = radar.save_note(tmp, report)
            two = radar.save_note(tmp, report)
            self.assertNotEqual(one, two)
            self.assertIn(ROW["evidence_url"], one.read_text(encoding="utf-8"))
            metrics = daily_briefing.build_daily_briefing(tmp, write_note=False)["metrics"]
            self.assertEqual(metrics["radar_reports"], 2)
            self.assertEqual(metrics["live_leads"], 0)
            self.assertEqual(metrics["sent_total"], 0)

    def test_public_hosts_and_private_resolution(self):
        for url in ["http://example.com", "https://127.0.0.1", "https://[::1]/", "https://localhost/",
                    "https://example.com:8080", "https://u:p@example.com/", "file:///etc/passwd"]:
            self.assertFalse(radar_web.public_url(url))
        with patch("socket.getaddrinfo", return_value=[(0,0,0,0,("192.168.1.1",443))]):
            self.assertFalse(radar_web.public_url("https://example.com",resolve=True))

    def test_service_transition(self):
        doc = ("2026.06.26 개인정보처리방침 개정 안내 | 가나다 사용 가이드 "
               "실시간 채팅 상담 (국내위탁) 채널코퍼레이션 삭제 실시간 채팅 상담 (국외위탁) Intercom 신규 추가 "
               "변경된 정책은 2026년 07월 03일 자로 효력이 발생됩니다.")
        result = radar_privacy.parse(NOTICE, doc, ["상담"], DAY)
        self.assertIn("Intercom", result["title"])
        self.assertTrue(result["company"].startswith("가나다"))
        self.assertEqual(result["date"], "2026-07-03")
        self.assertEqual(result["status"], "review")

    def test_notice_old_column_not_positive_or_button_brand(self):
        old = ("2026.06.26 개인정보처리방침 개정 변경 전 개인정보 처리 위탁 " + "이전 업무 범위 안내 " * 6 +
               "Zendesk 고객 상담 플랫폼 운영 변경 후 처리위탁 없음")
        self.assertIsNone(radar_privacy.parse(NOTICE, old, ["상담"], DAY))
        doc = "로그인 무료로 시작하기 개인정보처리방침 시행일 2026.12.19 업무 위탁 채널코퍼레이션 고객 상담 채팅 응대"
        self.assertNotIn("시작하기", radar_privacy.parse(NOTICE, doc, ["상담"], DAY)["company"])
        removed = "2026.12.01 개인정보처리방침 변경 고객 상담 위탁 Zendesk 삭제"
        self.assertEqual(radar_privacy.parse(NOTICE, removed, ["상담"], DAY)["status"], "closed")

    def test_discovery_is_not_evidence_or_freeform_profile_search(self):
        with patch("radar_web.search", return_value=[(NOTICE, "개인정보처리방침 Zendesk 고객상담")]) as query, \
                patch("radar_web.fetch", return_value=b"<p>Nothing here</p>"):
            result = radar.investigate({"product":"기밀이름 고객 상담 시스템", "customer":"기업용"})
        self.assertNotIn("기밀이름", str(query.call_args_list))
        self.assertEqual(result["channels"][0]["rows"], [])
