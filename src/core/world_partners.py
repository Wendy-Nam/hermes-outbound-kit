"""Discover overseas partner profiles, funded water projects and published deployments."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import unescape
from html.parser import HTMLParser
from itertools import zip_longest
import re
from urllib.parse import urlencode, urljoin, urlsplit

from radar_web import fetch, public_url, search, text

SHOPIFY = "https://www.shopify.com/partners/directory"
OFWAT = "https://waterinnovation.challenges.org/winners/"
# An openly published sector index. Cases are discovered from the index at runtime.
WATER_CASE_INDEX = "https://fido.tech/case-studies/"
CONTACT = re.compile(r"@|\+\d{1,3}[ .-]?\(?\d{2,4}\)?[ .-]\d{2,4}[ .-]\d{2,4}")
CASE_PATH = re.compile(r"/(?:case[-_]stud(?:y|ies)|customer[-_]stor(?:y|ies)|success[-_]stor(?:y|ies))(?:/|[-_])", re.I)
COUNTRY_HINTS = {
    "GB": ("UK", "United Kingdom", "England", "Scotland", "Wales", "Northern Ireland"),
    "US": ("US", "USA", "United States", "Arizona", "Texas", "Michigan", "California", "Illinois",
           "Florida", "New York", "Ohio", "Tennessee", "Colorado", "Washington", "Massachusetts",
           "Pennsylvania", "Oregon", "Minnesota", "Indiana", "Wisconsin", "Maryland"),
    "CA": ("Canada", "Ontario", "Quebec", "British Columbia", "Alberta"),
    "AU": ("Australia", "Queensland", "New South Wales", "Victoria"),
    "NZ": ("New Zealand",), "FR": ("France",), "DE": ("Germany", "Deutschland"),
    "NL": ("Netherlands",), "JP": ("Japan",), "SG": ("Singapore",),
    "PL": ("Poland",), "ZA": ("South Africa",), "IE": ("Ireland",), "IN": ("India",),
    "SE": ("Sweden",), "DK": ("Denmark",), "ES": ("Spain",), "IT": ("Italy",),
}


class LinkList(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.links = []
        self.active = None
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.active = (dict(attrs).get("href") or "", [])

    def handle_data(self, data):
        if self.active:
            self.active[1].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.active:
            self.links.append((self.active[0], " ".join(self.active[1]).strip()))
            self.active = None


def _load(url):
    return text(fetch(url, max_bytes=5 * 1024 * 1024))


def _plain(markup):
    markup = re.sub(r"<(script|style|template)\b[^>]*>.*?</\1>", " ", markup, flags=re.I | re.S)
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _first(pattern, markup):
    found = re.search(pattern, markup, re.S | re.I)
    return _plain(found[1]) if found else ""


def _headline(markup):
    return _first(r"<h1\b[^>]*>(.*?)</h1>", markup)


def _date(value, as_of):
    try:
        parsed = date.fromisoformat(value[:10])
    except ValueError:
        return ""
    return parsed.isoformat() if parsed <= as_of else ""


def _restricted_links(page, root, path):
    host = urlsplit(root).hostname
    for raw, label in LinkList(page).links:
        candidate = urlsplit(urljoin(root, raw))
        if candidate.hostname == host and path.fullmatch(candidate.path):
            yield f"https://{host}{candidate.path}", label


def _evidence(company, country, title, url, stage, quote, next_step, *, role="partner", day="", status="review"):
    return dict(company=company, country=country, title=title, evidence_url=url, quote=quote,
                date=day, status=status, role=role, stage=stage, next_step=next_step)


def _collect(items, inspect, limit, label):
    errors, rows = 0, []
    def read(item):
        try:
            return inspect(item)
        except (OSError, ValueError):
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        for subset in pool.map(read, items):
            if subset is None:
                errors += 1
            else:
                rows.extend(subset)
    unique = {}
    for row in rows:
        unique.setdefault((row["company"].casefold(), row["country"], row["evidence_url"]), row)
    return list(unique.values())[:limit], [f"{label} 원문 {errors}건 열람 실패"] if errors else []


def _terms(terms):
    return list(dict.fromkeys(t.strip() for t in terms if isinstance(t, str) and 2 <= len(t.strip()) <= 100
                             and re.fullmatch(r"[\w][\w -]*", t.strip()) and not CONTACT.search(t)))[:3]


def _key(word):
    word = word.casefold().rstrip("s")
    return re.sub(r"migrat(?:ion|e|ing)$", "migrat", word)


def _tokens(value):
    return {_key(term) for term in re.findall(r"[\w]+", value) if len(term) >= 3}


def _profiles(page, service, country, limit):
    pattern = re.compile(r"/(?:[a-z]{2}/)?partners/directory/partner/[a-z0-9-]+/?")
    return list(dict.fromkeys((re.sub(r"(?<=shopify.com)/[a-z]{2}/", "/", url), service, country)
                              for url, _ in _restricted_links(page, SHOPIFY, pattern)))[:max(3, limit)]


def _shopify_profile(item):
    url, service, country = item
    raw = _load(url + "?country=us&lang=en")
    name = _headline(raw)
    primary = _first(r"<dt\b[^>]*>[^<]*<span\b[^>]*>Primary location</span>\s*</dt>\s*<dd\b[^>]*>(.*?)</dd>", raw)
    if not (name and primary and not CONTACT.search(name)) or not re.search(
            rf"(?:^|,\s*)(?:{re.escape(country[1])})$", primary, re.I):
        return []
    return [_evidence(name, country[0], service, url, "Shopify 공식 파트너 등록",
                      f"{name} · {service} 디렉터리 · Primary location: {primary}",
                      "자체 홈페이지에서 구축 사례, 담당 시장, 연동·구축 범위를 확인하세요.")]


def shopify(terms, countries, limit, as_of):
    """Match advertised directory services, then verify the partner's primary location."""
    if limit <= 0 or not _terms(terms):
        return [], []
    try:
        page = _load(SHOPIFY + "?country=us&lang=en")
    except (OSError, ValueError):
        return [], ["Shopify 공식 서비스 목록 열람 실패"]
    category_pattern = re.compile(r"/(?:[a-z]{2}/)?partners/directory/services/[a-z0-9_-]+/?")
    tokens = set().union(*(_tokens(term) for term in _terms(terms)))
    categories = {}
    for url, service in _restricted_links(page, SHOPIFY, category_pattern):
        category = urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1].replace("_", " ").replace("-", " ")
        if (_tokens(category) | _tokens(service)) & (tokens - {"store", "service", "shopify", "see", "all", "partner"}):
            canonical = re.sub(r"(?<=shopify.com)/[a-z]{2}/", "/", url)
            categories[canonical] = category.capitalize()

    if not categories:
        return [], ["Shopify 공식 서비스 목록에서 검색어와 일치하는 세부 분야를 확인하지 못했습니다."]
    locations, pairs, warnings = {}, [], []
    for url, service in list(categories.items())[:3]:
        if not locations:
            try:
                category = _load(url + "?country=us&lang=en")
                for code, name in re.findall(r'"value":"([A-Z]{2})","label":"([^"\\]+)"', category):
                    locations.setdefault(code, name)
            except (OSError, ValueError):
                warnings.append("Shopify 사이트의 세부 서비스 목록 열람 실패")
                continue
        for country in countries[:4]:
            if country not in locations:
                continue
            try:
                filtered = _load(url + "?" + urlencode({"country": "us", "lang": "en", "location": country}))
                pairs.append(_profiles(filtered, service, (country, locations[country]), limit))
            except (OSError, ValueError):
                warnings.append(f"Shopify {country} 서비스 검색 실패")
    mixed = [item for batch in zip_longest(*pairs) for item in batch if item]
    rows, unread = _collect(mixed[:20], _shopify_profile, limit, "Shopify 파트너")
    return rows, warnings + unread


def _passage(markup, terms):
    chunks = [_plain(chunk) for chunk in re.findall(r"<(?:p|h[1-3])\b[^>]*>(.*?)</(?:p|h[1-3])>", markup, re.I | re.S)]
    for chunk in chunks:
        for term in terms:
            normalized = re.sub(r"[-\s]+", " ", chunk.strip()).casefold()
            if CONTACT.search(chunk) or len(chunk) < 19:
                continue
            match = re.search(r"(?<!\w)" + re.escape(re.sub(r"[-\s]+", " ", term.casefold())) + r"(?!\w)", normalized)
            if match:
                start = max(0, match.start() - 70)
                return chunk[start:start + 240]
    return ""


def _ofwat_award(item):
    url, terms, as_of = item
    markup = _load(url)
    main = re.search(r"<main\b[^>]*>(.*?)</main>", markup, re.S | re.I)
    page = main[1] if main else markup
    # Related project cards belong to other grantees.
    page = re.split(r"<section\b[^>]*\brelated-content", page, maxsplit=1, flags=re.I)[0]
    headline = _headline(page)
    facts = re.search(r'<ul\b[^>]*class="winner-details"[^>]*>(.*?)</ul>', page, re.S | re.I)
    if not facts or not headline:
        return []
    fields = dict(s.split(": ", 1) for li in re.findall(r"<li\b[^>]*>(.*?)</li>", facts[1], re.S | re.I)
                  if ": " in (s := _plain(li)))
    lead = fields.get("Led by", "")
    hit = _passage(page, terms)
    if not lead or not hit or CONTACT.search(lead + headline):
        return []
    timing = fields.get("Project completion date") or fields.get("Project completed") or ""
    date_value = _first(r'<meta\s+property="article:published_time"\s+content="([^"]+)"', markup)
    amount = fields.get("Amount awarded", "")
    quote = " · ".join(filter(None, [f"Led by: {lead}", f"Amount awarded: {amount}" if amount else "",
                                    f"Project timing: {timing}" if timing else "", hit]))
    return [_evidence(lead, "GB", headline, url, "Ofwat 혁신기금 공개 과제", quote,
                      "실증 범위와 수행기관 역할을 확인하고 후속 실증 또는 공동개발 가능성을 검토하세요.",
                      day=_date(date_value, as_of))]


def ofwat(terms, countries, limit, as_of):
    """Find UK innovation-fund winners by querying the official public listing."""
    if "GB" not in countries or limit <= 0 or not (terms := _terms(terms)):
        return [], []
    found, failed = {}, 0
    for term in terms:
        try:
            page = _load(OFWAT + "?" + urlencode({"search": term}))
        except (OSError, ValueError):
            failed += 1
            continue
        for url, _ in _restricted_links(page, OFWAT, re.compile(r"/winners/(?!page/)[a-z0-9-]+/")):
            found.setdefault(url, None)
    rows, warnings = _collect([(url, terms, as_of) for url in list(found)[:14]], _ofwat_award, limit, "Ofwat")
    if failed:
        warnings.append(f"Ofwat 공개 검색 {failed}건 확인 실패")
    return rows, warnings


def _case_market(title, countries):
    matched = [code for code, labels in COUNTRY_HINTS.items() if any(
        re.search(r"\b" + (re.escape(label) if label in {"US", "UK", "USA"} else "(?i:" + re.escape(label) + ")")
                  + r"\b", title) for label in labels)]
    return matched[0] if len(matched) == 1 and matched[0] in countries else ""


def _case_page(item):
    url, terms, countries, as_of = item
    markup = _load(url)
    title = _headline(markup)
    country = _case_market(title, countries)
    if not title or not country:
        return []
    day = _date(_first(r'<meta\s+property="article:published_time"\s+content="([^"]+)"', markup), as_of)
    if not day:
        return []
    details = {}
    for label, value in re.findall(r'<p\b[^>]*class="article_details_name"[^>]*>((?:(?!</p>).)*)</p>\s*'
                                   r'<p\b[^>]*class="article_details_value"[^>]*>(.*?)</p>', markup, re.S | re.I):
        details[_plain(label).lower()] = _plain(value)
    for dt, dd in re.findall(r'<dt\b[^>]*>(.*?)</dt>\s*<dd\b[^>]*>(.*?)</dd>', markup, re.I | re.S):
        label = _plain(dt).rstrip(":").lower()
        if label in {"client", "customer", "delivery partner", "distributor"}:
            details.setdefault(label, _plain(dd))
    client = details.get("client") or details.get("customer")
    if not client or CONTACT.search(client + title):
        return []
    hit = _passage(markup, terms)
    if not hit and not any(term.casefold() in details.get("project type", "").casefold() for term in terms):
        return []
    description = hit or details["project type"]
    rows = [_evidence(client, country, title, url, "공급사 공개 도입 사례",
                      f"Client: {client} · {description}",
                      "도입 당시 실제 사용자와 현재 운영 범위를 고객 원문에서 다시 확인하세요.",
                      role="buyer", day=day)]
    partner = details.get("distributor") or details.get("delivery partner")
    if partner and partner != client and not CONTACT.search(partner):
        publisher = _first(r'<meta\s+property="og:site_name"\s+content="([^"]+)"', markup)
        own_publication = publisher.casefold() == partner.casefold()
        distributor = "distributor" in details or bool(re.search(
            r"\bdistributor\s+" + re.escape(partner) + r"\b", _plain(markup), re.I))
        rows.append(_evidence(partner, country, title, url, "공급사 공개 도입 사례",
                              f"{'Distributor' if distributor else 'Delivery partner'}: {partner} · {description}",
                              "현재 취급 브랜드와 제품군이 겹치는지 확인하고 설치·유통 역량을 검토하세요.",
                              role="context" if own_publication else "distributor" if distributor else "partner", day=day))
    return rows


def _case_links(page, index_url, terms):
    # The publisher may host its articles on a subdomain.
    host = (urlsplit(index_url).hostname or "").removeprefix("www.")
    for link, label in LinkList(page).links:
        url = urlsplit(urljoin(index_url, link))
        name = url.hostname or ""
        if (url.scheme == "https" and (name == host or name.endswith("." + host))
                and CASE_PATH.search(url.path) and not re.search(r"/page/\d+/?$", url.path)
                and re.search(r"[^/]+/[^/]+", url.path.strip("/"))
                and (not terms or any(term.casefold() in (label + " " + url.path.replace("-", " ")).casefold()
                                      for term in terms))):
            yield f"https://{name}{url.path}"


def cases(terms, countries, limit, as_of):
    """Use public search and supplier indexes for discovery and read the supplier's case page."""
    if limit <= 0 or not (terms := _terms(terms)):
        return [], []
    urls, indexes, failed = {}, {}, 0
    if any(re.search(r"leak|water loss|누수", term, re.I) for term in terms):
        indexes[WATER_CASE_INDEX] = None
    for term in terms:
        try:
            hits = search(f'"{term}" supplier technology "case studies"', limit=28)
        except (OSError, ValueError):
            failed += 1
            continue
        for url, label in hits:
            bits = urlsplit(url)
            if not public_url(url) or not CASE_PATH.search(bits.path) or "." in bits.path.rsplit("/", 1)[-1]:
                continue
            if re.search(r"(?:case[-_]studies|customer[-_]stories|success[-_]stories)/?$", bits.path, re.I):
                indexes.setdefault(url, None)
            else:
                urls.setdefault(bits._replace(query="", fragment="").geturl(), None)
    for index_url in list(indexes)[:4]:
        try:
            for url in _case_links(_load(index_url), index_url, terms if index_url != WATER_CASE_INDEX else ()):
                urls.setdefault(url, None)
        except (OSError, ValueError):
            failed += 1
    prioritized = sorted(urls, key=lambda u: urlsplit(u).hostname != urlsplit(WATER_CASE_INDEX).hostname)
    rows, warnings = _collect([(url, terms, countries, as_of) for url in prioritized[:14]], _case_page, limit, "도입 사례")
    if failed:
        warnings.append(f"도입 사례 검색 또는 목록 열람 {failed}건 실패")
    return rows, warnings
