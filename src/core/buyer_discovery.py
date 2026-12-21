"""Find buyer-owned product pages that document Korean sourcing or origin."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
import re
from urllib.parse import urldefrag, urljoin

import buyer_sites as sites
import radar_web as web
from world_strategy import MARKETS


_NAMES = {"GB": "United Kingdom", "US": "United States", "DE": "Germany", "CA": "Canada",
          "FR": "France", "NL": "Netherlands", "JP": "Japan", "AU": "Australia", "NZ": "New Zealand",
          "IT": "Italy", "ES": "Spain", "SG": "Singapore", "IE": "Ireland", "BE": "Belgium"}
_CURRENCIES = {"GB": "GBP", "US": "USD", "CA": "CAD", "AU": "AUD", "NZ": "NZD", "JP": "JPY",
               "SG": "SGD", "CH": "CHF", "SE": "SEK", "DK": "DKK", "NO": "NOK",
               **dict.fromkeys(("DE", "FR", "NL", "IE", "ES", "IT", "FI", "BE", "PT", "AT", "GR"), "EUR")}
_NON_BUYER = re.compile(r"\b(?:manufactured by us|we (?:are a )?(?:manufacture|manufacturing|manufacturer)|"
                        r"export(?:ing|er)? from (?:south )?korea)\b", re.I)
_TERM = re.compile(r"[A-Za-z][A-Za-z0-9& -]{1,55}")
_TITLE_DELIMITER = re.compile(r"\s*(?:\||[–—])\s*|\s+-\s+")
_REGION = re.compile(r"^[a-z]{2}[-_]([A-Z]{2})$")


class _Metadata(HTMLParser):
    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.lang = ""
        self.meta = {}
        self.schemas = []
        self._title = False
        self._script = None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self._title = True
        elif tag == "html":
            self.lang = attrs.get("lang", "") or ""
        elif tag == "meta" and attrs.get("content"):
            name = attrs.get("property") or attrs.get("name") or ""
            self.meta[name.casefold()] = attrs["content"]
        elif tag == "script" and attrs.get("type") == "application/ld+json":
            self._script = ""

    def handle_data(self, raw):
        if self._title:
            self.title += raw
        if self._script is not None:
            self._script += raw

    def handle_endtag(self, tag):
        if tag == "title":
            self._title = False
        if tag == "script" and self._script is not None:
            if len(self._script) <= 100_000 and len(self.schemas) < 8:
                try:
                    data = json.loads(self._script)
                    self.schemas.extend(_objects(data))
                except (ValueError, RecursionError):
                    pass
            self._script = None


def _objects(data):
    if isinstance(data, list):
        return [obj for obj in data[:15] if isinstance(obj, dict)]
    if not isinstance(data, dict):
        return []
    graph = data.get("@graph")
    return [data] + ([obj for obj in graph[:15] if isinstance(obj, dict)] if isinstance(graph, list) else [])


def _company(meta, url):
    label = sites.key(sites.host(url).split(".")[0])
    names = [meta.meta.get("og:site_name", ""), *_TITLE_DELIMITER.split(meta.title)]
    for name in names:
        name = " ".join(name.split())
        if 3 <= len(name) <= 100 and len(label) >= 4 and sites.key(name) == label:
            return name
    return ""


def _country(meta, url):
    tld = sites.host(url).split(".")[-1].upper()
    if tld == "UK":
        return "GB"
    if tld in MARKETS:
        return tld

    found = set()
    for schema in meta.schemas:
        if schema.get("@type") not in ("Organization", "LocalBusiness", "Store", "Corporation"):
            continue
        address = schema.get("address")
        if not isinstance(address, dict):
            continue
        value = address.get("addressCountry")
        if isinstance(value, str):
            if value.upper() in MARKETS:
                found.add(value.upper())
            else:
                found.update(code for code, name in _NAMES.items() if value.casefold() == name.casefold())
    if found:
        return next(iter(found)) if len(found) == 1 else ""

    # Regional language markup alone can describe a translation. A matching product
    # currency confirms that this is a storefront for that market.
    locale = _REGION.fullmatch(meta.meta.get("og:locale") or meta.lang)
    if not locale:
        return ""
    region = locale[1]
    currencies = {meta.meta.get("product:price:currency", "")}
    for schema in meta.schemas:
        if schema.get("@type") != "Product":
            continue
        offer = schema.get("offers")
        for item in (offer if isinstance(offer, list) else [offer]):
            if isinstance(item, dict) and isinstance(item.get("priceCurrency"), str):
                currencies.add(item["priceCurrency"].upper())
    return region if region in _CURRENCIES and _CURRENCIES[region] in currencies else ""


def _check(url, doc, terms, countries):
    meta = _Metadata(doc)
    company = _company(meta, url)
    market = _country(meta, url)
    if not company or not market or market == "KR" or (countries and market not in countries):
        return None
    match = sites.product_evidence(url, doc, terms)
    if match.get("type") in ("origin_text", "sourcing") and not _NON_BUYER.search(match["quote"]):
        return dict(company=company, country=market, website=urljoin(url, "/"), pages=[url])
    return None


def discover(terms: list[str], countries=(), limit=4):
    """Search by product terms and verify up to eight original company pages."""
    words = list(dict.fromkeys(" ".join(term.split()) for term in terms if isinstance(term, str)
                 and _TERM.fullmatch(" ".join(term.split()))))[:4]
    if not words or limit < 1:
        return [], []
    markets = {c.upper() for c in countries if isinstance(c, str)}
    queries = [f'"{term}" "made in South Korea"' for term in words[:2]]
    queries.extend(f'{term} Korean importer "from Korea"' for term in words[:2])
    warnings = []

    def search(query):
        try:
            return web.search(query, limit=12)
        except (OSError, ValueError):
            return None

    with ThreadPoolExecutor(max_workers=3) as pool:
        hits = list(pool.map(search, queries))
    if any(result is None for result in hits):
        warnings.append("한국산 취급 사이트 검색 일부를 완료하지 못했습니다.")
    batches = [batch for batch in hits if batch]

    selected, counts = {}, {}
    for index in range(max((len(batch) for batch in batches), default=0)):
        for batch in batches:
            if index >= len(batch):
                continue
            url = urldefrag(batch[index][0])[0]
            if not sites.site_url(url):
                continue
            domain = sites.host(url)
            if url in selected or counts.get(domain, 0) >= 2:
                continue
            selected[url] = None
            counts[domain] = counts.get(domain, 0) + 1
            if len(selected) >= 8:
                break
        if len(selected) >= 8:
            break

    with ThreadPoolExecutor(max_workers=3) as pool:
        documents = list(pool.map(sites.read, selected))
    results = {}
    for url, doc in zip(selected, documents):
        if not doc:
            warnings.append("한국산 취급 원문 일부를 열지 못했습니다.")
            continue
        item = _check(url, doc, words, markets)
        if not item:
            continue
        domain = sites.host(url)
        if domain in results:
            results[domain]["pages"].append(url)
        else:
            results[domain] = item
    return list(results.values())[:limit], list(dict.fromkeys(warnings))
