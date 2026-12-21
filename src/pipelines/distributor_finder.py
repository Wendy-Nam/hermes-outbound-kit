#!/usr/bin/env python3
"""distributor_finder.py — Overseas distributor / master importer / reseller prospecting pipeline.

Zero external dependencies (Python 3.11+ stdlib).
Features:
1. Extract local distributors from competitor/peer 'Where to Buy / Distributors / Partners' web pages
   (respects 401/403/429 without bypassing) and trade-show exhibitor CSV/JSON lists.
2. Dedicated 4-axis distributor scoring (Product Category Fit 35 + Target Country Coverage 25
   + Distributor/Channel Type & Portfolio 25 + Certifications/B2B Infrastructure 15) + optional Jev.
3. Native multi-language distributor outreach sequences (English, Japanese, German, Korean) —
   written natively per locale (not awkward literal translation) and linted via copy_guard.py.
4. Obsidian Vault export (vault/Distributors/Pipeline.md + Candidates/<country>-<company>.md).
"""
from __future__ import annotations
from pathlib import Path as _BootPath
import sys as _boot_sys
if str(_BootPath(__file__).resolve().parents[2]) not in _boot_sys.path:
    _boot_sys.path.insert(0, str(_BootPath(__file__).resolve().parents[2]))
import src as _src_bootstrap  # noqa: E402,F401

import argparse
from note_revisions import save_vault_note, vault_directory
import csv
from datetime import date
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from typing import Any
import urllib.parse

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import copy_guard  # noqa: E402
from draft_inputs import draft_denied, draft_home  # noqa: E402
import profile_presets  # noqa: E402
import sources  # noqa: E402
import web_extract  # noqa: E402

COUNTRY_ALIASES: dict[str, tuple[str, ...]] = {
    "US": ("united states", "usa", "u.s.a", "u.s.", "north america", "california", "new york", "texas", "미국"),
    "DE": ("germany", "deutschland", "munich", "berlin", "frankfurt", "hamburg", "독일"),
    "JP": ("japan", "tokyo", "osaka", "nagoya", "日本", "東京", "大阪", "일본"),
    "UK": ("united kingdom", "uk", "london", "england", "britain", "영국"),
    "FR": ("france", "paris", "lyon", "프랑스"),
    "NL": ("netherlands", "holland", "amsterdam", "rotterdam", "네덜란드"),
    "SG": ("singapore", "싱가포르"),
    "VN": ("vietnam", "ho chi minh", "hanoi", "베트남"),
    "TH": ("thailand", "bangkok", "태국"),
    "ID": ("indonesia", "jakarta", "인도네시아"),
    "AU": ("australia", "sydney", "melbourne", "호주"),
    "AE": ("uae", "dubai", "abu dhabi", "middle east", "두바이", "아랍에미리트"),
    "CA": ("canada", "toronto", "vancouver", "캐나다"),
    "EU": ("europe", "eu", "dach", "benelux", "nordics", "유럽"),
}

DISTRIBUTOR_ROLE_RX = re.compile(
    r"(distributor|importer|wholesale|authorized\s+dealer|master\s+distributor|reseller|"
    r"stockist|trading\s+co|agent|channel\s+partner|value[- ]added\s+reseller|var\b|"
    r"代理店|販売代理|輸入|商社|händler|vertrieb|großhandel|대리점|총판|수입상|유통사)",
    re.I,
)
CERT_INFRA_RX = re.compile(
    r"(ce\b|fda\b|pmda\b|iso\s*13485|iso\s*9001|gmp\b|rohs|ul\b|cold\s*chain|"
    r"warehouse|service\s*center|after[- ]sales|warranty|showroom|b2b\s*portal|customs|exhibitor|booth)",
    re.I,
)
ROLE_EMAIL_RX = re.compile(
    r"\b(?:info|sales|contact|hello|partner|partners|export|import|inquiry|enquiry|business|distribution)@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    re.I,
)


def _detect_country(text: str) -> str:
    low = (text or "").casefold()
    for code, aliases in COUNTRY_ALIASES.items():
        if any(a in low for a in aliases):
            return code
    return "UNKNOWN"


class _DistributorHTMLParser(HTMLParser):
    """Extract structured candidate blocks (cards, table rows, list items) with links and text."""

    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self._skip = 0
        self._in_block = 0
        self._block_tag = ""
        self._text_parts: list[str] = []
        self._links: list[str] = []
        self._headings: list[str] = []
        self._in_heading = False
        self._heading_buf: list[str] = []
        self.blocks: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg"):
            self._skip += 1
            return
        if self._skip:
            return
        attr = dict(attrs)
        cls = (attr.get("class") or "").lower()
        is_card = (
            t in ("tr", "li", "article")
            or (t in ("div", "section") and any(k in cls for k in ("distributor", "partner", "dealer", "exhibitor", "card", "item", "company")))
        )
        if is_card and self._in_block == 0:
            self._in_block = 1
            self._block_tag = t
            self._text_parts = []
            self._links = []
            self._headings = []
        elif self._in_block > 0 and t == self._block_tag:
            self._in_block += 1

        if self._in_block > 0:
            if t in ("h1", "h2", "h3", "h4", "strong", "b"):
                self._in_heading = True
                self._heading_buf = []
            if t == "a" and attr.get("href"):
                href = urllib.parse.urljoin(self.base_url, attr["href"].strip())
                if href.startswith(("http://", "https://")):
                    self._links.append(href)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg") and self._skip:
            self._skip -= 1
            return
        if self._skip:
            return
        if self._in_heading and t in ("h1", "h2", "h3", "h4", "strong", "b"):
            self._in_heading = False
            h = sources.clean_text(" ".join(self._heading_buf))
            if 2 <= len(h) <= 120:
                self._headings.append(h)
        if self._in_block > 0 and t == self._block_tag:
            self._in_block -= 1
            if self._in_block == 0:
                text = sources.clean_text(" ".join(self._text_parts))
                if 15 <= len(text) <= 2000:
                    self.blocks.append({
                        "headings": self._headings[:3],
                        "text": text,
                        "links": list(dict.fromkeys(self._links))[:5],
                    })

    def handle_data(self, data: str) -> None:
        if self._skip or self._in_block <= 0:
            return
        s = data.strip()
        if not s:
            return
        self._text_parts.append(s)
        if self._in_heading:
            self._heading_buf.append(s)


def extract_distributors_from_html(
    raw_html: bytes | str,
    source_url: str,
    *,
    target_countries: list[str] | None = None,
    competitor_brand: str = "",
) -> list[dict[str, Any]]:
    """Parse a competitor 'Where to Buy / Distributors' or exhibitor HTML page into candidate records."""
    html_text = raw_html.decode("utf-8", errors="replace") if isinstance(raw_html, bytes) else raw_html
    parser = _DistributorHTMLParser(source_url)
    parser.feed(html_text)

    source_host = (urllib.parse.urlsplit(source_url).hostname or "").lower()
    want_countries = {c.strip().upper() for c in (target_countries or []) if c.strip()}
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()

    for blk in parser.blocks:
        text = blk["text"]
        ext_links = [
            u for u in blk["links"]
            if (urllib.parse.urlsplit(u).hostname or "").lower() != source_host
        ]
        # Require either an external company website, a role email, a country cue, or distributor keyword
        country = _detect_country(text)
        emails = ROLE_EMAIL_RX.findall(text)
        has_signal = bool(ext_links or emails or country != "UNKNOWN" or DISTRIBUTOR_ROLE_RX.search(text))
        if not has_signal:
            continue
        company = blk["headings"][0] if blk["headings"] else text.split("|")[0].split("—")[0].split("-")[0].strip()[:80]
        if not company or len(company) < 2:
            continue
        ckey = sources._norm_company_key(company)
        if not ckey or ckey in seen:
            continue
        if want_countries and country != "UNKNOWN" and country not in want_countries:
            continue
        seen.add(ckey)
        candidates.append({
            "company": company[:160],
            "company_key": ckey,
            "country": country,
            "website": ext_links[0] if ext_links else "",
            "public_contact_email": emails[0] if emails else "",
            "brands_carried": [competitor_brand] if competitor_brand else [],
            "categories": [],
            "description": text[:800],
            "source_url": source_url,
            "source_type": "distributor_page",
        })
    return candidates


def fetch_distributor_pages(
    urls: list[str],
    *,
    target_countries: list[str] | None = None,
    competitor_brand: str = "",
    render_js: bool = False,
    home: str | Path | None = None,
    opener=None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Fetch public distributor/exhibitor pages respectfully (never bypass 401/403/429)."""
    all_items: list[dict[str, Any]] = []
    errors: list[str] = []
    seen: set[str] = set()
    for url in urls:
        u = url.strip()
        if not u:
            continue
        status, raw, err = sources.fetch_bytes(u, "distributor-page", timeout=20, opener=opener)
        if status != "ok" or not raw:
            errors.append(f"{u}: {status} ({err or 'fetch failed'})")
            continue
        parsed = extract_distributors_from_html(
            raw, u, target_countries=target_countries, competitor_brand=competitor_brand
        )
        if render_js or (not parsed and web_extract.looks_like_js_shell(raw)):
            rendered = web_extract.render_js_page(
                u, home=home, formats=("html", "markdown"), opener=opener
            )
            if rendered.get("status") == "ok":
                fc_html = rendered.get("html") or ""
                if not fc_html and rendered.get("markdown"):
                    lines = [f"<p>{line}</p>" for line in rendered["markdown"].splitlines() if line.strip()]
                    fc_html = "<html><body>" + "\n".join(lines) + "</body></html>"
                if fc_html:
                    parsed = extract_distributors_from_html(
                        fc_html, u, target_countries=target_countries, competitor_brand=competitor_brand
                    )
            elif rendered.get("status") in ("missing_key", "js_renderer_unavailable") and not parsed:
                errors.append(f"{u}: js_shell_detected ({rendered.get('hint') or 'Crawl4AI 또는 FIRECRAWL_API_KEY 필요'})")
        for item in parsed:
            if item["company_key"] not in seen:
                seen.add(item["company_key"])
                all_items.append(item)
    return all_items, errors


def _reviewed_candidates(report: dict[str, Any], mode: str) -> list[dict[str, Any]]:
    from world import COLLECT, check_row
    from world_eu import EEN, EEN_PATH
    from world_report import valid_source

    if report.get("review_state") != "reviewed":
        raise ValueError("검토를 마친 해외 조사 JSON을 넣으세요. overseas discover --review와 --keep을 사용하세요.")
    channels = report.get("channels")
    if not isinstance(channels, list):
        raise ValueError("해외 조사 JSON의 channels는 목록이어야 합니다.")

    accepted_roles = {"distributor", "partner"} if mode == "distributor" else {"buyer"}
    if mode == "een_inquiry":
        accepted_roles = {"anonymous"}
    candidates = []
    today = date.today()
    for channel in channels:
        if not isinstance(channel, dict):
            raise ValueError("해외 조사 채널의 형식이 올바르지 않습니다.")
        key = channel.get("id")
        countries = channel.get("countries")
        rows = channel.get("rows")
        if not isinstance(key, str) or key not in COLLECT or not isinstance(countries, list) or not isinstance(rows, list):
            raise ValueError("해외 조사 채널 또는 결과 목록의 형식이 올바르지 않습니다.")
        for row in rows:
            record = check_row(row, key, countries, today, (), ())
            if not record:
                raise ValueError("해외 조사 결과의 회사·역할·날짜·원문 주소를 확인하세요.")
            if record["status"] == "closed" or record["role"] not in accepted_roles:
                continue
            if mode == "een_inquiry":
                if key != "een" or not record.get("deadline") or not record.get("date"):
                    continue
                if not re.fullmatch(re.escape(EEN) + EEN_PATH, record["evidence_url"]):
                    continue
                if not re.fullmatch(r"익명 기업 \([A-Z]{2}" + re.escape(record["country"]) + r"\d{10,}\)", record["company"]):
                    continue
            candidates.append({
                "company": record["company"],
                "country": record["country"],
                "description": record["quote"],
                "source_url": record["evidence_url"],
                "source_type": "reviewed_overseas_report",
                "role": record["role"],
                "next_step": record["next_step"],
                "review_notes": sources.clean_text(row.get("fit")),
                "supplemental_url": row["supplemental_url"] if valid_source(row.get("supplemental_url")) else "",
                "supplemental_quote": sources.clean_text(row.get("supplemental_quote")),
                "channel": key,
            })
    return candidates


def import_distributors_file(
    path: str | Path,
    *,
    target_countries: list[str] | None = None,
    mode: str = "distributor",
) -> list[dict[str, Any]]:
    """Import optional reviewed discovery output or a supported candidate list."""
    target = Path(path).expanduser().absolute()
    if target.is_symlink() or not target.is_file():
        raise ValueError(f"읽을 수 있는 파일이 아닙니다: {path}")
    reviewed = False
    if target.suffix.lower() == ".json":
        raw = json.loads(target.read_text(encoding="utf-8-sig"))
        if isinstance(raw, dict) and "channels" in raw:
            rows = _reviewed_candidates(raw, mode)
            reviewed = True
        else:
            rows = raw.get("items") if isinstance(raw, dict) else raw
            if not isinstance(rows, list) or any(
                not isinstance(row, dict)
                or not any(sources.clean_text(row.get(key)) for key in ("company", "Company", "Exhibitor", "name", "Name"))
                for row in rows
            ):
                raise ValueError("해외 업체 JSON은 회사명 필드가 있는 목록, items 목록 또는 검토를 마친 해외 조사 결과여야 합니다.")
    else:
        with target.open("r", encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))

    want_countries = {c.strip().upper() for c in (target_countries or []) if c.strip()}
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        company = sources.clean_text(
            row.get("company") or row.get("Company") or row.get("Exhibitor") or row.get("name") or row.get("Name") or ""
        )
        if not company:
            continue
        ckey = sources._norm_company_key(company)
        if not ckey or ckey in seen:
            continue
        raw_country = sources.clean_text(row.get("country") or row.get("Country") or row.get("Region") or "")
        country = raw_country.upper() if len(raw_country) == 2 and raw_country.isalpha() else _detect_country(
            f"{raw_country} {row.get('description') or ''} {row.get('Location') or ''}"
        )
        if want_countries and country != "UNKNOWN" and country not in want_countries:
            continue
        seen.add(ckey)
        brands = profile_presets.split_terms(row.get("brands") or row.get("Brands") or row.get("brands_carried") or "")
        cats = profile_presets.split_terms(row.get("category") or row.get("Category") or row.get("Products") or row.get("categories") or "")
        desc = sources.clean_text(row.get("description") or row.get("Description") or row.get("Notes") or "")
        booth = sources.clean_text(row.get("booth") or row.get("Booth") or "")
        if booth:
            desc = f"Exhibitor Booth {booth}. {desc}".strip()
        email_raw = sources.clean_text(row.get("email") or row.get("Email") or "")
        pub_email = email_raw if ROLE_EMAIL_RX.fullmatch(email_raw) else ""
        out.append({
            "company": company[:160],
            "company_key": ckey,
            "country": country,
            "website": sources.clean_text(row.get("website") or row.get("Website") or row.get("url") or "")[:300],
            "public_contact_email": pub_email,
            "brands_carried": brands,
            "categories": cats,
            "description": desc[:1000],
            "source_url": sources.clean_text(row.get("source_url") or str(target.name)),
            "source_type": "reviewed_overseas_report" if reviewed else "exhibitor_or_directory_file",
            **({key: row[key] for key in ("role", "next_step", "review_notes", "supplemental_url",
                                         "supplemental_quote", "channel")} if reviewed else {}),
        })
    return out


# ---------------------------------------------------------------------------
# 2. Dedicated 4-Axis Distributor Scoring
# ---------------------------------------------------------------------------

def score_distributor(
    cand: dict[str, Any],
    *,
    product_keywords: list[str],
    target_countries: list[str] | None = None,
    competitor_brands: list[str] | None = None,
    required_certs: list[str] | None = None,
) -> dict[str, Any]:
    """Score an overseas distributor candidate on 4 domain-specific axes (total 100)."""
    blob = " ".join([
        cand.get("company", ""),
        cand.get("country", ""),
        " ".join(cand.get("categories") or []),
        " ".join(cand.get("brands_carried") or []),
        cand.get("description", ""),
        cand.get("supplemental_quote", ""),
    ])
    low = blob.casefold()

    # Axis 1: Product category alignment (0..35)
    kw_hits = [k for k in product_keywords if k.strip() and k.casefold() in low]
    cat_score = min(35, len(kw_hits) * 12) if kw_hits else 0

    # Axis 2: Target country coverage (0..25)
    wants = {c.strip().upper() for c in (target_countries or []) if c.strip()}
    country = (cand.get("country") or "UNKNOWN").upper()
    if not wants:
        country_score = 20 if country != "UNKNOWN" else 10
    elif country in wants:
        country_score = 25
    elif country == "EU" and any(c in wants for c in ("DE", "FR", "NL", "UK", "EU")):
        country_score = 20
    else:
        country_score = 0

    # Axis 3: Distributor/Importer model & brand portfolio (0..25)
    role_matches = DISTRIBUTOR_ROLE_RX.findall(blob)
    implementation_partner = cand.get("channel") == "shopify" and cand.get("role") == "partner"
    role_score = 18 if role_matches or cand.get("role") == "distributor" or implementation_partner else 6
    comp_carried = [
        b for b in (competitor_brands or [])
        if b.strip() and b.casefold() in low
    ]
    if comp_carried:
        role_score = min(25, role_score + 7)  # Proven buyer of same category (note exclusivity risk!)
    elif cand.get("brands_carried"):
        role_score = min(25, role_score + 5)

    # Axis 4: Certifications / B2B distribution infrastructure (0..15)
    cert_hits = CERT_INFRA_RX.findall(blob)
    req_hits = [c for c in (required_certs or []) if c.strip() and c.casefold() in low]
    infra_score = min(15, len(set(x.lower() for x in cert_hits)) * 5 + len(req_hits) * 5)

    total = cat_score + country_score + role_score + infra_score
    role_label = "구축 협력" if implementation_partner else "대리점"
    tier = f"최우선 {role_label}(A)" if total >= 70 else (f"유망 {role_label}(B)" if total >= 45 else "추가 확인(C)")

    notes: list[str] = []
    if kw_hits:
        notes.append(f"품목 일치({', '.join(kw_hits[:3])})")
    if comp_carried:
        notes.append(f"경쟁/유사 브랜드 취급({', '.join(comp_carried[:2])}) — 독점 계약 여부 확인 필요")
    if cert_hits:
        notes.append(f"유통/인증 단서({', '.join(list(dict.fromkeys(cert_hits))[:3])})")

    return {
        "total": total,
        "tier": tier,
        "breakdown": {
            "category_fit": cat_score,
            "country_fit": country_score,
            "channel_portfolio": role_score,
            "cert_infra": infra_score,
        },
        "matched_keywords": kw_hits[:6],
        "competitor_brands_detected": comp_carried,
        "notes": notes or ["기본 후보 — 웹사이트 취급 품목 수동 확인 권장"],
    }


END_USER_SIZE_RX = re.compile(
    r"(enterprise|public|listed|fortune|global|series\s*[a-d]|factory|plant|hospital|clinic|"
    r"headquarters|employees|\b[1-9][0-9]{2,}\s*(?:employees|staff|people))",
    re.I,
)
END_USER_TIMING_RX = re.compile(
    r"(hiring|careers|open\s+roles|expansion|new\s+plant|new\s+facility|raised|series\s*[a-d]|"
    r"exhibitor|booth|launching|migration|digital\s+transformation|automation|compliance|soc2|gdpr|iso)",
    re.I,
)


def score_end_user(
    cand: dict[str, Any],
    *,
    product_keywords: list[str],
    target_countries: list[str] | None = None,
    competitor_brands: list[str] | None = None,
    required_certs: list[str] | None = None,
) -> dict[str, Any]:
    """Score an overseas direct B2B end-user company on 4 axes (total 100)."""
    blob = " ".join([
        cand.get("company", ""),
        cand.get("country", ""),
        " ".join(cand.get("categories") or []),
        " ".join(cand.get("brands_carried") or []),
        cand.get("description", ""),
    ])
    low = blob.casefold()

    # Axis 1: Industry / use-case fit (0..35)
    kw_hits = [k for k in product_keywords if k.strip() and k.casefold() in low]
    usecase_score = min(35, len(kw_hits) * 12) if kw_hits else 0

    # Axis 2: Target country coverage (0..20)
    wants = {c.strip().upper() for c in (target_countries or []) if c.strip()}
    country = (cand.get("country") or "UNKNOWN").upper()
    if not wants:
        country_score = 16 if country != "UNKNOWN" else 8
    elif country in wants:
        country_score = 20
    elif country == "EU" and any(c in wants for c in ("DE", "FR", "NL", "UK", "EU")):
        country_score = 16
    else:
        country_score = 0

    # Axis 3: End-user scale & tech/operations readiness (0..30)
    stacks = sources.extract_tech_stack(blob) or []
    size_hits = END_USER_SIZE_RX.findall(blob)
    is_pure_reseller = bool(DISTRIBUTOR_ROLE_RX.search(blob)) and not bool(size_hits)
    readiness = min(15, len(stacks) * 5) + (15 if size_hits else 6)
    if is_pure_reseller:
        readiness = max(0, readiness - 10)

    # Axis 4: Buying/timing signals & compliance cues (0..15)
    timing_hits = END_USER_TIMING_RX.findall(blob)
    req_hits = [c for c in (required_certs or []) if c.strip() and c.casefold() in low]
    comp_hits = [b for b in (competitor_brands or []) if b.strip() and b.casefold() in low]
    timing_score = min(15, len(set(x.lower() for x in timing_hits)) * 5 + len(req_hits) * 5 + len(comp_hits) * 5)

    total = usecase_score + country_score + readiness + timing_score
    tier = "최우선 엔드유저(A)" if total >= 70 else ("유망 엔드유저(B)" if total >= 45 else "추가 확인(C)")

    notes: list[str] = []
    if kw_hits:
        notes.append(f"도메인 일치({', '.join(kw_hits[:3])})")
    if stacks:
        notes.append(f"감지 스택/도구({', '.join(stacks[:4])})")
    if comp_hits:
        notes.append(f"경쟁 제품 사용 단서({', '.join(comp_hits[:2])}) — 교체/보완 포인트 확인")
    if is_pure_reseller:
        notes.append("유통사/대리점 성향 강함 — 엔드유저 직접 영업 대상인지 확인 필요")

    return {
        "total": total,
        "tier": tier,
        "breakdown": {
            "usecase_fit": usecase_score,
            "country_fit": country_score,
            "scale_tech_readiness": readiness,
            "timing_signal": timing_score,
        },
        "matched_keywords": kw_hits[:6],
        "detected_stack": stacks[:8],
        "competitor_brands_detected": comp_hits,
        "notes": notes or ["기본 후보 — 의사결정자(VP/Head/Director) LinkedIn 소싱 권장"],
    }


# ---------------------------------------------------------------------------
# 3. Native Multi-Language Outreach Sequences (Distributor & Direct B2B End-User)
# ---------------------------------------------------------------------------

def _default_locale_for_country(country: str) -> str:
    c = (country or "").upper()
    if c == "JP":
        return "ja"
    if c == "DE":
        return "de"
    if c == "KR":
        return "ko"
    return "en"


# Keep the product wording separate from the templates. Only the sender supplies product facts.
_OUTREACH_TEMPLATES = {
    "en": {
        "greeting": "Hi {company} team,",
        "end_user": ("Question about {product}", "Would it make sense to discuss whether {product} could fit your work?"),
        "distributor": ("Distribution inquiry about {product}", "Would you be open to discussing whether {product} could fit your portfolio?"),
        "shopify_partner": (
            "Shopify app implementation partnership",
            "I found your team in Shopify’s Partner Directory.",
            "Would you be open to evaluating our {product} for an upcoming client build?",
            "I’m following up about our {product}. Who on your team evaluates apps for Shopify client projects?",
        ),
        "followup": "I'm following up on my note about our {product}. Could you point me to the person who reviews this?",
        "closing": "Best,",
    },
    "ja": {
        "greeting": "{company} ご担当者様",
        "end_user": ("{product}についてのご相談", "{product}が業務に合うか、一度お話を伺ってもよろしいでしょうか。"),
        "distributor": ("{product}の取り扱いについて", "{product}のお取り扱いについて、ご相談できる余地はございますか。"),
        "shopify_partner": (
            "Shopifyアプリ導入での協業について",
            "Shopify パートナーディレクトリで貴社のサービスを拝見しました。",
            "次回のShopify構築案件で{product}の導入をご検討いただける機会はありますか。",
            "先日ご連絡した{product}について、Shopifyアプリの選定をご担当の方におつなぎいただけますか。",
        ),
        "followup": "先日ご連絡した{product}について、ご担当の窓口をご教示いただけますでしょうか。",
        "closing": "どうぞよろしくお願いいたします。",
    },
    "de": {
        "greeting": "Guten Tag an das Team von {company},",
        "end_user": ("Frage zu {product}", "Hätten Sie Interesse an einem Gespräch darüber, ob {product} zu Ihren Abläufen passt?"),
        "distributor": ("Vertriebsanfrage zu {product}", "Wären Sie offen für ein Gespräch darüber, ob {product} in Ihr Portfolio passt?"),
        "shopify_partner": (
            "Partnerschaft für Shopify-Implementierungen",
            "Ich bin im Shopify-Partnerverzeichnis auf Ihr Team aufmerksam geworden.",
            "Wären Sie offen dafür, {product} für ein anstehendes Kundenprojekt zu prüfen?",
            "Ich wollte zu meiner Nachricht über {product} nachfragen. Wer wählt bei Ihnen Apps für Shopify-Kundenprojekte aus?",
        ),
        "followup": "Ich wollte zu meiner Nachricht über {product} nachfragen. Wer wäre dafür die richtige Ansprechperson?",
        "closing": "Freundliche Grüße",
    },
    "ko": {
        "greeting": "{company} 담당자님, 안녕하세요.",
        "end_user": ("{product} 관련 문의", "현재 업무에서 {product}를 써볼 여지가 있는지 짧게 이야기 나눌 수 있을까요?"),
        "distributor": ("{product} 유통 협력 문의", "취급하시는 제품군에 {product}도 검토하실 여지가 있을까요?"),
        "shopify_partner": (
            "Shopify 앱 구축 협업 문의",
            "Shopify 파트너 디렉터리에서 하시는 일을 봤습니다.",
            "다음 Shopify 구축 프로젝트에서 {product}도 검토하실 여지가 있을까요?",
            "지난번 문의드린 {product} 건으로 연락드립니다. Shopify 구축에 필요한 앱은 어느 팀에서 검토하시나요?",
        ),
        "followup": "지난번 문의드린 {product} 건으로 한 번 더 연락드립니다. 검토하시는 담당자가 따로 계시면 알려 주실 수 있을까요?",
        "closing": "감사합니다.",
    },
}

_HANGUL = r"[ㄱ-ㆎ가-힣ᄀ-ᇿ]"
_JAPANESE_SCRIPT = r"[ぁ-ヿ㐀-鿿]"


def _draft_sequence(
    cand: dict[str, Any],
    profile: dict[str, Any],
    *,
    mode: str,
    locale: str,
    product_names: dict[str, str] | None,
) -> dict[str, Any]:
    lang = _default_locale_for_country(cand.get("country", "")) if locale == "auto" else locale.lower()
    template = _OUTREACH_TEMPLATES[lang]
    company = sources.clean_text(cand.get("company"))
    product = sources.clean_text((product_names or {}).get(lang) or profile.get("product"))
    sender_name = sources.clean_text(profile.get("sender_name"))
    sender_company = sources.clean_text(profile.get("sender_company"))
    sender_contact = sources.clean_text(profile.get("sender_contact"))

    issues = []
    if not company:
        issues.append("후보 회사 이름을 확인하세요.")
    script = _HANGUL if lang == "ja" else f"{_HANGUL}|{_JAPANESE_SCRIPT}"
    if not product or (lang != "ko" and re.search(script, product)):
        issues.append(f"{lang} 언어로 검토한 제품명을 --product-names 파일에 제공하세요.")
    if any(not v or v in {"Name", "Company", "내 이름", "회사 이름", "내 회사", "내 회사명", "우리 회사"}
           or re.search(r"[\[\]{}<>]", v) for v in (sender_name, sender_company)):
        issues.append("발신자 이름과 발신 회사명을 설정하세요.")

    if issues:
        qa = {"passed": False, "score": 0, "language": lang, "channel": "email", "issues": issues, "warnings": []}
        return {
            "locale": lang,
            "status": "needs_input",
            "subject": "",
            "touch_1": "",
            "touch_2": "",
            "qa_touch_1": qa,
            "qa_touch_2": qa,
        }

    salutation = template["greeting"].format(company=company)
    sign = " · ".join(x for x in (sender_name, sender_company, sender_contact) if x)
    if mode == "distributor" and cand.get("channel") == "shopify":
        subject, source_line, question, followup = (part.format(product=product) for part in template["shopify_partner"])
        question = f"{source_line}\n{question}"
    else:
        subject, question = (part.format(product=product) for part in template[mode])
        followup = template["followup"].format(product=product)
    touch1 = f"{salutation}\n\n{question}\n\n{template['closing']}\n{sign}"
    touch2 = f"{salutation}\n\n{followup}\n\n{template['closing']}\n{sign}"
    qa1 = copy_guard.lint_copy(touch1, subject=subject, language=lang, channel="email", touch_number=1)
    qa2 = copy_guard.lint_copy(touch2, subject=subject, language=lang, channel="email", touch_number=2)
    return {
        "locale": lang,
        "status": "draft",
        "subject": subject,
        "touch_1": touch1,
        "touch_2": touch2,
        "qa_touch_1": qa1,
        "qa_touch_2": qa2,
    }


def draft_end_user_sequence(
    cand: dict[str, Any],
    profile: dict[str, Any],
    *,
    locale: str = "auto",
    product_names: dict[str, str] | None = None,
) -> dict[str, Any]:
    seq = _draft_sequence(cand, profile, mode="end_user", locale=locale, product_names=product_names)
    seq["partner_checklist"] = [
        "실제 사용 부서와 구매 담당자 확인",
        "기존 도구와 필요한 연동·보안 요건 확인",
        "시험 도입 범위와 예산 검토 일정 확인",
    ]
    return seq


def draft_distributor_sequence(
    cand: dict[str, Any],
    profile: dict[str, Any],
    *,
    locale: str = "auto",
    product_names: dict[str, str] | None = None,
) -> dict[str, Any]:
    seq = _draft_sequence(cand, profile, mode="distributor", locale=locale, product_names=product_names)
    if cand.get("channel") == "shopify":
        seq["partner_checklist"] = [
            "실제로 구축하는 Shopify 고객군과 앱 도입 권한 확인",
            "기존 앱과 겹치는 기능, 적용하기 어려운 고객 유형 확인",
            "연동 개발과 설치·운영 지원 범위 확인",
        ]
        return seq
    seq["partner_checklist"] = [
        "취급 제품과 기존 브랜드의 독점 계약 여부 확인",
        "현지 인증이 필요한지와 판매사가 맡는 범위 확인",
        "초기 주문 수량, 판매 조건, 재고·사후 지원 범위 확인",
    ]
    return seq


def export_distributors_to_vault(items: list[dict[str, Any]], vault_dir: str | Path, *, mode: str = "end_user") -> dict[str, Any]:
    target = Path(vault_dir).expanduser().absolute()
    target.mkdir(parents=True, exist_ok=True)
    vault_directory(target)
    vroot = target.resolve()
    folder_name = "Overseas-B2B" if mode == "end_user" else "Distributors"
    d_dir = vroot / folder_name
    c_dir = d_dir / "Candidates"
    vault_directory(d_dir)
    vault_directory(c_dir)
    updates = d_dir / "Updates"
    if updates.exists() or updates.is_symlink():
        vault_directory(updates)

    rows_md: list[str] = []
    for item in items:
        cand = item["candidate"]
        implementation_partner = cand.get("channel") == "shopify" and cand.get("role") == "partner"
        sc = item["score"]
        seq = item["outreach"]
        slug = re.sub(r'[\\/:*?"<>|\s]+', "-", f"{cand['country']}-{cand['company']}").strip("-")[:70]
        note_path = c_dir / f"{slug}.md"
        bd = sc["breakdown"]
        bd_summary = (
            f"도메인 {bd['usecase_fit']}/35 · 국가 {bd['country_fit']}/20 · 규모/스택 {bd['scale_tech_readiness']}/30 · 타이밍 {bd['timing_signal']}/15"
            if mode == "end_user"
            else f"품목 {bd['category_fit']}/35 · 국가 {bd['country_fit']}/25 · 유통/포트폴리오 {bd['channel_portfolio']}/25 · 인증/인프라 {bd['cert_infra']}/15"
        )
        if mode == "end_user":
            account_type, checklist_title = "해외 B2B 엔드유저 직접 영업", "엔드유저 도입 확인 체크리스트"
        elif implementation_partner:
            account_type, checklist_title = "Shopify 구축 협력", "구축 협력 확인 체크리스트"
        else:
            account_type, checklist_title = "해외 대리점·총판 개척", "대리점 파트너 확인 체크리스트"
        if seq["status"] == "needs_input":
            draft_notes = "## 초안 보류\n\n" + "\n".join(f"- {issue}" for issue in seq["qa_touch_1"]["issues"])
        else:
            draft_notes = (
                f"## 1차 제안 초안 (`{seq['locale']}` · QA {seq['qa_touch_1']['score']}점)\n"
                f"**Subject**: `{seq['subject']}`\n\n"
                f"```text\n{seq['touch_1']}\n```\n\n"
                f"## 2차 후속 연락\n\n```text\n{seq['touch_2']}\n```"
            )
        review_context = ""
        if cand.get("review_notes"):
            review_context += f"- **원문 대조 의견**: {cand['review_notes']}\n"
        if cand.get("supplemental_url") and cand.get("supplemental_quote"):
            review_context += f"- **보강 근거**: {cand['supplemental_quote']} ([원문]({cand['supplemental_url']}))\n"
        md = (
            f"---\n"
            f'company: "{cand["company"]}"\n'
            f'country: "{cand["country"]}"\n'
            f'mode: "{mode}"\n'
            f'tier: "{sc["tier"]}"\n'
            f'score: {sc["total"]}\n'
            f'locale: "{seq["locale"]}"\n'
            f'status: "발굴"\n'
            f"automatic_send: false\n"
            f"---\n\n"
            f"# {cand['company']} ({cand['country']})\n\n"
            f"- **영업 유형**: `{account_type}`\n"
            f"- **웹사이트**: {cand['website'] or '미확인'}\n"
            f"- **공개 대표 메일**: {cand['public_contact_email'] or '미확인'}\n"
            f"- **출처**: {cand['source_url']}\n"
            f"{review_context}"
            f"- **적합 점수**: **{sc['total']}점** ({sc['tier']}) — {bd_summary}\n"
            f"- **분석 메모**: {'; '.join(sc['notes'])}\n\n"
            f"{draft_notes}\n\n"
            f"## {checklist_title}\n"
            + "\n".join(f"- [ ] {x}" for x in seq["partner_checklist"])
            + "\n"
        )
        note_path = save_vault_note(note_path, md, updates)
        note_link = note_path.relative_to(vroot).with_suffix("").as_posix()
        rows_md.append(
            f"| [[{note_link}\\|{cand['company']}]] | {cand['country']} | {sc['tier']} ({sc['total']}) | "
            f"`{seq['locale']}` | {cand['website'] or '—'} |"
        )

    title_md = (
        "# Overseas Direct B2B End-User Pipeline" if mode == "end_user"
        else "# Overseas Distributors & Importers Pipeline"
    )
    pipeline_md = (
        f"{title_md}\n\n"
        "> 자동 발송 없음 — 후보별 근거와 의사결정자를 확인한 뒤 발송하세요.\n\n"
        "| 타깃 기업 | 국가 | 등급(점수) | 초안 언어 | 웹사이트 |\n"
        "|---|---|---|---|---|\n"
        + ("\n".join(rows_md) if rows_md else "| (후보 없음) | — | — | — | — |")
        + "\n"
    )
    original_pipeline = d_dir / "Pipeline.md"
    pipe_path = save_vault_note(original_pipeline, pipeline_md, updates)
    return {"pipeline": str(pipe_path), "candidates_written": len(items),
            "original_pipeline": str(original_pipeline)}


def build_linkedin_handoff(items: list[dict[str, Any]], config: dict[str, Any], *, top: int = 20) -> dict[str, Any]:
    """Generate a LinkedIn ICP + Apify People handoff payload for the top discovered overseas accounts."""
    import linkedin_outbound
    companies = [item["candidate"]["company"] for item in items[:top] if item["candidate"].get("company")]
    icp = linkedin_outbound.build_linkedin_icp(config, companies=companies)
    return {
        "target_companies": companies,
        "xray": linkedin_outbound.generate_xray_queries(icp),
        "apify_people_input": linkedin_outbound.build_apify_actor_inputs(icp)["people_actor_input"],
    }


def _een_inquiries(config, path, countries, product_names, home):
    """Draft for the EEN contact point only. Never score anonymous buyers or export them as contacts."""
    if path.is_symlink() or not path.is_file() or path.suffix.lower() != ".json":
        raise ValueError("EEN 문의에는 검토한 해외 조사 JSON이 필요합니다.")
    report = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(report, dict) or not config.get("product") or report.get("product") != config["product"]:
        raise ValueError("검토한 해외 조사 JSON과 발신 설정의 제품을 확인하세요.")
    rows = _reviewed_candidates(report, "een_inquiry")
    product = sources.clean_text((product_names or {}).get("en"))
    sender = sources.clean_text(config.get("sender_name"))
    company = sources.clean_text(config.get("sender_company"))
    if any(not v or v in {"Name", "Company"} or re.search(r"[\[\]{}<>가-힣]", v)
           for v in (product, sender, company)):
        raise ValueError("영문 제품명(--product-names), 영문 발신자 이름과 회사명을 확인하세요.")
    denied = draft_denied(config, home)
    markets = {s.upper() for s in (countries or [])}
    items, skipped, seen = [], [], set()
    for row in rows:
        ref = row["company"].split("(")[1][:-1]
        if ref in seen or (markets and row["country"] not in markets):
            continue
        seen.add(ref)
        if any(sources._norm_company_key(v) in denied for v in (ref, row["company"], "EEN", "Enterprise Europe Network")):
            skipped.append(ref)
            continue
        subject = f"{ref} supplier eligibility"
        body = (f"Dear Enterprise Europe Network team,\n\n"
                f"I’m writing about request {ref}. We offer {product}.\n\n"
                "Can a supplier based in South Korea participate? "
                "Does the buyer require production in Europe, or would they consider goods made in South Korea?\n\n"
                "If eligible, we’d be happy to share our specifications through your network.\n\n"
                f"Best regards,\n{sender}\n{company}")
        qa = copy_guard.lint_copy(body, subject=subject, language="en", channel="email", touch_number=1)
        items.append({"candidate": row, "recipient": "EEN 공식 문의 창구", "reference": ref,
                      "outreach": {"locale": "en", "status": "draft" if qa["passed"] else "needs_input",
                                   "subject": subject, "touch_1": body, "qa_touch_1": qa}})
    return {"schema_version": "hermes_een_inquiry/v1", "mode": "een_inquiry", "items": items,
            "candidates_count": len(items), "skipped_dnc": skipped, "automatic_send": False,
            "errors": [] if items else ["검토한 공고의 유효기간, 공개 원문, 대상 국가와 연락 금지 목록을 확인하세요."],
            "linkedin_handoff": None, "vault": None}


def run_distributor_pipeline(
    config: dict[str, Any],
    *,
    mode: str = "end_user",
    distributor_urls: list[str] | None = None,
    exhibitors_file: str | Path | None = None,
    target_countries: list[str] | None = None,
    competitor_brands: list[str] | None = None,
    required_certs: list[str] | None = None,
    locale: str = "auto",
    product_names: dict[str, str] | None = None,
    home: str | Path | None = None,
    vault: str | Path | None = None,
    opener=None,
) -> dict[str, Any]:
    if mode == "een_inquiry":
        if not exhibitors_file or distributor_urls or vault or locale not in ("auto", "en"):
            raise ValueError("EEN 문의는 검토한 --file과 영문 초안만 지원합니다. 영업 보드에 저장하지 않습니다.")
        return _een_inquiries(config, Path(exhibitors_file).expanduser(), target_countries, product_names, home)
    if mode not in ("end_user", "distributor"):
        raise ValueError(f"mode는 'end_user' 또는 'distributor'여야 합니다: {mode!r}")

    candidates: list[dict[str, Any]] = []
    errors: list[str] = []

    if distributor_urls:
        fetched, errs = fetch_distributor_pages(
            distributor_urls,
            target_countries=target_countries,
            competitor_brand=(competitor_brands or [""])[0],
            opener=opener,
        )
        candidates.extend(fetched)
        errors.extend(errs)
    if exhibitors_file:
        candidates.extend(import_distributors_file(exhibitors_file, target_countries=target_countries, mode=mode))

    dnc_keys = draft_denied(config, draft_home(config, home))

    prod_kw = profile_presets.split_terms(config.get("keywords")) + profile_presets.split_terms(config.get("product"))
    seen: set[str] = set()
    items: list[dict[str, Any]] = []
    skipped_dnc: list[str] = []
    for cand in candidates:
        if cand["company_key"] in seen:
            continue
        seen.add(cand["company_key"])
        if cand["company_key"] in dnc_keys:
            skipped_dnc.append(cand["company"])
            continue
        if mode == "end_user":
            sc = score_end_user(
                cand,
                product_keywords=prod_kw,
                target_countries=target_countries,
                competitor_brands=competitor_brands,
                required_certs=required_certs,
            )
            seq = draft_end_user_sequence(cand, config, locale=locale, product_names=product_names)
        else:
            sc = score_distributor(
                cand,
                product_keywords=prod_kw,
                target_countries=target_countries,
                competitor_brands=competitor_brands,
                required_certs=required_certs,
            )
            seq = draft_distributor_sequence(cand, config, locale=locale, product_names=product_names)
        items.append({"candidate": cand, "score": sc, "outreach": seq})

    items.sort(key=lambda x: x["score"]["total"], reverse=True)
    vault_out = export_distributors_to_vault(items, vault, mode=mode) if vault else None
    li_handoff = build_linkedin_handoff(items, config) if items else None

    return {
        "schema_version": "hermes_overseas_outbound/v1",
        "mode": mode,
        "candidates_count": len(items),
        "skipped_dnc": skipped_dnc,
        "errors": errors,
        "items": items,
        "linkedin_handoff": li_handoff,
        "vault": vault_out,
        "automatic_send": False,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="해외 B2B 엔드유저 직접 영업 & 대리점·총판 발굴 및 현지어 제안 생성기")
    ap.add_argument("--mode", default="end_user", choices=("end_user", "distributor", "een_inquiry"),
                    help="end_user(해외 최종 도입 기업 직접 영업, 기본값) distributor(해외 대리점·총판·수입상), een_inquiry(한국 공급사의 EEN 참가 자격 문의)")
    ap.add_argument("--config", default=str(ROOT / "setup.json"))
    ap.add_argument("--distributor-url", "--target-url", dest="distributor_url", action="append", default=[],
                    help="전시회 참가사 / 업종 디렉터리 / 경쟁사 고객사·Distributors 공개 URL")
    ap.add_argument("--exhibitors-file", "--file", dest="exhibitors_file",
                    help="해외 기업·전시회 참가사·수입상 CSV 또는 JSON")
    ap.add_argument("--country", action="append", default=[], help="목표 국가 코드 (예: US, DE, JP, SG, VN)")
    ap.add_argument("--competitor-brand", action="append", default=[], help="경쟁/유사 브랜드명")
    ap.add_argument("--cert", action="append", default=[], help="우대 인증/인프라 (예: CE, FDA, SOC2, ISO13485)")
    ap.add_argument("--locale", default="auto", choices=("auto", "en", "ja", "de", "ko"))
    ap.add_argument("--product-names", metavar="JSON",
                    help='확인한 현지어 제품명 JSON 파일 (예: {"en":"customer support inbox", "ja":"問い合わせ管理ツール"})')
    ap.add_argument("--home")
    ap.add_argument("--vault")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if not (args.distributor_url or args.exhibitors_file):
        ap.error("--target-url(--distributor-url) 또는 --file(--exhibitors-file) 중 하나 이상을 지정하세요.")

    cfg: dict[str, Any] = {}
    cfg_p = Path(args.config).expanduser()
    if cfg_p.is_file():
        cfg = json.loads(cfg_p.read_text(encoding="utf-8-sig"))

    try:
        product_names = None
        if args.product_names:
            product_names = json.loads(Path(args.product_names).expanduser().read_text(encoding="utf-8-sig"))
            if not isinstance(product_names, dict) or any(
                k not in _OUTREACH_TEMPLATES or not isinstance(v, str) or not v.strip()
                for k, v in product_names.items()
            ):
                raise ValueError("현지어 제품명 파일에 en, ja, de, ko 중 필요한 언어와 제품명을 적으세요.")
        res = run_distributor_pipeline(
            cfg,
            mode=args.mode,
            distributor_urls=args.distributor_url,
            exhibitors_file=args.exhibitors_file,
            target_countries=args.country,
            competitor_brands=args.competitor_brand,
            required_certs=args.cert,
            locale=args.locale,
            product_names=product_names,
            home=draft_home(cfg, args.home, cfg_p),
            vault=args.vault,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif args.mode == "een_inquiry":
            print("EEN 공식 창구에 보낼 자격 문의 초안입니다. 익명 기업에는 직접 연락하지 않습니다.")
            for issue in res["errors"]:
                print(issue)
            for item in res["items"]:
                draft = item["outreach"]
                print(item["candidate"]["source_url"])
                if draft["qa_touch_1"]["passed"]:
                    print(draft["subject"], draft["touch_1"], sep="\n\n")
                else:
                    print("초안 보류", draft["qa_touch_1"]["issues"])
        else:
            label = "해외 B2B 엔드유저" if args.mode == "end_user" else "해외 대리점"
            print(f"{label} 발굴 완료: {res['candidates_count']}건 (DNC 제외 {len(res['skipped_dnc'])}건)")
            if res["vault"]:
                print(f"Obsidian 파이프라인: {res['vault']['pipeline']}")
            for item in res["items"][:5]:
                c, sc, seq = item["candidate"], item["score"], item["outreach"]
                print(f"\n[{sc['tier']} {sc['total']}점] {c['company']} ({c['country']}) · lang={seq['locale']}")
                if seq["status"] == "needs_input":
                    print(f"  초안 보류: {', '.join(seq['qa_touch_1']['issues'])}")
                else:
                    print(f"  Subject: {seq['subject']}")
                print(f"  Notes: {'; '.join(sc['notes'])}")
        return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
