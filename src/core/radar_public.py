"""Public SW demand forecasts and council re-entrustment bills."""
from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import unescape
from html.parser import HTMLParser
from itertools import zip_longest
import json
import re
from urllib.parse import parse_qs, urlencode, urlsplit

FORECAST = "https://data.kosw.or.kr/egovdata/cmm/main/demandForecastList.do"
CLIK_SEARCH = "https://clik.nanet.go.kr/potal/search/searchList.do"
CLIK_BILL = "https://clik.nanet.go.kr/potal/search/searchView.do"
GENERIC = {"사업", "서비스", "지원", "제품", "솔루션", "영업", "공공", "민간", "운영", "관리",
           "연동", "지원사업", "학교", "정부", "기관", "구축"}
SW_TERMS = {"SW", "SaaS", "소프트웨어", "ICT", "AI", "시스템", "정보화", "플랫폼", "데이터",
            "자동화", "ERP", "CRM", "클라우드", "서버", "보안", "민원", "상담", "챗봇"}
OUTSOURCING_TERMS = {"시설", "센터", "재위탁", "민간위탁", "수탁기관", "위탁 운영"}
BILL_TYPE = re.compile(r"(?:재\s*위탁|재\s*계약|민간\s*위탁).*?동의\s*안")
APPROVED = ("원안가결", "수정가결", "가결(원안)", "가결(수정)", "의결(원안)", "의결(수정)")


def _get(url):
    from radar_web import fetch, text

    return text(fetch(url, max_bytes=4 * 1024 * 1024))


def _clean(value):
    return " ".join(value.split())


def _visible(html):
    return _clean(unescape(re.sub(r"<[^>]*>", " ", html)))


def _norm(value):
    return re.sub(r"[^0-9a-z가-힣]", "", value.casefold())


def _matches(text, term):
    if re.fullmatch(r"[a-z0-9]+", term, re.I):
        return re.search(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", text, re.I) is not None
    return bool(_norm(term)) and _norm(term) in _norm(text)


def _terms(terms, context, fallback):
    checked = [_clean(t) for t in terms if isinstance(t, str) and 2 <= len(_clean(t)) <= 50]
    specific = [t for t in checked if t not in GENERIC and t not in context]
    secondary = [t for t in checked if t in context]
    return list(dict.fromkeys(specific + secondary))[:3] or list(fallback)


def _collect_queries(urls):
    def get(url):
        try:
            return url, _get(url)
        except (OSError, ValueError):
            return url, ""

    with ThreadPoolExecutor(max_workers=min(6, len(urls))) as pool:
        return list(pool.map(get, urls))


def _forecast_releases(html, year):
    nav = re.search(r'<nav\b[^>]*class="demand-year-tabs"[^>]*>(.*?)</nav>', html, re.S)
    if nav is None:
        raise ValueError("수요예보에서 연도별 목록을 확인하지 못했습니다.")
    releases = {}
    for href, label in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', nav[1], re.S):
        params = parse_qs(urlsplit(unescape(href)).query)
        release = params.get("releaseId", [""])[0]
        if release.isascii() and release.isdecimal():
            for target in (year+1, year):
                if _visible(label) == f"{target}년":
                    releases[target] = release
    return releases


class _ForecastTable(HTMLParser):
    """Read just the public data table. Header controls carry no row evidence."""

    def __init__(self, page):
        super().__init__()
        self.columns, self.rows = [], []
        self.active = self.header = False
        self.cell = self.row = None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.active = "demand-table" in dict(attrs).get("class", "").split()
        if not self.active:
            return
        if tag == "thead":
            self.header = True
        if tag == "tr":
            self.row = []
        if tag in ("th", "td"):
            self.cell = []

    def handle_data(self, text):
        if self.active and self.cell is not None:
            self.cell.append(text)

    def handle_endtag(self, tag):
        if not self.active:
            return
        if tag == "table":
            self.active = False
        elif tag == "thead":
            self.header = False
        elif tag in ("th", "td") and self.row is not None and self.cell is not None:
            self.row.append(_clean(" ".join(self.cell).replace("↕", "").replace("↑", "").replace("↓", "")))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.header:
                self.columns = self.row
            elif len(self.row) == len(self.columns):
                self.rows.append(dict(zip(self.columns, self.row)))
            self.row = None


def _forecast_rows(page, keyword, year, category, release, as_of):
    table = _ForecastTable(page)
    if "기관명" not in table.columns and "검색 결과가 없습니다" not in page and "검색 결과 0건" not in page:
        raise ValueError("수요예보의 공개 표 형식이 달라졌습니다.")
    output = []
    for row in table.rows:
        name = row.get("기관명", "")
        purchase = category != 4
        title = row.get("품목명(용도)" if purchase else "사업명", "")
        detail = row.get("사업개요", "")
        if not name or not title or title in {"-", "미기재", "해당사항없음"}:
            continue
        if not _matches(title + " " + detail, keyword):
            continue
        fields = ("발주시기", "발주여부", "사업유형", "발주처구분") if not purchase else (
            "구분", "구매처구분", "발주여부")
        facts = [f"{'예보상 ' if label == '발주여부' else ''}{label} {row[label]}"
                 for label in fields if row.get(label)]
        if purchase:
            quarters = [f"{q}분기" for q in range(1, 5) if re.fullmatch(
                r"[1-9][\d,]*", row.get(f"{q}분기금액", ""))]
            if quarters:
                facts.append("구매예산 편성 분기 " + ", ".join(quarters))
        phase = row.get("발주여부", "")
        quarter = re.fullmatch(r"([1-4])분기", row.get("발주시기", ""))
        planned_window_passed = year < as_of.year or (
            year == as_of.year and quarter and int(quarter[1]) < (as_of.month+2)//3
        )
        amount = row.get("구매예산" if purchase else "당해사업금액(자체)", "")
        record = {
            "company": name, "title": title, "date": "", "stage": f"{year}년 공공SW 수요예보",
            "evidence_url": _forecast_url(release, category, title),
            "quote": " · ".join([name, title, *facts])[:330],
            "next_step": "예보의 발주여부는 발표 당시 기준입니다. 현재 입찰 여부는 나라장터와 발주기관의 최신 공고에서 확인하세요.",
            "status": "review" if planned_window_passed or phase not in {"", "미발주"} else "watch",
        }
        if detail and not re.search(r"@|\d{2,4}-\d{3,4}-\d{4}", detail):
            record["details"] = detail[:200]
        if re.fullmatch(r"[1-9](?:\d{0,17}|\d{0,2}(?:,\d{3}){1,5})", amount):
            record["amount_won"] = int(amount.replace(",", ""))
            record["quote"] += f" · {'구매예산' if purchase else '당해사업금액'} {amount}원"
        output.append(record)
    return output


def _forecast_url(release, category, keyword):
    return FORECAST + "?" + urlencode({"releaseId": release, "pageUnit": 20,
                    "sheetIndex": category, "searchKeyword": keyword})


def software(terms: list[str], limit: int, as_of: date) -> tuple[list[dict], list[str]]:
    """Inspect the latest published annual forecasts and only fields relevant to the product."""
    if limit <= 0:
        return [], []
    try:
        releases = _forecast_releases(_get(FORECAST), as_of.year)
    except (ValueError, OSError):
        return [], ["공공SW 수요예보의 공개 연도 목록을 열지 못했습니다."]
    if not releases:
        return [], ["해당 연도의 공공SW 수요예보 공개 목록을 찾지 못했습니다."]
    queries = _terms(terms, SW_TERMS, ("정보화",))
    hw = any(re.search(r"장비|서버|하드웨어|네트워크|스토리지|ICT", t, re.I) for t in queries)
    categories = (2, 4) if hw else (4, 3)
    jobs = [(year, category, term, release, _forecast_url(release, category, term))
            for year, release in releases.items() for term in queries for category in categories]
    pages = dict(_collect_queries([j[-1] for j in jobs]))
    ranked = defaultdict(lambda: defaultdict(list))
    seen, failures = set(), 0
    for year, category, term, release, url in jobs:
        try:
            if not pages[url]:
                raise ValueError
            rows = _forecast_rows(pages[url], term, year, category, release, as_of)
        except ValueError:
            failures += 1
            continue
        for row in rows:
            key = (year, _norm(row["company"]), _norm(row["title"]))
            if re.search(r"@|\d{2,4}-\d{3,4}-\d{4}", row["quote"]):
                continue
            if key not in seen:
                priority = (row["status"] != "watch", year == as_of.year)
                ranked[priority][term].append(row)
                seen.add(key)
    # Share slots among terms within each priority instead of exhausting the first term.
    records = []
    for priority in sorted(ranked):
        for batch in zip_longest(*(ranked[priority][term] for term in queries)):
            records.extend(row for row in batch if row is not None)
    warnings = [f"공공SW 수요예보 검색 {failures}건이 열람 또는 표 확인에 실패했습니다."] if failures else []
    return records[:limit], warnings


def _bill_candidates(html):
    marker = re.search(r"\bvar\s+result\s*=\s*eval\(\s*", html)
    if not marker:
        raise ValueError("지방의정포털 검색 결과 형식을 확인할 수 없습니다.")
    try:
        groups, _ = json.JSONDecoder().raw_decode(html, marker.end())
        rows = next(g["list"] for g in groups if g["collection"] == "bill")
        if not isinstance(rows, list):
            raise TypeError
    except (StopIteration, ValueError, KeyError, TypeError) as exc:
        raise ValueError("지방의정포털 의안 목록을 읽지 못했습니다.") from exc
    for row in rows[:10]:
        cell = re.search(r'value="([^"<>]*┼[^"<>]*)"', row.get("row", ""))
        if not cell:
            continue
        parts = unescape(cell[1]).split("┼")
        if len(parts) >= 7 and parts[6] == "bill" and re.fullmatch(r"CLIK[CR]\d+", parts[5]):
            yield parts[5], _clean(parts[1])


def _bill_cell(page, label):
    match = re.search(r"<th\b[^>]*>\s*" + label + r"\s*</th>\s*<td\b[^>]*>(.*?)</td>", page, re.S)
    return _visible(match[1]) if match else ""


def _bill_record(html, url, candidate, as_of):
    raw_title = re.search(r"""<span\b[^>]*id=["']contentSj["'][^>]*>([^<]+)""", html)
    if not raw_title:
        return None
    title = _visible(raw_title[1])
    if _norm(title) != _norm(candidate):
        return None
    council = _bill_cell(html, "제공기관")
    introduced = _bill_cell(html, "제안일")
    if not council.endswith("의회"):
        return None
    try:
        proposal_date = date.fromisoformat(introduced)
    except ValueError:
        return None
    if not 0 <= (as_of-proposal_date).days <= 3 * 366:
        return None
    plenary = re.search(r'<table\b[^>]*summary="본회의정보"[^>]*>(.*?)</table>', html, re.S)
    cells = [_visible(cell) for cell in re.findall(r"<td\b[^>]*>(.*?)</td>", plenary[1], re.S)] if plenary else []
    result = cells[-1] if len(cells) == 5 else ""
    vote = cells[-2] if len(cells) == 5 else ""
    try:
        vote_date = date.fromisoformat(vote)
    except ValueError:
        vote_date = None
    if vote_date and not proposal_date <= vote_date <= as_of:
        return None
    if any(term in result for term in ("부결", "폐기", "철회")):
        return None
    accepted = bool(vote_date and result in APPROVED)
    quote = f"{title} · 제공기관 {council} · 제안일 {introduced}"
    if accepted:
        quote += f" · 본회의 {vote} {result}"
    return {"company": council.removesuffix("의회"), "title": title, "evidence_url": url,
            "quote": quote, "date": vote if accepted else introduced,
            "stage": "민간위탁 동의안 본회의 가결" if accepted else "민간위탁 동의안 제안",
            "status": "watch",
            "next_step": "사업 담당 부서의 최신 운영기관 선정 결과·위탁기간·차기 공개모집을 확인합니다.",
            "details": "의안정보에서 본회의 가결을 확인했습니다." if accepted else "제안 단계. 본회의 의결 상태를 확인합니다."}


def outsourcing(terms: list[str], limit: int, as_of: date) -> tuple[list[dict], list[str]]:
    """Use CLIK search only for discovery, then verify each bill detail."""
    if limit <= 0:
        return [], []
    queries = _terms(terms, OUTSOURCING_TERMS, ("복지관", "체육센터"))
    searches = [CLIK_SEARCH + "?" + urlencode({"collection": "bill", "searchSelect": "Y",
                "searchType": "C_ALL", "sort": "DATE/DESC", "query": f"{term} 재위탁 동의안"})
                for term in queries]
    found, failures = {}, 0
    for (url, page), term in zip(_collect_queries(searches), queries):
        try:
            for key, title in _bill_candidates(page):
                if BILL_TYPE.search(title) and _matches(title, term):
                    found[key] = title
        except ValueError:
            failures += 1
    if not found:
        return [], ([f"지방의정포털 의안 검색 {failures}건을 읽지 못했습니다."] if failures else [])
    urls = {CLIK_BILL+"?"+urlencode({"DOCID": key, "collection": "bill", "hanjaFlag": ""}): title
            for key, title in list(found.items())[: max(4, min(15, limit * 3))]}
    records, seen = [], set()
    for url, html in _collect_queries(list(urls)):
        if not html:
            failures += 1
            continue
        hit = _bill_record(html, url, urls[url], as_of)
        if hit:
            key = (_norm(hit["title"]), _norm(hit["company"]))
            if key not in seen:
                seen.add(key)
                records.append(hit)
    records.sort(key=lambda r: r["date"], reverse=True)
    warnings = [f"지방의정포털 의안 검색·열람 {failures}건을 확인하지 못했습니다."] if failures else []
    return records[:limit], warnings
