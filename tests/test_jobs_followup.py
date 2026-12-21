from __future__ import annotations

import unittest
from unittest.mock import patch

import src
from src.core import sources
from sources_ats import collect_jobs_multi
from sources_common import SourceResult
from sources_kr_jobs import _enrich_public_job_detail

NOW = "2026-12-21"


class JobsFollowupTest(unittest.TestCase):
    def test_saramin_search_leaves_bare_deadline_date_unknown(self):
        page = """
        <div class="item_recruit"><input type="checkbox" value="55744722">
          <h2 class="job_tit"><a title="누수 탐사">공고</a></h2>
          <div class="corp_name"><a>탐사 업체</a></div>
          <div class="job_date"><span class="date">~01/02(토)</span></div>
        </div>
        """
        record = sources.normalize_saramin_html(page, "누수 탐사", NOW).records[0]
        self.assertIsNone(record["published_at"])
        self.assertIsNone(record["deadline_at"])

        detail = """
        <dl><dt class="tag start">시작일</dt><dd>2026.12.03(목) 14:00</dd>
        <dt class="tag end">마감일</dt><dd>2027.01.02(토) 23:59</dd></dl>
        """.encode()
        with patch("sources_kr_jobs.fetch_bytes", return_value=("ok", detail, None)):
            _enrich_public_job_detail(record)
        self.assertEqual(record["published_at"], "2026-12-03")
        self.assertEqual(record["deadline_at"], "2027-01-02")
        self.assertEqual(record["date_evidence_url"], "https://m.saramin.co.kr/job-search/view?rec_idx=55744722")

    def test_jobkorea_current_html_card_uses_public_title_and_company(self):
        page = """
        <div class="w-full" data-sentry-component="CardJob">
         <a href="https://www.jobkorea.co.kr/Recruit/GI_Read/50452405"><img src="logo.webp"></a>
         <div class="mb-0.5"><a href="https://www.jobkorea.co.kr/Recruit/GI_Read/50452405?listno=1"
             data-sentry-component="Title"><span>인터넷 쇼핑몰 고객상담(CS·CX) 관리자 채용</span></a></div>
         <span class="mb-5"><a href="https://www.jobkorea.co.kr/Recruit/GI_Read/50452405?listno=1">
           <span class="truncate">프리마켓</span><span></span></a></span>
        </div>
        """
        record = sources.normalize_jobkorea_html(page, "쇼핑몰 고객상담", NOW).records[0]
        self.assertEqual(record["company"], "프리마켓")
        self.assertIn("고객상담", record["title"])
        self.assertEqual(record["url"], "https://www.jobkorea.co.kr/Recruit/GI_Read/50452405")
        self.assertIsNone(record["published_at"])
        detail = '<strong data-sentry-component="PositionCardTitle">고객전화 응대 및 게시판, 메신저 관리</strong>'.encode()
        with patch("sources_kr_jobs.fetch_bytes", return_value=("ok", detail, None)):
            _enrich_public_job_detail(record)
        self.assertIn("메신저 관리", record["description"])
        self.assertEqual(record["detail_evidence_url"], record["url"])

    def test_jumpit_uses_current_public_host_and_separates_deadline(self):
        requested = []

        def fetch_json(url, *args, **kwargs):
            requested.append(url)
            if "/positions?" in url:
                return "ok", {"result": {"positions": [{
                    "id": 87510, "title": "백엔드 엔지니어", "closedAt": "2027-01-18",
                }]}}, None
            return "ok", {"result": {"publishedAt": "2026-12-20"}}, None

        with patch("sources_kr_jobs.fetch_json", side_effect=fetch_json):
            record = sources.collect_jumpit(
                "백엔드", 10, None, NOW, fetch_details=True, delay=0,
            ).records[0]
        self.assertTrue(all(url.startswith("https://jumpit-api.saramin.co.kr/") for url in requested))
        self.assertEqual(len(requested), 2)
        self.assertEqual(record["published_at"], "2026-12-20")
        self.assertEqual(record["deadline_at"], "2027-01-18")

    def test_required_terms_needs_a_match_from_each_group(self):
        response = SourceResult("ok", "jumpit-public-search", [
            {"source_id": "jumpit:10001", "title": "쇼핑몰 고객 상담", "company": "쇼핑가"},
            {"source_id": "jumpit:10002", "title": "쇼핑몰 ACS 개발", "company": "개발가"},
            {"source_id": "jumpit:10003", "title": "CS 고객상담", "company": "상담가"},
            {"source_id": "jumpit:10004", "title": "자사몰 CS 직원", "company": "판매가"},
        ])
        with patch("sources_ats.collect_jumpit", return_value=response):
            result = collect_jobs_multi(
                ["jumpit"], ["쇼핑몰"], NOW,
                required_terms=[["쇼핑몰", "자사몰"], ["고객상담", "cs"]],
            )
        self.assertEqual(result.metadata["excluded_by_required_terms"], 2)
        self.assertEqual([record["company"] for record in result.records], ["쇼핑가", "판매가"])
