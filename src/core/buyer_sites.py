"""Associate public buyer records with company-owned pages, without assuming a sale."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit, urljoin
import re
from html import unescape

import radar_web as web
from world_report import valid_source
from world_web import DENY, Page

# Industry vocabulary is supplied by the current conversation, not a product dictionary.
ORIGIN = re.compile(r"\b(?:made|grown|produced|manufactured|harvested|packed|processed)\s+(?:in|off (?:the )?coast of)\s+(?:south )?korea\b|\b(?:country of )?origin\s*[:·-]?\s*(?:south )?korea\b|\bproduct of (?:south )?korea\b", re.I)
SOURCING = re.compile(
    r"\b(?:import(?:ed|ing|s)?|sourc(?:ing|e[sd]?)|buying|purchas(?:ing|e[sd]?))\b"
    r"(?:(?!\b(?:from|in|to|for|and|or|into|via)\b)[^,;.!?]){0,100}"
    r"\bfrom\s+(?:south )?korea\b", re.I)
NEGATIVE = re.compile(r"\b(?:north korea|DPRK|not|no longer|never|instead|rather than|unlike)\b", re.I)
SENTENCE = re.compile(r"(?<=[.!?;])\s+|\n+|,\s+(?:and|but|while|whereas)\s+", re.I)
PRODUCT_PATH = re.compile(r"/(?:p|product|products)/[^/]+")
OTHER_PRODUCTS = re.compile(r"\b(?:related products|you may also like|customers also bought|recommended products|similar products|customer reviews)\b", re.I)
ORIGIN_LABEL = re.compile(r"(?:country of origin|origin)\s*[:·-]?", re.I)
KOREA_VALUE = re.compile(r"(?:south korea|republic of korea|korea)", re.I)
BLOCKS = {"article", "br", "dd", "div", "dt", "h1", "h2", "h3", "h4", "li", "p", "section", "td", "th", "tr"}
LINKS = re.compile(r"\b(?:about|company|sourcing|origins?|products?|catalogue|story|faq|imports?|wholesale)\b", re.I)
DIRECTORY = re.compile(r"(?:^|\.)(?:importinfo|importgenius|volza|dnb|linkedin|tradeindia|zoominfo|wiza|rocketreach|theorg|facebook|naver|google|alibaba|globalsources|trademo|panjiva|yelp|crunchbase|wikipedia|mapquest|amazon|tradeatlas|opencorporates|tradedata|bloomberg|ebay|kompass|trademap|yellowpages)\.", re.I)


def host(url):
    return (urlsplit(url).hostname or "").removeprefix("www.")


def key(name):
    words = re.findall(r"[^\W_]+", name.lower())
    while words and words[-1] in {"inc", "llc", "co", "ltd", "corporation", "corp", "limited", "gmbh", "bv", "plc", "company", "sa"}:
        words.pop()
    return "".join(words)


def site_url(url):
    return (isinstance(url, str) and valid_source(url) and len(url) <= 450
            and not urlsplit(url).query and not DIRECTORY.search(host(url)) and not DENY.search(host(url)))


def plain(markup):
    parser = Page()
    parser.feed(markup)
    return " ".join(" ".join(t.split()) for t in parser.parts if "@" not in t and len(t) < 2500)


class ProductText(Page):
    def handle_starttag(self, tag, attrs):
        if tag in BLOCKS and not self.drop:
            self.parts.append("\n")
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in BLOCKS and not self.drop:
            self.parts.append("\n")
        super().handle_endtag(tag)


def read(url):
    if not site_url(url):
        return ""
    try:
        return web.text(web.fetch(url, max_bytes=4_500_000, same_host=True))
    except (ValueError, OSError):
        return ""


def matches_company(name, url, body):
    """An explicit domain hint never substitutes for checking the original page."""
    company = key(name)
    domain = key(host(url).split(".")[0])
    if len(company) < 3 or len(domain) < 3 or company not in key(body):
        return False
    return company in domain or domain in company or any(
        len(w) >= 5 and w.lower() in domain for w in re.findall(r"[a-zA-Z]+", name)
        if w.lower() not in ("foods", "group", "company", "international", "limited", "trading", "global", "supply", "america"))


def locate(name):
    normalized = key(name)
    if len(normalized) < 3 or not re.fullmatch(r"[\w .,'&()-]{3,100}", name):
        return ""
    for q in (f'"{name}"', normalized):
        try:
            hits = web.search(q, 12)
        except (OSError, ValueError):
            continue
        for url, _ in hits:
            if not site_url(url):
                continue
            root = urljoin(url, "/")
            label = key(host(root).split(".")[0])
            if len(label) < 4 or not (normalized in label or label in normalized):
                continue
            if matches_company(name, root, plain(read(root))):
                return root
    return ""


def evidence(body, terms):
    """Require Korea wording in the same sentence or product specification."""
    matchers = [re.compile(r"(?<!\w)" + re.escape(t) + r"s?(?!\w)", re.I) for t in terms]
    best = None
    for sentence in SENTENCE.split(body):
        for i, pattern in enumerate(matchers):
            hit = pattern.search(sentence)
            if not hit:
                continue
            passage = sentence[max(0, hit.start() - 145):hit.end() + 160].strip()
            reason = "catalog"
            if not NEGATIVE.search(sentence):
                if SOURCING.search(passage):
                    reason = "sourcing"
                elif ORIGIN.search(passage):
                    reason = "origin_text"
            score = ({"sourcing": 3, "origin_text": 2, "catalog": 1}[reason], -i)
            if not best or score > best[0]:
                best = score, dict(type=reason, term=terms[i], quote=passage.strip())
    return best[1] if best else {}


def product_evidence(url, doc, terms):
    parser = ProductText()
    parser.feed(doc)
    body = " ".join(t for t in parser.parts if "@" not in t and len(t) < 2500)
    # Whitespace around block separators comes from joining inline nodes.
    body = re.sub(r"\s*\n\s*", "\n", body)
    result = evidence(body, terms)
    if not result or not PRODUCT_PATH.search(url):
        return result
    title = re.search(r"<title[^>]*>(.*?)</title>", doc, re.I | re.S)
    title_text = unescape(title[1]).split("|")[0].strip() if title else ""
    if not re.fullmatch(r"[\w &()+,.'’%/-]{3,80}", title_text):
        return result
    title_match = evidence(title_text, terms)
    if not title_match:
        return result
    # Check the same title appears in the product heading before using standalone fields.
    lines = [s.strip() for s in body.splitlines() if s.strip()]
    heading = re.search(r"<h1(?:\s[^>]*)?>(.*?)</h1>", doc, re.I | re.S)
    if not heading or key(plain(heading[1])) != key(title_text):
        return result
    if title_text not in lines:
        return result
    start = lines.index(title_text)
    details = []
    for line in lines[start + 1:]:
        if OTHER_PRODUCTS.search(line):
            break
        details.append(line)
    result = evidence("\n".join([title_text, *details]), terms)
    result["title"] = title_text
    if result["type"] != "catalog":
        return result
    for i, field in enumerate(details):
        field = field.rstrip(".")
        if ORIGIN_LABEL.fullmatch(field) and i + 1 < len(details) and KOREA_VALUE.fullmatch(details[i + 1].rstrip(".")):
            field += " " + details[i + 1].rstrip(".")
        if ORIGIN.fullmatch(field) and not NEGATIVE.search(field):
            return dict(type="origin_text", term=title_match["term"], title=title_text,
                        quote=title_text + " … " + field)
    return result


def verified_office(website, office, terms):
    """A separate parent site must explicitly name the store and link to its domain."""
    brand = host(website).split(".")[0]
    if len(brand) < 4:
        return False
    for url in office:
        doc = read(url)
        text = plain(doc)
        links = web.Links()
        links.feed(doc)
        if brand in key(text) and evidence(text, terms) and any(
            site_url(target) and host(target) == host(website) for target in links.links
        ):
            return True
    return False


def catalog(company, website, pages, terms):
    home = read(website)
    if not home or not matches_company(company, website, plain(home)):
        return {}, ["회사명과 홈페이지를 대조하지 못했습니다."]
    links = web.Links()
    links.feed(home)
    choices = list(pages)
    for path, text in links.links.items():
        label = (" ".join(text) + " " + path).replace("-", " ")
        if LINKS.search(label) or any(term.lower() in label.lower() for term in terms):
            choices.append(urljoin(website, path))
    urls = [u for u in dict.fromkeys(choices) if u != website and site_url(u) and host(u) == host(website)][:5]
    with ThreadPoolExecutor(3) as pool:
        pages = [(website, home), *zip(urls, pool.map(read, urls))]
    results = []
    for url, doc in pages:
        match = product_evidence(url, doc, terms)
        if match:
            results.append(dict(url=url, **match))
    warnings = ["취급 제품 페이지 일부를 열지 못했습니다."] if any(not doc for _, doc in pages) else []
    best = max(results, key=lambda item: {"sourcing": 3, "origin_text": 2, "catalog": 1}[item["type"]], default={})
    return best, warnings
