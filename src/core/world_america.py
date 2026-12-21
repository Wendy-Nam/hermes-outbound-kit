"""Read public Canadian import and U.S. environmental facility evidence."""
from __future__ import annotations

import http.cookiejar
import json
import re
from datetime import date
from html import unescape
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, HTTPCookieProcessor, ProxyHandler, Request, build_opener

from radar_web import fetch, text

CID = "https://ised-isde.canada.ca/app/ixb/cid-bdic"
ECHO = "https://echogeo.epa.gov/arcgis/rest/services/ECHO/Facilities/MapServer/0/query"
FIELDS = ("REGISTRY_ID", "FAC_NAME", "FAC_CITY", "FAC_STATE", "FAC_ACTIVE_FLAG",
          "FAC_MAJOR_FLAG", "CWA_NAICS", "NPDES_IDS")
CID_PAGE = "/productReport.html"
CONTACT = re.compile(r"@|https?://|\b(?:\+?1[-. ]?)?\d{3}[-. ]\d{3}[-. ]\d{4}\b", re.I)
ORG_HINT = re.compile(
    r"\b(?:limited|ltd|inc|incorporated|corporation|corp|llc|llp|company|co|gp|lp|"
    r"canada|university|universit[eé]|city|town|municipality|technologies|systems|"
    r"solutions|centre|foundation|water|services|enterprises|industries|manufacturing)\b",
    re.I,
)
INDIVIDUAL = re.compile(r"\b(?:residence|residential|single[- ]family|private home|SRSTP)\b|\bd/b/a\b", re.I)
PROVINCES = {
    "alberta", "british columbia", "manitoba", "new brunswick", "newfoundland and labrador",
    "northwest territories", "nova scotia", "nunavut", "ontario", "prince edward island",
    "quebec", "québec", "saskatchewan", "yukon",
}


def _plain(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", html)).split())


def _terms(terms):
    return list(dict.fromkeys(
        " ".join(term.split()) for term in terms
        if isinstance(term, str) and re.fullmatch(r"[\w .,&()-]{3,95}", " ".join(term.split()))
        and not CONTACT.search(term)
    ))[:3]


def _report_codes(body):
    return list(dict.fromkeys(re.findall(r'productReport\.html\?hsCode=([0-9]{6})(?![0-9])', body)))


class _CIDRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(CID + "/"):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _find_codes(terms):
    direct = []
    for term in terms:
        match = re.fullmatch(r"(?:HS6?\s*[- ]?\s*)?([0-9]{6})", term, re.I)
        if match:
            direct.append(match[1])
    if direct:
        return list(dict.fromkeys(direct))

    # Submit the public search form with its own cookie and CSRF token.
    opener = build_opener(ProxyHandler({}), _CIDRedirect(), HTTPCookieProcessor(http.cookiejar.CookieJar()))
    headers = {"User-Agent": "Hermes-Outbound-Kit/Public-Documents", "Accept-Encoding": "identity"}

    def request(path, form=None):
        req = Request(CID + path, headers=headers,
                      data=urlencode(form).encode("ascii") if form else None)
        with opener.open(req, timeout=12) as res:
            payload = res.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ValueError("CID response too large")
        return text(payload)

    page = request("/searchProduct.html?lang=eng")
    token = re.search(r'name="_csrf"\s+value="([A-Za-z0-9_-]+)"', page)
    if not token:
        raise ValueError("CID search form is unavailable")

    def submit(term):
        return _report_codes(request(CID_PAGE, {"keywords": term, "_csrf": token[1], "search": ""}))

    for term in terms:
        codes = submit(term)
        if codes:
            return codes[:3]

    # Suggestions use a leading name fragment. Retain descriptive terms that
    # overlap the intended product before submitting a suggested label.
    for term in terms[:2]:
        words = set(re.findall(r"[A-Za-z]{4,}", term.lower()))
        if not words:
            continue
        seeds = re.findall(r"[A-Za-z]{4,}", term)[:3]
        for seed in seeds:
            suggestions = json.loads(request("/searchSuggestions.json?" + urlencode({"keyword": seed})))
            for label in suggestions.get("suggestions", [])[:15]:
                label_words = re.findall(r"[A-Za-z]{4,}", label.lower())
                excludes = {m[1] for m in re.finditer(r"\b(?:other than |o/t )(\w+)", label.lower())}
                if (words & excludes or
                        not all(any(a.startswith(b[:4]) for a in label_words) for b in words)):
                    continue
                codes = submit(label)
                if codes:
                    return codes[:3]
    return []


def _importers(body: str, code: str, as_of: date):
    title = re.search(r"<h1\b[^>]*>(.*?)</h1>", body, re.I | re.S)
    title_text = _plain(title[1]) if title else ""
    label = title_text.removesuffix(" - Canadian Importers Database (CID)")
    if not label.startswith(code + " - "):
        return []
    rows = []
    for table in re.findall(r"<table\b[^>]*>(.*?)</table>", body, re.I | re.S):
        title = re.search(r"<caption\b[^>]*>(.*?)</caption>", table, re.I | re.S)
        year = re.search(r"Major Canadian importers.*\bin (20[0-9]{2})\b",
                         _plain(title[1]) if title else "", re.I)
        if not year or int(year[1]) > as_of.year:
            continue
        for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.I | re.S):
            cells = [_plain(cell) for cell in re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.I | re.S)]
            if len(cells) < 3:
                continue
            company, city, province = cells[:3]
            if (province.casefold() not in PROVINCES or not ORG_HINT.search(company)
                    or CONTACT.search(f"{company} {city} {province}")):
                continue
            rows.append({
                "company": company, "country": "CA", "title": label,
                "stage": "캐나다 정부 주요 수입업체 목록", "status": "review", "role": "context",
                "date": "", "quote": f"{company} · {city}, {province} · {year[1]}년 HS {code} 주요 수입업체",
                "details": f"통계 기준 연도 {year[1]}년. 제품군 전체의 수입 이력입니다.",
                "evidence_url": f"{CID}{CID_PAGE}?hsCode={code}",
                "next_step": "기업 공식 사이트에서 현재 취급 품목과 유통·자가사용 여부를 대조하세요.",
            })
    return rows


def canada(terms: list[str], countries: list[str], limit: int, as_of: date):
    if "CA" not in countries or limit <= 0:
        return [], []
    try:
        codes = _find_codes(_terms(terms))
    except (ValueError, OSError):
        return [], ["캐나다 정부 품목 검색을 완료하지 못했습니다."]
    if not codes:
        return [], ["검색어에 해당하는 HS6를 확인할 수 없습니다. 영문 공식 품목명 또는 HS6가 필요합니다."]
    found = {}
    warnings = []
    for code in codes:
        try:
            rows = _importers(text(fetch(f"{CID}{CID_PAGE}?hsCode={code}", max_bytes=2_000_000)), code, as_of)
            if not rows:
                warnings.append(f"캐나다 수입업체 표에서 HS {code}에 맞는 캐나다 소재 조직을 확인하지 못했습니다.")
            for row in rows:
                found.setdefault((row["company"].casefold(), row["title"]), row)
        except (ValueError, OSError):
            warnings.append(f"캐나다 수입업체 원문을 열지 못했습니다. HS {code}")
    return list(found.values())[:limit], warnings


def _epa_filter(term):
    code = re.fullmatch(r"(?:NAICS\s*)?([0-9]{3,6})", term, re.I)
    if code:
        needle = code[1]
        return f"CWA_NAICS LIKE '%{needle}%'", needle
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9 -]{3,42}", term):
        return f"UPPER(FAC_NAME) LIKE '%{term.upper()}%'", None
    return None


def _epa_rows(payload, term, code):
    if "error" in payload or not isinstance(payload.get("features"), list):
        raise ValueError("EPA query failed")
    for feature in payload["features"]:
        attrs = feature.get("attributes", {})
        company = attrs.get("FAC_NAME") or ""
        location = " · ".join(s for s in (attrs.get("FAC_CITY"), attrs.get("FAC_STATE")) if s)
        registry = attrs.get("REGISTRY_ID") or ""
        naics = re.findall(r"\b[0-9]{6}\b", attrs.get("CWA_NAICS") or "")
        if (not company or INDIVIDUAL.search(company) or CONTACT.search(company + " " + location)
                or not re.fullmatch(r"\d{12}", registry)
                or attrs.get("FAC_ACTIVE_FLAG") != "Y" or attrs.get("FAC_MAJOR_FLAG") != "Y"
                or not attrs.get("NPDES_IDS")):
            continue
        if code and not any(n.startswith(code) for n in naics):
            continue
        if not code and term.casefold() not in company.casefold():
            continue
        identifiers = " · ".join(re.findall(r"\b[A-Z]{2}[A-Z0-9]{7}\b", attrs["NPDES_IDS"])[:3])
        codes = ", ".join(naics[:6])
        yield {
            "company": company, "country": "US", "title": "U.S. EPA ECHO · NPDES 등록 시설",
            "stage": "환경 규제 시설 등록", "status": "review", "role": "context",
            "date": "", "quote": " · ".join(s for s in (company, location, identifiers, f"NAICS {codes}" if codes else "") if s),
            "details": "미국 EPA ECHO의 활성·주요 시설 등록 정보입니다.",
            "evidence_url": f"https://echo.epa.gov/detailed-facility-report?fid={registry}",
            "next_step": "시설 운영기관과 개선 계획을 확인한 뒤 현지 발주·용역 자료를 대조하세요.",
        }


def epa(terms: list[str], countries: list[str], limit: int, as_of: date):
    if "US" not in countries or limit <= 0:
        return [], []
    found = {}
    warnings = []
    usable = [(term, f) for term in _terms(terms) if (f := _epa_filter(term)) is not None]
    if not usable:
        return [], ["미국 EPA는 영문 시설명에 포함된 단어 또는 NAICS 코드가 필요합니다."]
    for term, (where, code) in usable:
        url = ECHO + "?" + urlencode({
            "where": "FAC_ACTIVE_FLAG='Y' AND FAC_MAJOR_FLAG='Y' AND NPDES_FLAG='Y' AND (" + where + ")",
            "outFields": ",".join(FIELDS),
            "returnGeometry": "false",
            "resultRecordCount": min(60, max(10, limit * 4)),
            "f": "json",
        })
        try:
            for row in _epa_rows(json.loads(fetch(url, max_bytes=2_000_000)), term, code):
                found.setdefault(row["evidence_url"], row)
        except (ValueError, OSError):
            warnings.append("미국 EPA ECHO 시설 조회 일부에 실패했습니다.")
    return list(found.values())[:limit], list(dict.fromkeys(warnings))
