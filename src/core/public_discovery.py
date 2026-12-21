"""Find municipal meeting evidence in the first public CLIK search page."""

from __future__ import annotations

from datetime import date
import html
from http.client import HTTPException
import json
import re
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

SEARCH_URL = "https://clik.nanet.go.kr/potal/search/searchList.do"
VIEW_URL = "https://clik.nanet.go.kr/minutes/viewer.do?collection=minutes&DOCID="
MAX_PAGE_BYTES = 4 * 1024 * 1024
MAX_RESULTS = 10

_RESULT = re.compile(r"\bvar\s+result\s*=\s*eval\(\s*")
_ROW = re.compile(r"""\bvalue\s*=\s*(["'])([^"'<>]*┼[^"'<>]*)\1""")
_DOCUMENT_ID = re.compile(r"CLIK[CR][0-9]+")
_MEETING_DATE = re.compile(r"(20[0-9]{2})\s*년\s*([0-9]{1,2})\s*월\s*([0-9]{1,2})\s*일")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _search_page(keyword: str) -> str:
    query = urlencode({
        "collection": "minutes",
        "searchSelect": "Y",
        "searchType": "C_ALL",
        "sort": "DATE/DESC",
        "query": keyword,
    })
    request = Request(f"{SEARCH_URL}?{query}", headers={"Accept": "text/html"})
    try:
        with build_opener(_NoRedirect()).open(request, timeout=12) as response:
            body = response.read(MAX_PAGE_BYTES + 1)
        if len(body) > MAX_PAGE_BYTES:
            raise ValueError("지방의정포털 검색 페이지가 크기 한도를 넘었습니다.")
        return body.decode("utf-8")
    except (URLError, OSError, UnicodeError, HTTPException) as exc:
        raise ValueError("지방의정포털 검색 페이지를 읽을 수 없습니다.") from exc


def _parse_rows(page: str, limit: int) -> list[dict[str, str]]:
    marker = _RESULT.search(page)
    if not marker:
        raise ValueError("지방의정포털 검색 결과 형식을 확인할 수 없습니다.")
    try:
        groups, _ = json.JSONDecoder().raw_decode(page, marker.end())
        rows = next(group["list"] for group in groups if group["collection"] == "minutes")
        if not isinstance(rows, list):
            raise TypeError
    except (ValueError, KeyError, TypeError, StopIteration) as exc:
        raise ValueError("지방의정포털 검색 결과 형식을 확인할 수 없습니다.") from exc
    candidates = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("row"), str):
            continue
        tag = _ROW.search(row["row"])
        parts = html.unescape(tag[2]).split("┼") if tag else []
        if len(parts) < 6:
            continue
        _, title, council, day, _, key, *_ = (part.strip() for part in parts)
        if not _DOCUMENT_ID.fullmatch(key) or key in seen or not title or not council:
            continue
        try:
            day = date.fromisoformat(day).isoformat()
        except ValueError:
            continue
        seen.add(key)
        candidates.append({"council": council, "title": title, "date": day, "url": VIEW_URL + key})
        if len(candidates) == limit:
            break
    if rows and not candidates:
        raise ValueError("지방의정포털에서 유효한 회의록 링크를 읽을 수 없습니다.")
    return candidates


def _excerpt(body: str, keyword: str, day: str) -> str:
    body = " ".join(body.split())
    date_match = _MEETING_DATE.search(body[:2000])
    try:
        meeting_day = date(*map(int, date_match.groups())).isoformat() if date_match else ""
    except ValueError:
        meeting_day = ""
    if meeting_day != day:
        raise ValueError("검색 목록과 원문의 회의 날짜를 대조할 수 없습니다.")
    hit = re.search(re.escape(keyword), body, re.IGNORECASE)
    if not hit:
        raise ValueError("원문에서 검색어와 일치하는 구절을 찾지 못했습니다.")
    return body[max(0, hit.start() - 70):hit.end() + 90].strip()


def discover(keyword: str, limit: int = 5) -> list[dict[str, str]]:
    """Verify first-page search candidates by opening each linked transcript."""
    from public_documents import read_document

    keyword = " ".join(keyword.split())
    if not 2 <= len(keyword) <= 100:
        raise ValueError("공개 사업 관련 검색어는 2~100자로 입력하세요.")
    if not 1 <= limit <= MAX_RESULTS:
        raise ValueError(f"검색 결과 수는 1~{MAX_RESULTS}건으로 지정하세요.")
    candidates = _parse_rows(_search_page(keyword), limit)
    for row in candidates:
        row["quote"] = row["error"] = ""
        try:
            row["quote"] = _excerpt(read_document(row["url"]), keyword, row["date"])
        except ValueError as exc:
            row["error"] = str(exc)
    return candidates
