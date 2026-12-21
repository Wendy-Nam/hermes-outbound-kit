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


def _header_date(header: str) -> str:
    date_match = _MEETING_DATE.search(header)
    try:
        meeting_day = date(*map(int, date_match.groups())).isoformat() if date_match else ""
    except ValueError:
        meeting_day = ""
    return meeting_day


def _excerpt(body: str, keyword: str, day: str) -> str:
    body = " ".join(body.split())
    if _header_date(body[:2000]) != day:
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


def _council_name(agency: str) -> str:
    name = re.sub(r"\s+", "", agency)
    name = re.sub(r"(?<=[시도군구])청$", "", name)
    return name if name.endswith("의회") else name + "의회"


def _matches_council(listed: str, council: str) -> bool:
    words = listed.split()
    return any("".join(words[start:]) == council for start in range(len(words)))


_FISCAL_REFERENCE = re.compile(
    r"(?<![0-9])(20[0-9]{2})\s*년(?:도)?[^0-9。.!?]{0,65}?"
    r"(?:추가경정예산|추경예산|본예산|당초예산|세입예산|세출예산|예산안)"
)


def _project_quotes(
    body: str, project: str, keyword: str, fiscal_year: int, *, require_fiscal: bool = False,
) -> list[str]:
    words = re.compile(r"\s*".join(map(re.escape, re.sub(r"\s+", "", project))), re.IGNORECASE)
    excerpts = []
    for match in words.finditer(body):
        references = list(_FISCAL_REFERENCE.finditer(body[max(0, match.start() - 1800):match.start()]))
        if (references and int(references[-1][1]) != fiscal_year) or (require_fiscal and not references):
            continue
        excerpt = body[max(0, match.start() - 70):match.end() + 70].strip()
        if excerpt not in excerpts:
            excerpts.append(excerpt)
    if keyword:
        excerpts.sort(key=lambda excerpt: keyword.casefold() in excerpt.casefold(), reverse=True)
    return excerpts[:3]


def find_minutes(agency: str, project: str, year: int, keyword: str = "") -> dict:
    """Look for the public project in its council’s meetings for the target budget year."""
    from public_documents import read_document

    agency, project, keyword = (" ".join(text.split()) for text in (agency, project, keyword))
    if not agency or len(agency) > 100 or not 2 <= len(project) <= 100 or len(keyword) > 100:
        raise ValueError("기관명과 사업명은 100자 이내로 입력하고, 사업명은 2자 이상 입력하세요.")
    if not isinstance(year, int) or not 2000 <= year <= 2099:
        raise ValueError("회의 연도를 2000~2099년 사이로 입력하세요.")

    council = _council_name(agency)
    queries = [f"{agency} {keyword}"] if keyword else []
    queries.extend((f"{agency} {project}", project))
    short_project = re.sub(r"^(?:상수도관|상수관)\s+", "", project)
    if short_project != project:
        queries.append(short_project)
    checked = set()
    failed_searches = failed_reads = read_count = 0
    older_rows = {}

    def read_match(row, prior_year=False):
        nonlocal read_count, failed_reads
        try:
            body = " ".join(read_document(row["url"]).split())
        except ValueError:
            failed_reads += 1
            return None
        header = body[:2000]
        header_day = _MEETING_DATE.search(header)
        if (
            not header_day
            or _header_date(header) != row["date"]
            or not re.search(r"(?:(?<!\w)|제[0-9]+회\s*)" + re.escape(council) + r"(?!\w)", header[:header_day.start()])
        ):
            failed_reads += 1
            return None
        read_count += 1
        quotes = _project_quotes(body[header_day.end():], project, keyword, year, require_fiscal=prior_year)
        if not quotes:
            return None
        note = "회의록에서 같은 기관·사업명을 확인했습니다."
        if prior_year:
            note += f" 전년도 회의에서 {year}년도 예산을 다룬 발언입니다."
        return {"status": "발언 확인", "source": row["url"], "quotes": quotes,
                "note": note, "date": row["date"]}

    for query in dict.fromkeys(queries):
        try:
            rows = _parse_rows(_search_page(query), MAX_RESULTS)
        except ValueError:
            failed_searches += 1
            continue

        for row in rows:
            if (
                row["url"] in checked
                or not row["date"].startswith((f"{year}-", f"{year - 1}-"))
                or not _matches_council(row["council"], council)
            ):
                continue
            checked.add(row["url"])
            if row["date"].startswith(f"{year - 1}-"):
                older_rows[row["url"]] = row
                continue
            match = read_match(row)
            if match:
                return match
    for row in older_rows.values():
        match = read_match(row, prior_year=True)
        if match:
            return match

    failed = failed_searches == len(set(queries)) or (failed_reads > 0 and read_count == 0)
    note = "지방의정포털 검색 결과 또는 회의록 원문을 확인할 수 없었습니다." if failed else (
        "첫 검색 페이지 범위에서 같은 기관·연도·사업명의 발언을 확인하지 못했습니다."
    )
    if not failed and (failed_searches or failed_reads):
        note += " 검색 결과나 원문 일부는 읽을 수 없었습니다."
    return {"status": "열람 실패" if failed else "미확인", "source": "", "quotes": [], "note": note, "date": ""}
