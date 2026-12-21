"""Regression checks for Korean image brochures."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import src  # noqa: F401
import profile_bootstrap
import web_extract


class ProfileOCRTest(unittest.TestCase):
    def test_fragmented_korean_document_tries_korean_layout_mode(self):
        mixed = "이\n\nHet 계 측 휴 대형 누 수 탐 지 기"
        korean = "하 람 계 측 휴 대형 누 수 탐 지 기"
        with patch.object(web_extract.shutil, "which", return_value="tesseract"), patch.object(
            web_extract.subprocess, "run", side_effect=[
                subprocess.CompletedProcess([], 0, mixed),
                subprocess.CompletedProcess([], 0, korean),
            ],
        ) as run:
            self.assertEqual(web_extract._run_tesseract(b"test", "image/png", document=True), korean)
        self.assertEqual(run.call_args.args[0][-4:], ["-l", "kor", "--psm", "6"])

    def test_image_profile_uses_readable_title_and_leaves_company_for_review(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root)
            brochure = home / "product.png"
            brochure.write_bytes(b"fake image bytes")
            with patch.object(web_extract, "extract_image_text", return_value={
                "status": "ok",
                "text": "이\n=| =\n하 람 계 측 휴 대형 누 수 탐 지 기\n배관을 따라 누수음을 비교할 수 있습니다.",
            }) as extract:
                analysis = profile_bootstrap.bootstrap_profile(brochures=[str(brochure)], home=home)
        self.assertEqual(analysis["extracted"]["product"], "하 람 계 측 휴 대형 누 수 탐 지 기")
        self.assertEqual(analysis["config"]["sender_company"], "")
        self.assertEqual(analysis["extracted"]["proof_points"], "")
        self.assertIn("원본과 비교", analysis["sources"][0]["warning"])
        self.assertIn("원본과 비교", analysis["insights_markdown"])
        self.assertEqual(extract.call_args.kwargs["home"], home)

    def test_unreadable_image_text_has_a_recovery_message(self):
        with tempfile.TemporaryDirectory() as root:
            brochure = Path(root, "product.png")
            brochure.write_bytes(b"fake image bytes")
            with patch.object(web_extract, "extract_image_text", return_value={
                "status": "ok", "text": "이\n=| =\n|",
            }):
                result = profile_bootstrap.read_brochure(brochure, home=root)
        self.assertEqual(result.status, "ocr_unreadable")
        self.assertIn("텍스트나 PDF", result.error)
