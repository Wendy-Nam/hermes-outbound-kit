"""Public European business requests, funded projects, and procurement evidence."""
from __future__ import annotations

import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import json
import re
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, ProxyHandler, build_opener

import radar_web as web
from sources_common import _NoRedirect


EEN = "https://een.ec.europa.eu"
CORDIS = "https://cordis.europa.eu"
TED_SEARCH = "https://api.ted.europa.eu/v3/notices/search"
TED_DETAIL = "https://ted.europa.eu/en/notice/-/detail/"
# TED buyer-country uses ISO alpha-3. EEN and CORDIS render country labels in English.
COUNTRIES = {
    "AT": ("AUT", "Austria"), "BE": ("BEL", "Belgium"), "BG": ("BGR", "Bulgaria"),
    "HR": ("HRV", "Croatia"), "CY": ("CYP", "Cyprus"), "CZ": ("CZE", "Czechia"),
    "DK": ("DNK", "Denmark"), "EE": ("EST", "Estonia"), "FI": ("FIN", "Finland"),
    "FR": ("FRA", "France"), "DE": ("DEU", "Germany"), "GR": ("GRC", "Greece"),
    "HU": ("HUN", "Hungary"), "IE": ("IRL", "Ireland"), "IT": ("ITA", "Italy"),
    "LV": ("LVA", "Latvia"), "LT": ("LTU", "Lithuania"), "LU": ("LUX", "Luxembourg"),
    "MT": ("MLT", "Malta"), "NL": ("NLD", "Netherlands"), "PL": ("POL", "Poland"),
    "PT": ("PRT", "Portugal"), "RO": ("ROU", "Romania"), "SK": ("SVK", "Slovakia"),
    "SI": ("SVN", "Slovenia"), "ES": ("ESP", "Spain"), "SE": ("SWE", "Sweden"),
    "NO": ("NOR", "Norway"), "IS": ("ISL", "Iceland"), "LI": ("LIE", "Liechtenstein"),
    "CH": ("CHE", "Switzerland"), "GB": ("GBR", "United Kingdom"),
    "RS": ("SRB", "Serbia"), "AL": ("ALB", "Albania"), "ME": ("MNE", "Montenegro"),
    "MK": ("MKD", "North Macedonia"), "BA": ("BIH", "Bosnia and Herzegovina"),
    "TR": ("TUR", "Türkiye"), "UA": ("UKR", "Ukraine"), "MD": ("MDA", "Moldova"),
    "CA": ("CAN", "Canada"), "US": ("USA", "United States"), "KR": ("KOR", "South Korea"),
    "JP": ("JPN", "Japan"), "AU": ("AUS", "Australia"), "NZ": ("NZL", "New Zealand"),
    "IL": ("ISR", "Israel"), "SG": ("SGP", "Singapore"), "IN": ("IND", "India"),
}
ALIASES = {label.casefold(): code for code, labels in COUNTRIES.items() for label in labels}
ALIASES.update({"czech republic": "CZ", "turkey": "TR", "united states of america": "US",
                "korea, republic of": "KR", "korea": "KR"})
PRIVATE = re.compile(r"@|https?[:/]|\bwww\.|(?:sk|ghp|xoxb)[_-]|(?:api[ _-]?key|password|bearer)|(?:\d[ -]*){9}", re.I)
EEN_PATH = r"/partnering-opportunities/[a-z0-9]+(?:-[a-z0-9]+)+"
CORDIS_PATH = r"/project/id/[0-9]{4,12}"
TED_DEADLINES = (
    "deadline-receipt-request-date-lot",
    "deadline-receipt-tender-date-lot",
    "deadline-receipt-expressions-date-lot",
)
SOUTH_KOREA = {"all countries", "south korea", "republic of korea", "korea, republic of"}
MOLDING = re.compile(r"\b(?:moulding|molding)\b", re.I)
TED_FIELDS = (
    "publication-number", "notice-type", "title-proc", "description-proc",
    "buyer-name", "buyer-country", "publication-date", *TED_DEADLINES,
    "winner-name", "winner-country", "classification-cpv",
)


def _term_list(terms):
    values = []
    for term in terms:
        if not isinstance(term, str):
            continue
        term = " ".join(term.split())
        if (2 <= len(term) <= 55 and not PRIVATE.search(term)
                and all(c.isalnum() or c in " &-." for c in term) and term not in values):
            values.append(term)
    return values[:3]


def _codes(countries):
    return [code for code in dict.fromkeys(countries) if code in COUNTRIES]


def _plain(html):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", html)).split())


def _part(pattern, page):
    match = re.search(pattern, page, re.I | re.S)
    return _plain(match[1]) if match else ""


def _normalize(value):
    letters = unicodedata.normalize("NFKD", value.casefold())
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in letters if not unicodedata.combining(c))))


def _matches(value, terms):
    text = " " + _normalize(value) + " "
    return any(" " + _normalize(term) + " " in text for term in terms if _normalize(term))


def _date(value):
    try:
        return dt.date.fromisoformat(value[:10])
    except (ValueError, TypeError):
        pieces = value.split()
        months = "january february march april may june july august september october november december".split()
        try:
            day, month, year = pieces
            return dt.date(int(year), months.index(month.casefold()) + 1, int(day))
        except (ValueError, TypeError):
            return None


def _fetch(url):
    if not url.startswith(CORDIS + "/search/en?"):
        return web.text(web.fetch(url, max_bytes=5300000))
    # CORDIS serves the complete search result to its server-side rendering clients.
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    with opener.open(url, timeout=14) as response:
        raw = response.read(5300001)
    if len(raw) > 5300000:
        raise ValueError("CORDIS result exceeds limit")
    body = web.text(raw)
    if not re.search(r"<app-root\b[^>]*>\s*<", body):
        raise ValueError("CORDIS search is unavailable")
    return body


def _links(page, path):
    pattern = r'href=["\'](' + path + r')(?=["\'/?#])'
    return list(dict.fromkeys(re.findall(pattern, page, re.I)))


def _scan(origin, search_urls, path, parser, terms, countries, limit, as_of, label):
    failures = 0
    rows = {}
    if limit < 1 or not terms or not countries:
        return [], []
    with ThreadPoolExecutor(max_workers=4) as pool:
        def listing(url):
            try:
                return _links(_fetch(url), path)
            except (OSError, ValueError):
                return None

        all_lists = list(pool.map(listing, search_urls))
        failures += all_lists.count(None)
        # Alternate by query so the first result page cannot crowd out later terms.
        lists = [ls for ls in all_lists if ls]
        paths = list(dict.fromkeys(ls[i] for i in range(max(map(len, lists), default=0))
                                   for ls in lists if i < len(ls)))[:30]

        def original(url):
            try:
                return parser(_fetch(url), url, terms, countries, as_of)
            except (OSError, ValueError):
                return False

        for result in pool.map(original, [origin + item for item in paths]):
            if result is False:
                failures += 1
            elif result:
                rows.setdefault(result["evidence_url"], result)
    records = sorted(rows.values(), key=lambda row: ({"watch": 2, "review": 1, "closed": 0}[row["status"]], row["date"]), reverse=True)
    return records[:limit], [f"{label} 검색 또는 원문 {failures}건을 확인하지 못했습니다."] if failures else []


def _een_record(page, url, terms, countries, as_of):
    markup = {_plain(k): v for k, v in re.findall(
        r"<dt\b[^>]*>(.*?)</dt>\s*<dd\b[^>]*>(.*?)</dd>", page, re.I | re.S)}
    fields = {key: _plain(value) for key, value in markup.items()}
    reference = fields.get("POD Reference", "")
    country = ALIASES.get(fields.get("Company's Country", "").casefold())
    profile = fields.get("Profile Type", "")
    dates = [_date(s.strip()) for s in re.split(r"\s+-\s+", fields.get("Term of Validity", ""))]
    if (country not in countries or not re.fullmatch(r"[A-Z]{2}[A-Z]{2}\d{10,}", reference)
            or not profile.casefold().endswith("request") or len(dates) != 2 or not all(dates)):
        return None
    start, end = dates
    if not start <= as_of or end < start:
        return None
    title = _part(r"<title>([^<]+?)\s*\|\s*Enterprise Europe Network</title>", page)
    summary = fields.get("Short Summary", "")
    body = fields.get("Full Description", "")
    if not title or not _matches(" ".join((title, summary, body)), terms):
        return None
    # Preserve the buyer's specification even when a keyword only matched the title.
    matching_passage = next((sentence for sentence in re.split(r"(?<=[.!?])\s+", body)
                             if _matches(sentence, terms) and not PRIVATE.search(sentence)), "")
    quote = (summary if not PRIVATE.search(summary) else "") or matching_passage or title
    if matching_passage and matching_passage not in quote and not _matches(quote, terms):
        lead_sentence = re.split(r"(?<=[.!?])\s+", quote, maxsplit=1)[0]
        lead = lead_sentence if len(lead_sentence) <= 190 else lead_sentence[:189].rsplit(" ", 1)[0] + "…"
        quote = lead + " " + matching_passage[:195]
    scope = markup.get("Targeted Countries", "")
    scoped = re.findall(r"<li\b[^>]*>(.*?)</li>", scope, re.I | re.S) or [scope]
    eligible = SOUTH_KOREA.intersection(_plain(entry).casefold() for entry in scoped)
    eligibility = ("대상 국가에 한국 또는 모든 국가가 명시돼 있습니다." if eligible else
                   "공고에 표시된 대상 국가에서 한국을 확인하지 못했습니다.")
    preferred = re.search(r"prefer(?:s|red|ably)?[^.]{0,40}\b(?:Europe|European|EU)\b",
                          summary + " " + fields.get("Expected Role of a Partner", ""), re.I)
    restricted = re.search(
        r"\b(?:EU(?:-based)?|European|Europe-based) (?:contract )?(?:manufacturer|supplier|producer)\b"
        r"|\b(?:within (?:the )?EU only|(?:the )?EU[- ]based only)\b",
        title + " " + summary, re.I)
    local_rule = re.search(
        r"\b(?:manufactur(?:e|ed|ing)|produc(?:e|ed|tion)|made|factory|facilities)\b"
        r"[^.]{0,48}\b(?:Europe|European Union|EU)\b",
        " ".join(fields.get(k, "") for k in ("Full Description", "Short Summary",
            "Technical Specification or Expertise Sought", "Expected Role of a Partner")), re.I)
    if preferred or restricted or local_rule:
        eligibility += " 유럽 생산 또는 공급 관련 문구가 있습니다. 필수 조건인지 원문을 확인하세요."
    else:
        eligibility += " 유럽 현지 생산 의무는 미확인입니다."
    status = "closed" if end < as_of else "watch" if eligible and not (restricted or local_rule) else "review"
    return dict(company=f"익명 기업 ({reference})", country=country, title=title,
                stage=f"{profile} · 협력 요청", quote=quote[:390], date=start.isoformat(),
                deadline=end.isoformat(), evidence_url=url, role="anonymous", status=status,
                next_step="후속 협력 요청이 게시됐는지 확인합니다." if status == "closed" else
                "대상 국가와 공급 요건을 원문에서 확인하고 EEN 공식 관심 등록을 검토합니다.",
                details=f"회사명은 공개되지 않았습니다. {eligibility}")


def een(terms, countries, limit, as_of):
    keys, codes = _term_list(terms), _codes(countries)
    variants = [MOLDING.sub(lambda m: "molding" if m[0].lower() == "moulding" else "moulding", key)
                for key in keys if MOLDING.search(key)]
    keys = list(dict.fromkeys(keys + variants))[:5]
    # Public filter for Business request, documented by the portal's own HTML form response.
    bases = [EEN + "/partnering-opportunities?" + urlencode(
        {"f[0]": "k:" + key, "f[1]": "p:4294", "page": str(page)}) for page in (0, 1) for key in keys]
    return _scan(EEN, bases, EEN_PATH, _een_record, keys, codes, limit, as_of, "EEN")


def _cordis_record(page, url, terms, countries, as_of):
    title = _part(r'<h1\b[^>]*class="[^"]*c-header-project__title[^"]*"[^>]*>(.*?)</h1>', page)
    coord = re.search(r'<p\b[^>]*class="[^"]*coordinated-name[^"]*"[^>]*>(.*?)<br\s*/?>(.*?)</p>', page, re.I | re.S)
    if not coord or not title:
        return None
    country = ALIASES.get(_plain(coord[2]).casefold())
    start = _date(_part(r">Start date</span>\s*([^<]+)", page))
    end = _date(_part(r">End date</span>\s*([^<]+)", page))
    objective = _part(r'id="c-objective"[^>]*>.*?<p[^>]*>(.*?)</p>', page)
    if (country not in countries or not start or not end or end < start or not _matches(title + " " + objective, terms)
            or end < as_of - dt.timedelta(days=730)):
        return None
    company = _plain(coord[1])
    if not company or PRIVATE.search(company):
        return None
    quote = next((s for s in re.split(r"(?<=[.!?])\s+", objective) if _matches(s, terms)), title)
    running = start <= as_of <= end
    return dict(company=company, country=country, title=title, date=start.isoformat(), evidence_url=url,
                quote=(quote if not PRIVATE.search(quote) else title)[:390],
                stage="CORDIS 연구·실증 " + ("진행 일정" if running else "종료 일정" if end < as_of else "시작 예정"),
                role="partner", status="review" if running or start > as_of else "closed",
                next_step="과제 담당 조직의 실증·부품 협력 가능성과 후속 경쟁 절차를 확인합니다.",
                details=f"CORDIS 공개 일정 {start.isoformat()} ~ {end.isoformat()}. 주관기관 기준입니다.")


def cordis(terms, countries, limit, as_of):
    keys, codes = _term_list(terms), _codes(countries)
    queries = [CORDIS + "/search/en?" + urlencode({"q": f"contenttype='project' AND '{key}'"}) for key in keys]
    return _scan(CORDIS, queries, CORDIS_PATH, _cordis_record, keys, codes, limit, as_of, "CORDIS")


def _ted_request(query):
    body = {"query": query, "fields": list(TED_FIELDS), "scope": "ALL", "limit": 32, "page": 1}
    request = Request(TED_SEARCH, data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "Accept": "application/json",
        "User-Agent": "Hermes-Outbound-Kit/Public-Documents",
    })
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    with opener.open(request, timeout=15) as response:
        raw = response.read(5500001)
    if len(raw) > 5500000:
        raise ValueError("TED data exceeds limit")
    data = json.loads(raw)
    if data.get("timedOut") or not isinstance(data.get("notices"), list):
        raise ValueError("TED search incomplete")
    return data["notices"]


def _strings(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [x for item in value for x in _strings(item)]
    if isinstance(value, dict):
        return [x for key in sorted(value, key=lambda k: k != "eng") for x in _strings(value[key])]
    return []


def _ted_record(notice, terms, countries, as_of):
    key = notice.get("publication-number", "")
    kind = str(notice.get("notice-type", ""))
    published = _date(notice.get("publication-date", ""))
    buyers = _strings(notice.get("buyer-country"))
    c = ALIASES.get(buyers[0].casefold()) if len(set(buyers)) == 1 else None
    titles = [_plain(t) for t in _strings(notice.get("title-proc"))]
    descriptions = [_plain(t) for t in _strings(notice.get("description-proc"))]
    mat = [t for t in titles if _matches(t, terms)]
    cpv_hit = set(terms).intersection(_strings(notice.get("classification-cpv")))
    if (not re.fullmatch(r"\d{1,10}-20\d{2}", key) or not published or published > as_of
            or not titles or c not in countries or not (mat or cpv_hit)
            or not (kind.startswith(("can-", "cn-", "pin-")) or kind in {"can", "cn", "pin"})):
        return None
    title = mat[0] if mat else titles[0]
    deadlines = [_date(v) for field in TED_DEADLINES for v in _strings(notice.get(field))]
    # The earliest participation or tender cutoff applies when the lots have not been narrowed yet.
    deadline = min(filter(None, deadlines), default=None)
    winner = list(dict.fromkeys(_strings(notice.get("winner-name"))))
    winner_cc = list(dict.fromkeys(_strings(notice.get("winner-country"))))
    award = kind == "can" or kind.startswith("can-")
    named_winner = award and len(winner) == 1 and len(winner_cc) == 1
    name = _strings(notice.get("buyer-name"))
    if named_winner:
        c = ALIASES.get(winner_cc[0].casefold())
        name = winner
    if not name or not c or c not in countries or PRIVATE.search(name[0]):
        return None
    unknown_deadline = not award and deadline is None
    closed = award or unknown_deadline or deadline <= as_of
    if award:
        stage = "계약 결과 공고"
    elif unknown_deadline:
        stage = "접수 마감 미확인 · 후보 제외"
    elif kind.startswith("pin"):
        stage = "사전 안내 공고"
    else:
        stage = "조달 공고"
    desc = next((t for t in descriptions if _matches(t, terms) and not PRIVATE.search(t)), "")
    result = dict(company=_plain(name[0]), country=c, title=title, quote=(desc or title)[:390], date=published.isoformat(),
                  stage=stage,
                  evidence_url=TED_DETAIL + key, role="partner" if named_winner else "context" if award or unknown_deadline else "buyer",
                  status="closed" if closed else "review",
                  next_step=("납품 범위와 후속 계약 또는 협력 수요를 확인합니다." if closed else
                             "정정·취소 및 공고의 마감, 품목 요건, 국제 공급 자격을 확인합니다."))
    if unknown_deadline:
        result["next_step"] = "공식 공고에서 접수 기한과 참여 가능 여부를 확인합니다."
    if deadline:
        result["deadline"] = deadline.isoformat()
    return result


def ted(terms, countries, limit, as_of):
    keys, codes = _term_list(terms), _codes(countries)
    if not keys or not codes or limit < 1:
        return [], []
    start = (as_of - dt.timedelta(days=730)).strftime("%Y%m%d")
    origin = " ".join(COUNTRIES[c][0] for c in codes)
    clauses = [f"classification-cpv={key}" if re.fullmatch(r"\d{8}", key) else f'title-proc ~ "{key}"' for key in keys]
    queries = [f"{clause} AND buyer-country IN ({origin}) AND publication-date>={start} SORT BY publication-date DESC"
               for clause in clauses]
    failures, rows = 0, {}
    for query in queries:
        try:
            notices = _ted_request(query)
        except (ValueError, OSError):
            failures += 1
            continue
        for item in notices:
            row = _ted_record(item, keys, codes, as_of)
            if row:
                rows.setdefault(row["evidence_url"], row)
    results = sorted(rows.values(), key=lambda r: (r["status"] != "closed", r["date"]), reverse=True)
    return results[:limit], [f"TED 공개 검색 {failures}건을 확인하지 못했습니다."] if failures else []
