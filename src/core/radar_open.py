"""Look up public business and procurement notices for the planner's product terms."""
from __future__ import annotations

import io
import re
import zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from html import unescape
from urllib.parse import urlencode, urlsplit

import radar_web as web
from public_documents import _decode, _download, validate_public_document_url

HEADING = re.compile(r"<(h[1-5]|dt|th)\b[^>]*>(.*?)</\1\s*>", re.I | re.S)
NO_BODY = re.compile(r"<!--.*?-->|<(script|style|nav|footer|template)\b[^>]*>.*?</\1\s*>", re.I | re.S)
EVENT = re.compile(r"사전\s*규격|발주\s*계획|입찰|견적\s*제출|용역.*공고|사업\s*수행\s*능력\s*평가|"
                   r"지원\s*사업|시범\s*사업|사업\s*공고|공개\s*모집|사업\s*계획", re.I)
EXCLUDE = re.compile(r"채용|인사발령|합격자|입찰\s*결과|낙찰\s*결과|선정\s*결과|개찰\s*결과|"
                     r"모집\s*결과|취소\s*공고|공고\s*취소|완료\s*보고|접수\s*마감되었습니다")
DAY_PATTERN = r"(20\d{2})\s*(?:[.\-/]|년)\s*(\d{1,2})\s*(?:[.\-/]|월)\s*(\d{1,2})"
POSTED = re.compile(r"(?:등록일(?:시|자)?|작성일(?:시|자)?|게시일(?:시|자)?|공고일(?:시|자)?)"
                    r"\s*[:：]?\s*" + DAY_PATTERN)
WINDOW_LABEL = re.compile(r"((?:공고|접수|신청|제출|공모|모집)\s*기간|"
                          r"(?:공고|입찰|접수|제출)?\s*마감\s*일(?:시|자)?|접수\s*마감)\s*[:：]?\s*")
MONTH_DAY = r"(\d{1,2})\s*[.\-/월]\s*(\d{1,2})"
DATE_SUFFIX = r"(?:[.일])?\s*(?:\([월화수목금토일](?:요일)?\))?\s*(?:\d{1,2}:\d{2})?\s*"
WINDOW_DATE = re.compile(DAY_PATTERN + DATE_SUFFIX +
                         r"(?:(?:[~∼～〜–—]|-\s|부터\s*)\s*(?:(20\d{2})\s*[.\-/년]\s*)?" +
                         MONTH_DAY + DATE_SUFFIX + r"|(까지|이전))?")
HWPX_LINK = re.compile(r"goDownLoad\('([^'/\\]+\.hwpx)','([^'/\\]+\.hwpx)',"
                       r"'(/ntishome/file/upload/ofr/ofr/\d{8})'\)", re.I)
HWPX_FORM = re.compile(r'<form\b[^>]*action="(https://[^"/]+/emwp/jsp/ofr/FileDown(?:New)?\.jsp)"', re.I)
TABLE_DEADLINE = re.compile(r"입찰\s*마감일시\s+개찰일시\s+개찰장소\s+" +
                            DAY_PATTERN + r"\.?\s+\d{1,2}:\d{2}\s+" + DAY_PATTERN)
CONTACT = re.compile(r"@|(?:\+82[- ]?)?(?:0\d{1,2}|15\d\d|16\d\d)[- .]\d{3,4}[- .]\d{4}")


def plain(text):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", text)).split())


def norm(text):
    return re.sub(r"\s+", "", text).casefold()


def _as_date(groups):
    try:
        return date(*map(int, groups))
    except ValueError:
        return None


def _expired(content, as_of):
    for label in WINDOW_LABEL.finditer(content):
        window = WINDOW_DATE.match(content, label.end())
        if not window:
            continue
        start_year, start_month, start_day, end_year, end_month, end_day, until = window.groups()
        if end_month:
            if not end_year:
                end_year = int(start_year) + (int(end_month) < int(start_month))
            end = _as_date((end_year, end_month, end_day))
        elif until or "마감" in label[1]:
            end = _as_date((start_year, start_month, start_day))
        else:
            continue
        if end and end < as_of:
            return True
    return False


def _publisher(html, url):
    label = re.search(r'<meta\b[^>]*property=["\']og:site_name["\'][^>]*content=["\']([^"\']+)', html, re.I)
    if label:
        name = plain(label[1])
        if 1 < len(name) < 51 and not CONTACT.search(name):
            return name
    title = re.search(r"<title\b[^>]*>(.*?)</title>", html, re.I | re.S)
    if title:
        for part in re.split("[|>]", unescape(title[1])):
            if re.fullmatch(r"[가-힣 ]{2,35}(?:시청|구청|군청|특별시|광역시|사업본부|사업소|정부|위원회|공단)", part.strip()):
                return part.strip()
    return urlsplit(url).hostname.removeprefix("www.")


def _linked_cutoff(page, notice_url):
    form = HWPX_FORM.search(page)
    files = [m for m in HWPX_LINK.finditer(page) if "공고" in m[1] or "입찰" in m[1]]
    if not form or not files:
        return None
    # Use only the posted filename parameters on the publisher's approved government domain.
    host = urlsplit(notice_url).hostname
    authority = ".".join(host.split(".")[-3:])
    file_host = urlsplit(form[1]).hostname
    if file_host != authority and not file_host.endswith("." + authority):
        return None
    attachment = validate_public_document_url(form[1] + "?" + urlencode(
        dict(zip(("user_file_nm", "sys_file_nm", "file_path"), files[0].groups()))))
    try:
        payload, _, _ = _download(attachment)
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            section = archive.getinfo("Contents/section0.xml")
            if section.file_size > 1024 * 1024:
                return None
            content = " ".join(" ".join(ET.fromstring(archive.read(section)).itertext()).split())
    except (ValueError, OSError, KeyError, zipfile.BadZipFile, ET.ParseError):
        return None
    table = TABLE_DEADLINE.search(content)
    return _as_date(table.groups()[3:]) if table else None


def _read_notice(url, data, terms, as_of):
    html = NO_BODY.sub(" ", data)
    for heading in HEADING.finditer(html):
        # Heading links act as navigation on listing pages, not the detail's heading.
        if re.search(r"<a\b", heading[2], re.I):
            continue
        title = re.split(r"\s+[|>]\s+", plain(heading[2]), maxsplit=1)[0]
        if len(title) < 6 or len(title) > 240 or CONTACT.search(title) or EXCLUDE.search(title):
            continue
        if not EVENT.search(title) or not any(norm(t) in norm(title) for t in terms):
            continue
        # Dates and closures are read from the same page section as the named event.
        section = plain(html[heading.end():heading.end()+23000])[:6400]
        posted = POSTED.search(section[:850])
        if not posted:
            continue
        day = _as_date(posted.groups())
        if not day or not as_of - timedelta(days=100) <= day <= as_of:
            continue
        if _expired(section, as_of) or re.search(r"모집(?:이|을)?\s*종료|접수\s*마감되었습니다|사업(?:이|을)?\s*취소되었습니다", section):
            continue
        return {
            "company": _publisher(data, url), "title": title, "date": day.isoformat(),
            "stage": "공식 사업·발주 공고", "status": "review", "evidence_url": url,
            "quote": f"{title} · 게시일 {day.isoformat()}",
            "next_step": "공식 게시처에서 접수 기한과 정정 여부, 실제 구매 주체 및 공급 자격을 확인하세요.",
        }
    return None


def collect(terms: list[str], limit: int, as_of: date) -> tuple[list[dict], list[str]]:
    """Search general official notices and only return matches opened on their original domain."""
    terms = list(dict.fromkeys(t.strip() for t in terms if isinstance(t, str) and
                              re.fullmatch(r"[가-힣A-Za-z0-9][가-힣A-Za-z0-9 ·-]{1,34}", t.strip())))[:3]
    if not terms or limit <= 0:
        return [], []
    queries = [(f'"{term}" {context} {as_of.year} site:go.kr', term) for term in terms
               for context in ("입찰 공고", "사업계획 공고", "시범사업 지원사업 공고")]

    def search(job):
        query, term = job
        try:
            return [(url, title) for url, title in web.search(query, 36) if norm(term) in norm(title)]
        except (OSError, ValueError):
            return None

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(search, queries))
    warnings = []
    failures = sum(result is None for result in results)
    if failures:
        warnings.append(f"공식 공개자료 검색 {failures}건에 실패했습니다.")
    links = {}
    for result in results:
        for url, label in result or []:
            try:
                url = validate_public_document_url(url)
            except ValueError:
                continue
            if EVENT.search(label) and not re.search(r"download|filedown|\.(?:zip|hwp[x]?|pdf)$", urlsplit(url).path, re.I):
                links.setdefault(url, None)

    def read(url):
        try:
            data, mime, encoding = _download(url)
            if mime != "text/html":
                return None
            page = _decode(data, encoding)
            record = _read_notice(url, page, terms, as_of)
            if record:
                cutoff = _linked_cutoff(page, url)
                if cutoff and cutoff < as_of:
                    return None
                if cutoff:
                    record["details"] = f"공고 첨부의 입찰 마감일 {cutoff.isoformat()}."
            return record
        except (OSError, ValueError):
            return False

    with ThreadPoolExecutor(max_workers=5) as pool:
        checked = list(pool.map(read, list(links)[:20]))
    if checked.count(False):
        warnings.append(f"공식 게시 원문 {checked.count(False)}건을 열지 못했습니다.")
    records = {}
    for row in sorted(filter(None, checked), key=lambda row: row["date"], reverse=True):
        records.setdefault((row["company"], norm(row["title"])), row)
    return list(records.values())[:limit], warnings
