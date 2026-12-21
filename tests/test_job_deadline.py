import json
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import src  # noqa: F401
import radar
import workflow


DAY = date(2026, 12, 21)
RETRIEVED = "2026-12-20T15:00:00Z"


def posting(ref, deadline):
    return {
        "ref": ref, "company": f"쇼핑몰 {ref}", "title": "쇼핑몰 고객상담 채용",
        "quote": "게시판 문의 응대", "evidence_url": f"https://jobs.example.com/{ref}",
        "deadline_at": deadline, "status": "review",
    }


class TestJobDeadline(unittest.TestCase):
    def test_review_rejects_expired_and_exports_deadline(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "pending.json"
            path.write_text(json.dumps({
                "review_state": "pending", "excluded": 0,
                "channels": [{"id": "jobs", "rows": [
                    posting(1, "2026-12-20"), posting(2, "2026-12-21"), posting(3, ""),
                ]}],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "종료"):
                radar.reviewed(path, "1,2", today=DAY)
            result = radar.reviewed(path, "3,2", today=DAY)
            self.assertEqual([row["status"] for row in result["channels"][0]["rows"]], [
                "review", "review", "closed",
            ])
            self.assertEqual([row["deadline_at"] for row in result["records"]], [None, "2026-12-21"])

    def test_file_run_rechecks_deadlines_in_korea_and_keeps_undated_imports(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "reviewed.json"
            path.write_text(json.dumps({"records": [
                {"title": "마감된 공고", "url": "https://jobs.example.com/1", "deadline_at": "2026-12-20"},
                {"title": "오늘까지인 공고", "url": "https://jobs.example.com/2", "deadline_at": "2026-12-21"},
                {"title": "마감일이 없는 기존 자료", "url": "https://jobs.example.com/3"},
            ]}), encoding="utf-8")
            result = workflow.acquire("job_signal", "file", {}, str(path), RETRIEVED)
            self.assertEqual(result.status, "ok")
            self.assertEqual(result.metadata["skipped_closed_jobs"], 1)
            self.assertEqual([row["title"] for row in result.records], ["오늘까지인 공고", "마감일이 없는 기존 자료"])
            self.assertEqual(result.records[0]["deadline_at"], "2026-12-21")

            path.write_text("title,url,마감일\n채용,https://jobs.example.com/1,2026.12.20\n", encoding="utf-8")
            path.rename(path.with_suffix(".csv"))
            result = workflow.acquire("job_signal", "file", {}, str(path.with_suffix(".csv")), RETRIEVED)
            self.assertEqual(result.status, "empty")
            self.assertEqual(result.metadata["skipped_closed_jobs"], 1)

    def test_file_run_recovers_deadline_from_older_review_evidence(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "reviewed.json"
            path.write_text(json.dumps({
                "review_state": "reviewed",
                "records": [{"title": "마감된 공고", "url": "https://jobs.example.com/1"}],
                "channels": [{"id": "jobs", "rows": [posting(1, "2026-12-20")]}],
            }), encoding="utf-8")
            result = workflow.acquire("job_signal", "file", {}, str(path), RETRIEVED)
            self.assertEqual(result.status, "empty")
            self.assertEqual(result.metadata["skipped_closed_jobs"], 1)
