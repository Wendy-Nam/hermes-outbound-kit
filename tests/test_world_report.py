"""Offline checks for overseas report provenance, navigation and evidence display."""

from html.parser import HTMLParser
import unittest

import src  # noqa: F401
from world_report import render


ROW = dict(
    company="Example Partner",
    country="GB",
    title="Leak detection trial",
    stage="실증 과제",
    date="2026-09-15",
    decision="실증 협력",
    quote="Leak type on distribution mains",
    evidence_url="https://example.org/research/award",
    next_step="현장 시험과 후속 발주를 확인합니다.",
    fit="상수도관 실증",
    role="partner",
    status="review",
)
CHANNEL = dict(
    id="ofwat",
    countries=["GB"],
    terms=["leak detection"],
    reason="영국 수도 사업자의 실증 과제 확인",
    signal="후속 기술 검증 계획",
    warnings=["원문 1건 조회 실패"],
    rows=[ROW],
)
REPORT = dict(
    product="상수도 누수 탐사 장비",
    use="관로 누수 위치 파악",
    buyer="수도 운영사",
    avoid="종료된 조사",
    planner="제품 분석",
    as_of="2026-12-21",
    review_state="reviewed",
    channels=[CHANNEL],
)


class Document(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "a":
            self.links.append(dict(attrs)["href"])


class WorldReportTest(unittest.TestCase):
    def test_report_surfaces_country_role_decision_provenance_and_warnings(self):
        document = render([REPORT, {**REPORT, "product":"폐수 처리용 필터", "channels":[]}])
        self.assertIn("#product-2", Document(document).links)
        for label in ("영국", "선택 이유", "영국 수도 사업자의 실증 과제 확인", "leak detection",
                      "협력 후보", "실증 협력", "현장 시험", "원문 1건 조회 실패",
                      "상수도관 실증", "관로 누수 위치 파악", "2026-09-15", "검토 완료"):
            self.assertIn(label, document)
        self.assertIn(ROW["evidence_url"], Document(document).links)

    def test_expired_rows_not_shown_as_opportunities(self):
        row = dict(ROW, status="watch", deadline="2026-10-01", decision="진행 중")
        html = render([{**REPORT, "channels":[{**CHANNEL, "rows":[row]}]}])
        self.assertIn("원문 마감일 2026-10-01", html)
        self.assertIn("종료 1건", html)
        self.assertNotIn("진행 중", html)
        self.assertNotIn("살펴볼 기회 1건", html)

    def test_pending_and_planning_views_have_distinct_status(self):
        html = render([{**REPORT, "review_state": "pending"}])
        self.assertIn("검토 전 자료", html)
        self.assertIn("판단 대기", html)
        html = render([{**REPORT, "review_state":"plan", "channels":[{**CHANNEL, "rows":[]}]}])
        self.assertIn("수집 전 계획", html)

    def test_untrusted_fields_escaped_and_sensitive_links_suppressed(self):
        payload = "<script>alert(9)</script>"
        unsafe = ["javascript:alert(9)", "https://127.0.0.1/", "https://example.org?access_token=secret",
                  'https://example.org/" onclick="alert(9)']
        rows = [dict(ROW, quote=payload, decision=payload, evidence_url=url) for url in unsafe]
        html = render([{**REPORT, "product":payload, "channels":[{**CHANNEL, "rows":rows, "warnings":[payload]}]}])
        doc = Document(html)
        self.assertNotIn("script", doc.tags)
        self.assertFalse(any(link.startswith("https:") for link in doc.links))
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("access_token", html)
        self.assertIn("Content-Security-Policy", html)
