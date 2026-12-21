"""Find Korean-origin goods and Korea-to-US shipments in public bills of lading."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import unescape
import re
from urllib.parse import urlsplit

import radar_web


_TABLE = re.compile(r"<table\b[^>]*>(.*?)</table>", re.I | re.S)
_ROW = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.I | re.S)
_CELL = re.compile(r"<t[dh]\b([^>]*)>(.*?)</t[dh]>", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")
_HIDDEN = re.compile(r"\b(?:blur|d-none|visually-hidden)\b|\bhidden\b|display\s*:\s*none", re.I)
_COUNTRY = re.compile(r"\b(?:SOUTH KOREA|REPUBLIC OF KOREA)\b|\b(?:BUSAN|PUSAN|KWANGYANG|GWANGYANG|INCHEON|ULSAN)\s*,?\s*KOREA\b", re.I)
_MARKED = re.compile(r"\b(?:made in\s+(?:south\s+)?korea|country of origin\s*[:=]\s*(?:south korea|republic of korea|KR))\b", re.I)
_PRIVATE = re.compile(r"@|https?://|\b(?:e-?mail|telephone|phone|fax)\s*:|\+?\d[\d.+() -]{7,}\d")
_CARRIER = re.compile(r"\b(?:freight|forwarding|logistics|customs broker|shipping lines?|transit|NVOCC)\b", re.I)
_OTHER_KOREA = re.compile(r"\b(?:north korea|democratic people.s republic of korea|DPRK)\b", re.I)
_NAV = {"terms-of-use", "privacy-policy", "search", "login", "register", "plans", "contact"}


def _source(url):
    if not isinstance(url, str) or not radar_web.public_url(url):
        return ""
    parts = urlsplit(url)
    if parts.netloc.casefold() not in {"www.importinfo.com", "importinfo.com"}:
        return ""
    path = parts.path.rstrip("/")
    if not re.fullmatch(r"/(?:[a-z0-9]+(?:-[a-z0-9]+)+|manifest/[0-9]{8,20})", path):
        return ""
    if path[1:] in _NAV:
        return ""
    return "https://www.importinfo.com" + path


def _plain(value):
    return " ".join(unescape(_TAG.sub(" ", value)).split())


def _tokens(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.casefold()))


def _matches(product, terms):
    normalized = f" {_tokens(product)} "
    return any(f" {_tokens(term)} " in normalized for term in terms)


def _row(company, product, shipped, arrival, url, terms, as_of, *,
         shipper="", mark="", country="US"):
    try:
        when = date.fromisoformat(arrival)
    except (ValueError, TypeError):
        return None
    if (when > as_of or (as_of - when).days > 730 or not _matches(product, terms)
            or not re.fullmatch(r"[A-Z]{2}", country) or country == "KR"
            or not 3 <= len(company) <= 140 or not re.search(r"[A-Za-z]{2}", company)
            or company.upper() in {"N/A", "SAME", "TO ORDER", "SAME AS CONSIGNEE", "CONSIGNEE"}
            or _CARRIER.search(company) or _PRIVATE.search(company + " " + product)
            or _OTHER_KOREA.search(shipped + " " + mark)):
        return None
    explicit = _MARKED.search(mark)
    if not explicit and not _COUNTRY.search(shipped):
        return None
    product = product[:240]
    quote = f"{company} · {product} · {arrival}"
    if _COUNTRY.search(shipped):
        quote += f" · {shipped}"
    if explicit:
        quote += f" · {explicit[0]}"
    record = dict(company=company, country=country, product=product, date=arrival,
                  evidence_url=url, quote=quote, origin="marked_kr" if explicit else "shipped_kr")
    if 2 <= len(shipper) <= 140 and not _PRIVATE.search(shipper):
        record["shipper"] = shipper
    return record


def parse_importinfo(page, url, terms, as_of):
    """Use only visible public data and bind a Korean mark to its own cargo."""
    url = _source(url)
    if not url:
        return []
    records, detail = [], {}
    after_consignee = False
    for body in _TABLE.findall(page):
        table = [[_plain(value) if not _HIDDEN.search(attrs) else ""
                  for attrs, value in _CELL.findall(row)] for row in _ROW.findall(body)]
        if not table or not table[0]:
            continue
        headers = table[0]
        required = {"Arrival Date", "Foreign Port", "US Port", "Consignee", "Commodity"}
        if required.issubset(headers):
            for values in table[1:]:
                if len(values) != len(headers):
                    continue
                cells = dict(zip(headers, values))
                if not cells["US Port"]:
                    continue
                hit = _row(cells["Consignee"], cells["Commodity"], cells["Foreign Port"],
                           cells["Arrival Date"], url, terms, as_of, shipper=cells.get("Shipper", ""))
                if hit:
                    records.append(hit)
            continue
        section = {cells[0]: cells[1] for cells in table if len(cells) == 2}
        if "Master BOL #" in section:
            # Sections on a manifest can describe more than one bill. Never mix them.
            detail = {k: detail[k] for k in ("Actual Arrival Date",) if k in detail and not after_consignee}
            after_consignee = False
        if "Actual Arrival Date" in section:
            if after_consignee:
                detail = {}
                after_consignee = False
            detail["Actual Arrival Date"] = section["Actual Arrival Date"]
        if "Foreign Port of Lading" in section:
            detail.update({k: section.get(k, "") for k in ("Foreign Port of Lading", "Commodity Description", "Port of Unlading")})
        if "Shipper Name" in section:
            detail["Shipper Name"] = section["Shipper Name"]
        if "Consignee Name" in section and not after_consignee:
            after_consignee = True
            detail["Consignee Name"] = section["Consignee Name"]
            detail["country"] = section.get("Country Code") or ("US" if detail.get("Port of Unlading") else "")
            hit = _detail_row(detail, "", "", url, terms, as_of)
            if hit:
                records.append(hit)
        if after_consignee:
            for label, product in section.items():
                if m := re.fullmatch(r"Cargo Description (\d+)", label):
                    hit = _detail_row(detail, product, section.get("Marks and Numbers " + m[1], ""), url, terms, as_of)
                    if hit:
                        records.append(hit)
    return records


def _detail_row(detail, product, mark, url, terms, as_of):
    return _row(detail["Consignee Name"], product or detail.get("Commodity Description", ""),
                detail.get("Foreign Port of Lading", ""), detail.get("Actual Arrival Date", ""),
                url, terms, as_of, shipper=detail.get("Shipper Name", ""), mark=mark,
                country=detail["country"])


def collect(terms: list[str], limit: int, as_of: date, urls=()):
    """Read ImportInfo's public sample and history, plus links found by the current agent."""
    terms = list(dict.fromkeys(" ".join(t.split()) for t in terms if isinstance(t, str)
                  and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 &()/-]{1,69}", " ".join(t.split()))))[:4]
    if not terms or limit < 1:
        return [], []
    links = dict.fromkeys(u for url in urls if (u := _source(url)))
    warnings = []
    queries = [f"site:importinfo.com {term} Korea" for term in terms[:3]]
    queries.append(f'site:importinfo.com "{terms[0]}" consignee')
    with ThreadPoolExecutor(max_workers=4) as pool:
        def lookup(query):
            try:
                return radar_web.search(query, 18)
            except (OSError, ValueError):
                return None

        for found in pool.map(lookup, queries):
            if found is None:
                warnings.append("공개 선적자료 검색 일부를 읽지 못했습니다.")
                continue
            links.update(dict.fromkeys(u for url, _ in found if (u := _source(url))))

    best = {}
    for url in list(links)[:7]:
        try:
            page = radar_web.text(radar_web.fetch(url, max_bytes=2_000_000, same_host=True))
            records = parse_importinfo(page, url, terms, as_of)
        except (OSError, ValueError) as exc:
            if str(exc) in {"HTTP 401", "HTTP 403", "HTTP 429"}:
                warnings.append("ImportInfo가 추가 열람을 제한했습니다. 이미 확인한 공개 기록만 사용합니다.")
                break
            warnings.append("공개 선적 원문 일부를 열지 못했습니다.")
            continue
        for record in records:
            identity = (re.sub(r"\W+", "", record["company"].casefold()), record["country"])
            previous = best.get(identity)
            priority = (record["origin"] == "marked_kr", record["date"])
            if not previous or priority > (previous["origin"] == "marked_kr", previous["date"]):
                best[identity] = record
    rows = sorted(best.values(), key=lambda r: (r["origin"] == "marked_kr", r["date"]), reverse=True)
    return rows[:limit], list(dict.fromkeys(warnings))
