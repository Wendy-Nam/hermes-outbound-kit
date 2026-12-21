"""Tests for public document links and locally saved source documents."""
from email.message import Message
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from src.core import public_documents


class PublicDocumentTests(unittest.TestCase):
    def test_local_text_handles_utf8_and_cp949(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "업무계획.txt"
            for encoding in ("utf-8-sig", "cp949"):
                with self.subTest(encoding=encoding):
                    path.write_bytes("업무계획\n\n 노후 장비\t 교체".encode(encoding))
                    self.assertEqual(public_documents.read_document(str(path)), "업무계획 노후 장비 교체")

    def test_local_html_drops_nonvisible_text(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "회의록.html"
            path.write_text(
                "<html><head><title>탐색</title></head><body>"
                "<!-- 내부 주석 --><script>실행문</script><style>서식</style>"
                "<template>템플릿</template><p>노후&nbsp;장비 교체</p></body></html>",
                encoding="utf-8",
            )
            self.assertEqual(public_documents.read_document(str(path)), "노후 장비 교체")

    def test_local_pdf_uses_local_program_or_reports_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "예산서.pdf"
            path.write_bytes(b"%PDF-1.7")
            with patch.object(public_documents.shutil, "which", return_value=None):
                with self.assertRaisesRegex(ValueError, "pdftotext"):
                    public_documents.read_document(str(path))
            with patch.object(public_documents.shutil, "which", return_value="/bin/pdftotext"), \
                 patch.object(public_documents.subprocess, "run") as run:
                run.return_value = subprocess.CompletedProcess([], 0, "확정 예산\n500만 원".encode())
                self.assertEqual(public_documents.read_document(str(path)), "확정 예산 500만 원")
                self.assertEqual(run.call_args.kwargs["input"], b"%PDF-1.7")
                self.assertEqual(run.call_args.kwargs["timeout"], public_documents.PDF_TIMEOUT)

    def test_document_size_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "large.txt"
            path.write_bytes(b"too big")
            with patch.object(public_documents, "MAX_DOCUMENT_BYTES", 6):
                with self.assertRaisesRegex(ValueError, "초과"):
                    public_documents.read_document(str(path))

    def test_rejects_non_government_or_untrusted_urls(self):
        rejected = (
            "http://www.gov.kr/",
            "https://example.com/",
            "https://gov.kr.example.org/",
            "https://go.kr@127.0.0.1/",
            "https://fake@clik.nanet.go.kr/",
            "https://gov.kr:1234/",
            "https://gov.kr\\@example.org/",
            "https://gov.kr/a\r\nb",
            "file:///tmp/private.txt",
        )
        for url in rejected:
            with self.subTest(url=url):
                with self.assertRaisesRegex(ValueError, "HTTPS"):
                    public_documents.validate_public_document_url(url)
        self.assertEqual(
            public_documents.validate_public_document_url("https://CLIK.nanet.go.kr:443/회의#불필요"),
            "https://clik.nanet.go.kr/%ED%9A%8C%EC%9D%98",
        )

    def test_remote_html_reads_once_and_surfaces_redirect(self):
        url = "https://clik.nanet.go.kr/minutes/viewer.do?DOCID=test"
        with patch.object(public_documents.urllib.request, "build_opener") as build_opener:
            opener = build_opener.return_value
            response = io.BytesIO("<p>사업 검토</p>".encode())
            response.headers = Message()
            response.headers["Content-Type"] = "text/html; charset=utf-8"
            opener.open.return_value = response
            self.assertEqual(public_documents.read_document(url), "사업 검토")
            self.assertEqual(opener.open.call_args.args[0].full_url, url)
            redirect_handler = build_opener.call_args.args[1]
            self.assertIsNone(redirect_handler.redirect_request(None, None, 302, "", {}, "https://example.org"))
            opener.open.side_effect = HTTPError(url, 302, "", {}, io.BytesIO())
            with self.assertRaisesRegex(ValueError, "이동"):
                public_documents.read_document(url)


if __name__ == "__main__":
    unittest.main()
