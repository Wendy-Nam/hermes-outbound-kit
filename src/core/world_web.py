"""Optional secondary signals on public, first-party English pages. No contact harvesting."""
from __future__ import annotations

import html
import json
import re
from datetime import date
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import parse_qs, quote, urlsplit

import radar_web as web

LOCATIONS = {
    "US": ("United States",r"\b(?:United States|USA|U\.S\.A\.|(?-i:US)(?=\s*(?:&|and|market|locations?|dealers?|shipping|$))|U\.S\.|California|New York|Texas|Florida|New Orleans|Chicago|Las Vegas|Seattle)\b"),
    "GB": ("United Kingdom",r"\b(?:United Kingdom|UK|England|Scotland|London)\b"),
    "CA": ("Canada",r"\b(?:Canada|Ontario|British Columbia|Alberta)\b"),
    "AU": ("Australia",r"\b(?:Australia|Queensland|Victoria|New South Wales)\b"),
    "NZ": ("New Zealand",r"\bNew Zealand\b"), "IE": ("Ireland",r"\bIreland\b"),
    "SG": ("Singapore",r"\bSingapore\b"), "IN": ("India",r"\bIndia\b"),
    "DE": ("Germany",r"\b(?:Germany|Deutschland)\b"), "FR": ("France",r"\bFrance\b"),
    "NL": ("Netherlands",r"\b(?:Netherlands|Nederland)\b"), "JP": ("Japan",r"Japan|日本"),
}
# These are evidence patterns, not product routing terms.
PATTERNS = {
    "programs": (r"become (?:a |an |our )?(?:distributor|reseller|partner|dealer)|apply to (?:become|join)",
                 "공식 파트너 신청 안내", "어느 쪽이 제품을 공급하는지, 현지 취급 제품과 모집 지역을 확인하세요."),
    "jobs": (r"apply for this job|submit application|apply now|apply for this role",
             "공개 채용 페이지", "해당 직무에서 사용하는 제품과 구매 권한이 있는 부서를 확인하세요."),
    "offers": (r"(?:save|up to) \d+%|\d+%\s*off\b|limited.time offer|\bfree (?:gift|shipping) with (?:purchase|orders)\b",
               "공식몰 프로모션 문구", "실제 행사 기한, 대상 상품, 물류나 반품 운영 주체를 확인하세요."),
    "stack": (r"integrat(?:ed|ion|es) with|migrat(?:ed|ing) (?:to|from)|implemented|deployed",
              "도입·연동 문구", "고객사와 구축사를 구분하고 현재도 실제로 운영 중인지 확인하세요."),
    "local": (r"service areas?|areas we (?:serve|cover)|we (?:cover|serve)|serving (?:the|all|customers)|local [a-z ]{1,25}(?:services|engineers)|based in",
              "현지 서비스 안내", "현장 작업을 직접 수행하는지, 서비스 지역과 취급 품목이 일치하는지 확인하세요."),
    "expo": (r"visit us at|find us at|our booth|meet us at|exhibit(?:ing)? at",
             "기업의 전시 참가 안내", "최근 참가 여부와 출품 제품, 현지 유통·시공 역량을 확인하세요."),
}
CONTACT = re.compile(r"@|(?:\+?\d[\s().-]*){8,}|(?:call|phone|mobile):\s*\d")
DENY = re.compile(r"(^|\.)(?:linkedin|facebook|instagram|youtube|amazon|indeed|pinterest|yelp|reddit|tiktok|twitter|glassdoor|blogspot|pinterest|x)\.")
EXPIRED = re.compile("no longer accepting|job (?:not found|has expired)|offer (?:has )?expired|page not found",re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.headings = [], []
        self.drop = self.heading = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script","style","svg","noscript","nav","footer","select","aside"):
            self.drop += 1
        if tag in ("title","h1"):
            self.heading += 1

    def handle_endtag(self, tag):
        if tag in ("script","style","svg","noscript","nav","footer","select","aside"):
            self.drop = max(0,self.drop-1)
        if tag in ("title","h1"):
            self.heading = max(0,self.heading-1)

    def handle_data(self, data):
        if self.drop or not data.strip():
            return
        if self.heading:
            self.headings.append(data)
        self.parts.append(" ".join(data.split()))


PAGE_PATHS = {
    "programs": r"partner|dealers?|distribut|resell|business",
    "offers": r"offers?|promotions?|deals?|sale|rewards",
    "stack": r"case[-_/ ]|client[-_/ ]|customers?/|success|stories/|integrations?/",
    "local": r".",
    "expo": r"exhibit|expo|event|booth|news|trade|weftec|conference|fair",
}
QUERIES = {
    "programs": ('"become a distributor"', '"dealer program"'),
    "jobs": ('site:job-boards.greenhouse.io', 'site:boards.greenhouse.io'),
    "offers": ('"special offers"', '"offers"'),
    "local": ('"areas we cover"', '"local" "services"'),
    "stack": ('"case study" integration', 'case studies'),
    "expo": ('"our booth" exhibition', '"visit us" booth'),
}
JOB_PATH = re.compile(r"/([A-Za-z0-9_-]+)/jobs/(\d{4,14})/?")


def topic_pattern(term):
    # Search providers may pluralize single- or multiword noun phrases.
    phrase = term[:-1] if term.casefold().endswith("s") and not term.casefold().endswith("ss") else term
    return re.compile(r"(?<!\w)" + re.escape(phrase) + r"(?:s|es)?(?!\w)", re.I)


def passage(text, match):
    return text[max(0, match.start() - 35):match.end() + 60].strip()


def nearby(text, needle, target, distance=460):
    for match in target.finditer(text):
        start, end = max(0, match.start() - distance), match.end() + distance
        if found := needle.search(text, start, end):
            return [found, match]
    return []


def clean_page(doc):
    page = Page()
    page.feed(doc)
    title = " ".join(" ".join(page.headings).split())[:155]
    body = " ".join(line for line in page.parts if 3 <= len(line) <= 1250 and not CONTACT.search(line))[:85000]
    return title, body


def job_document(url):
    match = JOB_PATH.fullmatch(urlsplit(url).path)
    if not match:
        return None
    board, job = match.groups()
    endpoint = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{job}"
    data = json.loads(web.fetch(endpoint, max_bytes=420000))
    if data.get("id") != int(job) or not data.get("content"):
        return None
    location = (data.get("location") or {}).get("name", "")
    content = html.unescape(data["content"])
    title = html.escape(data.get("title", ""))
    day = str(data.get("updated_at", ""))[:10]
    doc = f"<title>{title}</title>{content}"
    return board, location, day, doc


def parse(kind, term, code, url, doc, as_of=None, job_info=None):
    parts = urlsplit(url)
    domain = (parts.hostname or "").removeprefix("www.")
    path = parts.path
    if not domain or DENY.search(domain) or parts.query:
        return None
    if kind == "jobs":
        if domain not in ("job-boards.greenhouse.io", "boards.greenhouse.io") or not JOB_PATH.fullmatch(path):
            return None
    elif not (kind == "local" and path in ("", "/")) and not re.search(PAGE_PATHS[kind],path,re.I):
        return None
    title, body = clean_page(doc)
    if not title or CONTACT.search(title) or EXPIRED.search(body):
        return None
    test, stage, action = PATTERNS[kind]
    market_rx = re.compile(LOCATIONS[code][1], re.I)
    topic_rx = topic_pattern(term)
    published = ""
    if kind == "jobs":
        if not job_info:
            return None
        name, location, published = job_info
        if published:
            try:
                if as_of and date.fromisoformat(published) > as_of:
                    return None
            except ValueError:
                return None
        if not market_rx.search(location):
            return None
        topic = topic_rx.search(body)
        if not topic:
            return None
        evidence = [html.unescape(location), passage(body, topic)]
        details = "공개 채용 공고의 근무 지역과 직무 설명입니다. 날짜는 게시판의 갱신일입니다."
    else:
        company_country = {"GB": ".co.uk", "AU":".com.au", "CA":".ca","NZ":".co.nz", "IE":".ie", "DE":".de",
                           "FR":".fr", "NL":".nl", "SG":".sg", "IN":".in", "JP":".jp"}.get(code)
        market = market_rx.search(body)
        localized = bool(company_country and domain.endswith(company_country))
        if not market and not localized:
            return None
        hits = nearby(body, topic_rx, re.compile(test,re.I))
        if not hits:
            return None
        if kind == "expo":
            years = [int(y) for y in re.findall(r"(?<!\d)20\d\d(?!\d)",title + " " +path)]
            if as_of and (not years or max(years) < as_of.year - 1):
                return None
        evidence = list(dict.fromkeys(passage(body,match) for match in (*hits, *((market,) if market else ()))))
        name = domain
        details = "공개 원문의 제품군과 활동이 함께 나타납니다. 현재 운영 상태와 구매 권한은 별도 확인이 필요합니다."
    quote = " … ".join(evidence)[:365]
    if CONTACT.search(quote):
        return None
    evidence_url = url.replace("https://boards.greenhouse.io/", "https://job-boards.greenhouse.io/", 1) if kind == "jobs" else url
    return dict(company=name,country=code,stage=stage,date=published,status="review",role="context",title=title,
                evidence_url=evidence_url,quote=quote,next_step=action,details=details)


def alternate_search(query):
    endpoint = "https://lite.duckduckgo.com/lite/?q=" + quote(query)
    document = web.text(web.fetch(endpoint, max_bytes=1000000))
    if "anomaly-modal" in document or "challenge-form" in document:
        raise ValueError("공개 검색 결과를 읽을 수 없습니다.")
    links = web.Links()
    links.feed(document)
    results = []
    for url, words in links.links.items():
        try:
            parts = urlsplit(url)
        except ValueError:
            continue
        if parts.hostname in {"duckduckgo.com", "lite.duckduckgo.com"} and parts.path == "/l/":
            url = parse_qs(parts.query).get("uddg", [""])[0]
        if web.public_url(url) and not (urlsplit(url).hostname or "").endswith("duckduckgo.com"):
            results.append((url, " ".join(words)[:400]))
    return results


ALTERNATE_QUERIES = {
    "programs": "dealer program",
    "offers": "official store special offers",
    "expo": "visit us at booth",
    "stack": "case study integration",
}


def collect(kind, terms, countries, limit, as_of):
    terms = [term.strip() for term in terms if isinstance(term, str)
             and re.fullmatch(r"[A-Za-z][A-Za-z0-9 &'’-]{1,54}", term.strip())]
    if limit < 1 or not terms:
        return [], []
    warnings, links = [], {}
    supported = [c for c in countries if c in LOCATIONS]
    if not supported:
        return [], ["공개 웹 보조 검색이 해당 지역의 표기를 지원하지 않습니다."]
    if len(supported) < len(countries) or len(supported) > 2:
        warnings.append("국가 표기를 지원하는 시장 중 처음 두 곳을 조회했습니다.")
    jobs = [(term, country, pattern) for country in supported[:2] for term in terms[:2]
            for pattern in QUERIES[kind]]
    # Interleave query alternatives so a noisy search cannot consume the whole source budget.
    batches = []

    def append_hits(hits, term, country):
        batch = []
        for url, _ in hits:
            if not web.public_url(url):
                continue
            parts = urlsplit(url)
            host = parts.hostname or ""
            path = parts.path
            if parts.query or DENY.search(host):
                continue
            if kind == "jobs":
                if host not in ("job-boards.greenhouse.io", "boards.greenhouse.io") or not JOB_PATH.fullmatch(path):
                    continue
            elif not (kind == "local" and path in ("", "/")) and not re.search(PAGE_PATHS[kind], path, re.I):
                continue
            if re.search(r"\.(?:pdf|zip|xlsx|png|txt)$", path, re.I):
                continue
            clean = parts._replace(fragment="").geturl()
            links.setdefault(clean, []).append((term, country))
            batch.append(clean)
        batches.append(batch)

    if kind in ALTERNATE_QUERIES:
        for term in terms[:2]:
            for country in supported[:2]:
                scope = str(as_of.year) if kind == "expo" and as_of else LOCATIONS[country][0]
                query = f"{term} {ALTERNATE_QUERIES[kind]} {scope}"
                try:
                    append_hits(alternate_search(query), term, country)
                except (OSError, ValueError):
                    warnings.append("공개 검색 일부 실패")

    for term, country, pattern in jobs:
        target = ("London" if kind == "local" and country == "GB"
                  else LOCATIONS[country][0] if pattern == QUERIES[kind][0] or kind == "jobs"
                  else str(as_of.year) if kind == "expo" and as_of else "")
        query = f'"{term}" {pattern} {target}'.strip()
        try:
            append_hits(web.search(query, 34), term, country)
        except (OSError, ValueError):
            warnings.append("공개 검색 일부 실패")
    chosen = list(dict.fromkeys(group[i] for i in range(18) for group in batches if i < len(group)))[:18]

    def read(url):
        try:
            job = job_document(url) if kind == "jobs" else None
            if kind == "jobs" and not job:
                return None
            body = job[-1] if job else web.text(web.fetch(url,max_bytes=4200000))
            for term, code in links[url]:
                row = parse(kind,term,code,url,body,as_of,job_info=job[:3] if job else None)
                if row:
                    return row
        except (ValueError,OSError,TypeError,KeyError):
            return False
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(read,chosen))
    if rows.count(False):
        warnings.append(f"후보 페이지 {rows.count(False)}건을 읽지 못했습니다.")
    seen = {}
    for row in filter(None,rows):
        seen.setdefault((row["company"],row["country"]),row)
    return list(seen.values())[:limit],list(dict.fromkeys(warnings))
