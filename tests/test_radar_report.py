"""Report rendering checks for traceability, partial results and untrusted input."""
import unittest
from html.parser import HTMLParser

import src  # noqa: F401
from radar_report import render


class Document(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.urls = []
        self.tags = []
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "a":
            self.urls.append(dict(attrs)["href"])


def results(rows=(), warnings=()):
    return {
        "product": "지역 시설 위탁 운영",
        "customer": "구청·시청",
        "as_of": "2026-12-21",
        "excluded": 2,
        "channels": [{
            "name": "민간위탁 동의안",
            "id": "outsourcing",
            "reason": "운영 재위탁 여부를 확인",
            "terms": ["복지관"],
            "rows": rows,
            "warnings": warnings,
        }],
    }


class RadarReportTest(unittest.TestCase):
    def test_evidence_next_action_and_product_navigation(self):
        link = "https://example.go.kr/view?a=one&b=two#page=3"
        notice = "https://example.go.kr/notices/24"
        first = results([{
            "title": "복지관 재위탁 동의안",
            "company": "예시구청",
            "status": "watch",
            "stage": "본회의 원안가결",
            "quote": "본회의 원안가결 2026-11-01",
            "date": "2026-11-01",
            "next_step": "최신 모집 공고 확인",
            "evidence_url": link,
            "amount_won": 11000000,
            "details": {"notice_url": notice, "area_sqm": 2000},
            "page": 3,
        }])
        second = {**results(), "product": "다른 제품", "mode": "plan"}
        page = render([first, second])
        self.assertEqual(Document(page).urls, ["#product-1", "#product-2", notice, link])
        for phrase in ("원문 3쪽 열기", "운영 재위탁 여부", "본회의 원안가결", "최신 모집 공고 확인",
                       "11,000,000원", "검토에서 걸러진 자료 2건", "검색 계획만 표시"):
            self.assertIn(phrase, page)
        self.assertNotIn("area_sqm", page)

    def test_warnings_and_empty_cases(self):
        page = render([results(warnings=["한 페이지 시간 초과"]), results(), {**results(), "channels": []}])
        self.assertIn("한 페이지 시간 초과", page)
        self.assertIn("위 조회 상태", page)
        self.assertIn("이 채널에서 제품과 맞는 원문 근거를 찾지 못했습니다", page)
        self.assertIn("이 설명에 맞는 채널을 찾지 못했습니다", page)

    def test_untrusted_fields_are_escaped_and_private_links_dropped(self):
        attack = "<script>content</script>"
        item = {"company": attack, "quote": attack, "status": "closed"}
        rows = [{**item, "evidence_url": bad} for bad in
                ["javascript:alert(1)", "https://127.0.0.1/contact", "https://example.com/?api_key=hidden",
                 'https://example.com/" onmouseover="broken']]
        page = render([{**results(rows, [attack]), "product": attack}])
        document = Document(page)
        self.assertNotIn("script", document.tags)
        self.assertEqual(document.urls, [])
        self.assertIn("&lt;script&gt;content&lt;/script&gt;", page)
        self.assertIn("Content-Security-Policy", page)
        self.assertIn("후보 0건 · 근거상 제외 4건", page)


if __name__ == "__main__":
    unittest.main()
