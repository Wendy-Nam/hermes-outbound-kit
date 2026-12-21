"""Read an explicitly selected public document or local copy."""
from __future__ import annotations

import http.client
from pathlib import Path
import re
import shutil
import stat
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

from src.core.sources_common import _NoRedirect
from src.core.web_extract import _strip_visible_text, looks_like_js_shell

MAX_DOCUMENT_BYTES = 16 * 1024 * 1024
HTTP_TIMEOUT = 12
PDF_TIMEOUT = 20
LOCAL_TYPES = {".txt", ".md", ".htm", ".html", ".pdf"}
HTML_TYPES = {"text/html", "application/xhtml+xml"}
BODY_EXCLUDED = re.compile(r"<!--.*?-->|<(head|template)\b[^>]*>.*?</\1\s*>", re.I | re.S)
HTML_START = re.compile(rb"<(?:!doctype\s+html\b|html\b|head\b|body\b)", re.I)


def validate_public_document_url(source: str) -> str:
    """Accept official Korean government HTTPS URLs on the default port."""
    invalid = "공공 문서는 주소가 go.kr로 끝나는 HTTPS 원문만 읽을 수 있습니다."
    if "\\" in source or any(ord(char) < 32 or ord(char) == 127 for char in source):
        raise ValueError(invalid)
    try:
        parsed = urllib.parse.urlsplit(source)
        host = parsed.hostname or ""
        valid_port = parsed.port in (None, 443)
    except ValueError:
        raise ValueError(invalid) from None
    if (
        parsed.scheme != "https"
        or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+go\.kr", host)
        or parsed.username is not None
        or parsed.password is not None
        or any(re.sub("[^a-z]", "", key.lower()) in {
            "servicekey", "token", "apikey", "accesstoken", "password", "signature",
        } for key, _ in urllib.parse.parse_qsl(parsed.query))
        or not valid_port
    ):
        raise ValueError(invalid)
    path = urllib.parse.quote(parsed.path or "/", safe="/%:@!$&'()*+,;=-._~")
    query = urllib.parse.quote(parsed.query, safe="/?%:@!$&'()*+,;=-._~")
    return urllib.parse.urlunsplit(("https", host, path, query, ""))


def _download(source: str) -> tuple[bytes, str, str | None]:
    url = validate_public_document_url(source)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "text/html, application/pdf, text/plain, application/xhtml+xml",
            "Accept-Encoding": "identity",
            "User-Agent": "Hermes-Outbound-Kit/Public-Documents",
        },
    )
    deadline = time.monotonic() + HTTP_TIMEOUT
    try:
        with opener.open(request, timeout=HTTP_TIMEOUT) as response:
            if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("웹사이트의 압축 응답을 읽을 수 없습니다. 다운로드한 원문을 지정하세요.")
            payload = bytearray()
            while time.monotonic() < deadline:
                chunk = response.read1(min(65536, MAX_DOCUMENT_BYTES + 1 - len(payload)))
                if not chunk:
                    return bytes(payload), response.headers.get_content_type(), response.headers.get_content_charset()
                payload.extend(chunk)
                if len(payload) > MAX_DOCUMENT_BYTES:
                    raise ValueError("문서가 16MB를 초과합니다.")
            raise ValueError("문서 다운로드 시간이 초과되었습니다. 다운로드한 원문을 지정하세요.")
    except urllib.error.HTTPError as exc:
        with exc:
            if 300 <= exc.code < 400:
                raise ValueError("주소가 이동되었습니다. 브라우저에서 최종 공식 원문 주소를 확인하세요.") from None
            raise ValueError(f"공개 원문을 열 수 없습니다(HTTP {exc.code}).") from None
    except (OSError, http.client.HTTPException):
        raise ValueError("공개 원문에 연결하지 못했습니다. 주소와 연결을 확인하세요.") from None


def _read_local(source: str) -> tuple[bytes, str]:
    path = Path(source).expanduser()
    suffix = path.suffix.lower()
    if suffix not in LOCAL_TYPES:
        raise ValueError("로컬 문서는 txt, md, html, pdf 형식을 지원합니다.")
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError("일반 문서 파일을 지정하세요.")
        with path.open("rb") as handle:
            data = handle.read(MAX_DOCUMENT_BYTES + 1)
    except OSError:
        raise ValueError("로컬 문서를 열 수 없습니다. 파일 경로를 확인하세요.") from None
    if len(data) > MAX_DOCUMENT_BYTES:
        raise ValueError("문서가 16MB를 초과합니다.")
    kind = "application/pdf" if suffix == ".pdf" else "text/html" if suffix in {".htm", ".html"} else "text/plain"
    return data, kind


def _decode(data: bytes, charset: str | None) -> str:
    fallback = ("utf-8-sig", "cp949")
    encodings = (charset, *fallback) if charset else fallback
    for encoding in encodings:
        try:
            return data.decode(encoding).lstrip("\ufeff")
        except (UnicodeError, LookupError):
            continue
    raise ValueError("문자 인코딩을 읽을 수 없습니다. UTF-8 텍스트로 저장해 주세요.")


def _extract_pdf(data: bytes) -> str:
    executable = shutil.which("pdftotext")
    if executable is None:
        raise ValueError("PDF 텍스트 추출에는 pdftotext가 필요합니다. TXT 원문을 지정할 수 있습니다.")
    try:
        result = subprocess.run(
            [executable, "-enc", "UTF-8", "-layout", "-", "-"],
            input=data,
            capture_output=True,
            check=True,
            timeout=PDF_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        raise ValueError("PDF 텍스트를 추출할 수 없습니다. 다운로드한 PDF나 TXT 원문을 확인하세요.") from None
    if len(result.stdout) > MAX_DOCUMENT_BYTES:
        raise ValueError("PDF에서 추출한 텍스트가 16MB를 초과합니다.")
    return _decode(result.stdout, None)


def read_document(source: str) -> str:
    """Return whitespace-normalized text from the selected original."""
    source = source.strip()
    if "://" in source or source.lower().startswith(("http:", "https:", "file:")):
        data, kind, charset = _download(source)
    else:
        data, kind = _read_local(source)
        charset = None
    if data.startswith(b"%PDF-") or kind == "application/pdf":
        text = _extract_pdf(data)
    elif kind in HTML_TYPES or HTML_START.search(data[:1024]):
        raw = BODY_EXCLUDED.sub(" ", _decode(data, charset))
        text = _strip_visible_text(raw)
        if looks_like_js_shell(raw, text):
            raise ValueError("페이지에서 원문 텍스트를 찾지 못했습니다. 다운로드한 원문을 지정하세요.")
    elif kind == "text/plain":
        text = _decode(data, charset)
    else:
        raise ValueError("지원하지 않는 웹 문서 형식입니다. HTML, PDF, TXT 원문을 지정하세요.")
    text = " ".join(text.split())
    if not text:
        raise ValueError("문서에 추출할 텍스트가 없습니다. 스캔한 PDF는 OCR 후 TXT로 지정하세요.")
    return text
