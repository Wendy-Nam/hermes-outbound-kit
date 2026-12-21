"""Evidence-first sourcing for Korea-based exporters. Public research, no delivery."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
import json
from pathlib import Path
import re
import sys

import buyer_discovery
import buyer_people
import buyer_sites as sites
import buyer_trade
import copy_guard
import world_strategy
from search_profile import load_search_profile
from world_report import valid_source

STAGES = {"buyer": "구매 직책 확인", "route": "구매팀 연결 요청", "hold": "추가 확인 필요"}
ORIGINS = {"marked_kr": "화물에 한국산 표시", "shipped_kr": "한국 선적 · 원산지 미확인",
           "sourcing": "공식 사이트에 한국 조달 관련 문구", "origin_text": "공식 사이트에 한국 생산·원료 관련 문구",
           "catalog": "품목 취급만 확인", "unknown": "한국 공급 근거 미확인"}
TERM = re.compile(r"[\w][\w &'’()/+.-]{1,70}")
BLOCK = re.compile(r"@|https?:|[\r\n<>]|\b(?:password|confidential|secret|token)\b|기밀|비공개|대외비", re.I)
ROOT = Path(__file__).resolve().parents[2]


def clean(value, size=140):
    if not isinstance(value, str) or not value.strip() or len(value) > size or BLOCK.search(value):
        raise ValueError("연락처·URL·내부 정보 없이 공개 제품명과 회사명을 확인하세요.")
    return " ".join(value.split())


def validate_sites(data):
    if not isinstance(data, dict) or set(data) - {"bills", "sites"}:
        raise ValueError("보완 자료는 bills와 sites만 사용하세요.")
    urls, entries = data.get("bills", []), data.get("sites", [])
    if not isinstance(urls, list) or len(urls) > 7 or not all(buyer_trade._source(u) for u in urls):
        raise ValueError("공개 선적자료 주소를 확인하세요.")
    if not isinstance(entries, list) or len(entries) > 10:
        raise ValueError("공식 사이트는 10곳씩 확인하세요.")
    out = {}
    for item in entries:
        if not isinstance(item, dict) or set(item) - {"company", "country", "website", "pages", "reference", "office", "role_hint", "public_row", "category"}:
            raise ValueError("담당자 이름과 전화번호는 입력하지 말고 원문을 확인하세요.")
        name = clean(item.get("company"))
        country = item.get("country")
        home, pages = item.get("website"), item.get("pages", [])
        if not isinstance(country, str) or country not in world_strategy.ISO or country == "KR":
            raise ValueError("수입사 소재국 두 글자 코드를 확인하세요.")
        if (not sites.site_url(home) or not isinstance(pages, list) or len(pages) > 8
                or any(not sites.site_url(p) or sites.host(p) != sites.host(home) for p in pages)):
            raise ValueError("제품·임직원·연락처는 같은 회사 공식 도메인의 공개 페이지로 확인하세요.")
        ref = item.get("reference")
        if ref and (not valid_source(ref) or sites.host(ref) not in {"theorg.com", "linkedin.com", "wiza.co",
                                                                     "uk.linkedin.com", "ca.linkedin.com"}):
            raise ValueError("직무 참고 링크를 확인하세요.")
        office = item.get("office", [])
        if not isinstance(office, list) or len(office) > 4 or any(
                not sites.site_url(u) or sites.host(u) != sites.host(office[0]) for u in office):
            raise ValueError("구매 조직 페이지의 도메인을 대조하세요.")
        hint = clean(item["role_hint"], 110) if ref and item.get("role_hint") else ""
        out[(sites.key(name), country)] = dict(company=name, country=country, website=home,
                                                pages=pages, reference=ref or "", role_hint=hint, office=office,
                                                category=clean(item["category"], 50) if item.get("category") else "",
                                                public_row=item.get("public_row"))
    return urls, out


def query_plan(product, term):
    if not term.isascii():
        term = "<English product name>"
    return {"product": product, "task": "현재 대화에서 공개 영문 품목명을 고른 뒤 --term으로 실행합니다. 국가와 출처를 사용자에게 묻지 않습니다. AGENT-QUICKSTART.md의 수출 조사를 따르세요.",
            "search": [f'site:importinfo.com "{term}" "PUSAN" consignee',
            f'"{term}" "from South Korea" importer distributor',
            f'"{term}" "country of origin" "South Korea" wholesaler'],
            "follow_up": ["공식 제품·원산지와 수입사를 확인한 뒤 같은 회사의 team, purchasing, sourcing, contact 페이지 검색",
                          "공식 직책이 없으면 회사 대표 창구를 찾고 구매팀 연결만 요청"],
            "source_format": {"bills": [], "sites": [{"company":"법인명", "country":"US",
                               "website":"공식 홈페이지", "pages":["공식 제품·팀·문의 URL"]}]}}


def agent_bill(item, terms, today):
    """Keep a public table row read by the chat agent separate from automated retrieval."""
    note = item.get("public_row")
    if not note:
        return None
    if not isinstance(note, dict) or set(note) != {"url", "line", "legal_url"} or item["country"] != "US":
        raise ValueError("선적 보완 자료는 공개 원문 주소와 표의 한 행, 법인명 출처를 확인하세요.")
    url = buyer_trade._source(note["url"])
    fields = [v.strip() for v in clean(note["line"], 800).split("|")]
    # ImportInfo public table includes an optional place-of-receipt column.
    if (not url or len(fields) not in (18, 19) or not fields[9]
            or not re.fullmatch(r"[A-Z0-9]{6,28}", fields[1])):
        raise ValueError("공개 선적 표의 원문 행을 확인하세요.")
    company, legal = fields[-3], note["legal_url"]
    if sites.key(company) != sites.key(item["company"]):
        if not sites.site_url(legal) or sites.host(legal) != sites.host(item["website"]):
            return None
        if sites.key(company) not in sites.key(sites.plain(sites.read(legal))):
            return None
    record = buyer_trade._row(company, fields[-1], fields[10], fields[8], url, terms, today,
                              shipper=fields[-4])
    if record:
        record.update(method="agent", bill=fields[1], legal_url=legal if legal in item["pages"] else "")
    return record


def draft(row, english, sender):
    """Use facts from this buyer only. Never imply a new order or an existing approval."""
    name = row["company"]
    person = row.get("person")
    greeting = ("Hello " + person["name"] if person and person["kind"] == "procurement"
                else "Hello " + name + " team")
    evidence = row["catalog"]
    if evidence.get("title"):
        intro = f"I saw {evidence['title']} in your range at {name}."
    elif row["trade"] and row["trade"].get("method") != "agent":
        intro = (f"I came across a {row['trade']['date'][:4]} shipment of "
                 f"{row['matched_term']} listed for {name}.")
    elif evidence["type"] == "origin_text" and "grown off the coast" in evidence["quote"].lower():
        intro = f"I saw that {name} uses {evidence['term']} grown off the Korean coast."
    elif evidence["type"] == "origin_text":
        intro = f"I saw that {name} already features {evidence['term']} from Korea."
    else:
        intro = f"I noticed that {name} lists {evidence['term']} in its range."
    if row.get("category_role") and evidence.get("title"):
        intro = (f"I saw your comments on the {name} site and noticed "
                 f"{evidence['title']} in your range.")
    if row["status"] == "buyer":
        ask = (f"Are you reviewing new {row['matched_term']} suppliers for {name}? "
               "If so, may I send a one-page summary with specifications, minimum order quantities and lead times?")
    else:
        ask = (f"Could you put me in touch with the person who reviews new suppliers for {row['matched_term']}? "
               "I can share our specifications and minimum order quantities for a first comparison.")
    subject = f"{english} from Korea"
    if len(subject.split()) > 5:
        subject = f"{row['matched_term']} sourcing"
    body = (f"{greeting},\n\n{intro}\nWe offer {english} from South Korea.\n\n{ask}"
            + (f"\n\nBest regards,\n{sender}" if sender else ""))
    qa = copy_guard.lint_copy(body, subject=subject, language="en", channel="email", touch_number=1)
    return dict(subject=subject if qa["passed"] else "", body=body if qa["passed"] else "",
                qa=qa, signature_needed=not sender)


def check_candidate(item, terms, english, sender, denied):
    trade = item.get("trade")
    name = item["company"]
    verified_trade = trade if trade and trade.get("method") != "agent" else None
    if trade and sites.key(trade["company"]) in denied:
        return None
    site = item.get("website") or sites.locate(name)
    if site and {sites.key(sites.host(site).split(".")[0]), sites.key(sites.host(site))} & denied:
        return None
    pages = item.get("pages", [])
    row = dict(company=name, country=item["country"], website=site, trade=trade, catalog={},
               status="hold", contacts=[], person=None, warnings=[], draft=None,
               reference=item.get("reference", ""), role_hint=item.get("role_hint", ""), origin=verified_trade["origin"] if verified_trade else "unknown",
               supply_check="한국산 취급과 신규 공급 조건 모두 미확인")
    if not site:
        row["warnings"].append("수하인과 일치하는 공식 사이트를 찾지 못했습니다.")
        return row
    catalog, warnings = sites.catalog(name, site, pages, terms)
    row["warnings"].extend(warnings)
    row["catalog"] = catalog
    if not catalog:
        row["warnings"].append("공식 사이트에서 회사와 품목을 다시 확인하세요.")
        return row
    if not verified_trade or (verified_trade["origin"] == "shipped_kr" and catalog["type"] != "catalog"):
        row["origin"] = catalog["type"]
    if row["origin"] == "shipped_kr":
        row["supply_check"] = "한국발 선적 이력만 확인. 원산지와 신규 납품 자격은 문의 필요"
    elif row["origin"] in {"origin_text", "marked_kr", "sourcing"}:
        row["supply_check"] = "한국 관련 공급 근거 있음. 한국에서 직접 납품할 수 있는지와 신규 거래 조건은 문의 필요"
    profile, warnings = buyer_people.inspect_company(site, pages)
    row["warnings"].extend(warnings)
    row["contacts"] = profile["contacts"]
    people = profile["people"]
    office = item.get("office")
    role_terms = terms + ([item["category"]] if item.get("category") else [])
    if office and sites.verified_office(site, office, role_terms):
        parent, issues = buyer_people.inspect_company(office[0], office[1:])
        row["warnings"].extend(issues)
        row["office"] = office
        people.extend(p for p in parent["people"] if p["url"] in office)
        row["contacts"].extend(c for c in parent["contacts"] if c["url"] in office)
    elif office:
        row["warnings"].append("별도 도메인의 구매 조직과 해당 브랜드의 관계를 확인하지 못했습니다.")
    if any(c.get("supplier") for c in row["contacts"]) and row["origin"] not in {"catalog", "unknown"}:
        row["supply_check"] = "공급사 전용 안내가 있습니다. 한국 업체의 직접 납품 자격과 등록 요건을 확인하세요."
    if any(c.get("restricted") for c in row["contacts"]):
        row["supply_check"] = "공급사 모집 제한 문구 확인. 참여 조건 재확인 전 제안 보류"
        row["warnings"].append(row["supply_check"])
        return row
    staff = [p for p in people if p["kind"] == "procurement"]
    relevant = [p for p in staff if any(buyer_trade._matches(p["role"], [t]) for t in role_terms)]
    general = [p for p in staff if re.fullmatch(
        r"(?:global |senior |junior |chief |head of |director of |group |international )*"
        r"(?:buyer|buying|purchasing|procurement|sourcing)(?: director| manager| officer| specialist| lead)?",
        p["role"], re.I)]
    if relevant or general:
        row["person"] = (relevant or general)[0]
        selected = row["person"]
        # A category role on a parent site can corroborate an interview on the store's own site.
        if selected.get("role_context") and sites.host(selected["url"]) != sites.host(site):
            local = next((p for p in general if sites.host(p["url"]) == sites.host(site)
                          and p["name"] == selected["name"]), None)
            if local and local.get("role_context") and " us" in local["quote"]:
                row["category_role"] = selected
                row["person"] = local
    elif staff:
        row["warnings"].append("발견한 구매 직책의 담당 품목이 일치하는지 확인되지 않았습니다.")
    elif people:
        row["person"] = people[0]
    if row["person"] and sites.key(row["person"]["name"]) in denied:
        return None
    if row["person"] and row["person"].get("role_context"):
        row["warnings"].append("기사 게재 당시 직책입니다. 발송 전에 현 담당자와 담당 품목을 다시 확인하세요.")
    if not row["contacts"]:
        row["warnings"].append("공식 연락 창구를 찾지 못해 메일 작성을 보류합니다.")
        return row
    if row["origin"] in {"unknown", "catalog"}:
        row["warnings"].append("한국에서 공급받은 근거가 없어 제안을 보류합니다.")
        return row
    row["matched_term"] = (next(t for t in terms if buyer_trade._matches(trade["product"], [t]))
                           if verified_trade else catalog["term"])
    row["status"] = "buyer" if row["person"] and row["person"]["kind"] == "procurement" else "route"
    row["draft"] = draft(row, english, sender)
    if not row["draft"]["qa"]["passed"]:
        row["status"] = "hold"
        row["warnings"].append("문구 검사에 걸려 초안을 보류했습니다.")
    return row


def run(product, terms, *, sources=None, config=None, countries=(), limit=6, today=None, official_only=False):
    product = clean(product)
    today = today or date.today()
    terms = list(dict.fromkeys(clean(s, 71) for s in (terms or [product])))
    if not 1 <= len(terms) <= 4 or any(not TERM.fullmatch(t) or ".." in t for t in terms):
        raise ValueError("현지 품목명 1~4개를 지정하세요.")
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9 &'’()/+.-]+", terms[0]):
        raise ValueError("현재 대화의 AI가 영문 제품명을 첫 --term으로 넣어 주세요. 사용자에게 번역을 요청하지 마세요.")
    if not 1 <= limit <= 10 or any(c not in world_strategy.ISO or c == "KR" for c in countries):
        raise ValueError("조사할 해외 국가와 후보 수(1~10)를 확인하세요.")
    config = config or {}
    blocked = config.get("do_not_contact", [])
    denied = {sites.key(x) for x in blocked if sites.key(x)}
    denied.update(sites.key(x.split("@")[-1].lower().removeprefix("www.")) for x in blocked)
    sender = ""
    fields = [config.get("sender_name"), config.get("sender_company")]
    if all(isinstance(f, str) and re.fullmatch(r"[A-Za-z][A-Za-z .’'&-]{1,55}", f)
           and f not in {"Name", "Company", "Your Name", "Your Company"} for f in fields):
        sender = "\n".join(fields)
    urls, candidates = validate_sites(sources or {})
    rows, warnings = [], []
    if not official_only and (not countries or "US" in countries):
        rows, warnings = buyer_trade.collect(terms, 2 * limit, today, urls=urls)
    if not candidates and not urls:
        discovered, issues = buyer_discovery.discover(terms, countries, min(limit, 4))
        warnings.extend(issues)
        for entry in discovered:
            candidates.setdefault((sites.key(entry["company"]), entry["country"]), entry)
    for record in rows:
        k = (sites.key(record["company"]), record["country"])
        item = candidates.setdefault(k, dict(company=record["company"], country=record["country"]))
        item.setdefault("trade", record)
    selected = [c for (name, country), c in candidates.items()
                if name and name not in denied and (not countries or country in countries)]
    selected.sort(key=lambda c: not bool(c.get("trade")))
    for item in selected[:limit]:
        if item.get("public_row") and not item.get("trade"):
            item["trade"] = agent_bill(item, terms, today)
            if not item["trade"]:
                warnings.append(f"{item['company']} · 보완 선적 자료의 회사명·품목·날짜가 일치하지 않아 제외했습니다.")
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda c: check_candidate(c, terms, terms[0], sender, denied), selected[:limit]))
    results = [r for r in results if r is not None]
    results.sort(key=lambda r: (list(STAGES).index(r["status"]), not r["trade"] or r["trade"].get("method") == "agent"))
    if not results:
        warnings.append("자동 검색에서 검증된 후보를 찾지 못했습니다. 현재 대화에서 next_search로 공식 원문을 찾아 --sources로 대조하세요.")
    return dict(product=product, terms=terms, as_of=today.isoformat(), countries=list(countries),
                coverage=("공식 사이트 대조 · 미국 선적 사이트 직접 조회 생략" if official_only and (not countries or "US" in countries)
                          else "공식 사이트 대조" if countries and "US" not in countries else "미국 공개 선적자료·공식 사이트"),
                automatic_send=False, review_required=True, warnings=warnings,
                rows=results, next_search=query_plan(product, terms[0]))


def main(argv=None):
    parser = argparse.ArgumentParser(description="한국에서 공급할 실물 제품의 바이어·구매 담당자·공식 창구·영문 초안 조사")
    parser.add_argument("--product", required=True)
    parser.add_argument("--term", action="append", help="AI가 고른 영문 제품명과 동의어. 첫 항목은 메일용")
    parser.add_argument("--country", action="append", help="수입사 국가 코드. 지정하지 않으면 전체")
    parser.add_argument("--sources", type=Path, help="현재 대화 AI가 웹에서 찾은 공개 URL 목록 JSON")
    parser.add_argument("--official-only", action="store_true", help="선적 사이트 접근 제한 시 공식 사이트만 대조")
    parser.add_argument("--brief", action="store_true")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.brief or (not args.term and not args.product.isascii() and not args.sources):
            print(json.dumps(query_plan(clean(args.product), (args.term or [args.product])[0]), ensure_ascii=False))
            return 0
        data = json.loads(args.sources.read_text(encoding="utf-8-sig")) if args.sources else {}
        result = run(args.product, args.term, sources=data, config=load_search_profile(args.config, ROOT),
                     countries=args.country or (), limit=args.limit, official_only=args.official_only)
        from buyer_report import save
        folder = args.out or ROOT / "output" / datetime.now().strftime("buyers-%Y%m%d-%H%M%S-%f")
        save(result, folder)
        result["index"] = str((folder/"index.html").resolve())
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else result["index"])
        return 0
    except (ValueError, TypeError, OSError) as error:
        print(f"바이어 조사 오류 · {error}", file=sys.stderr)
        return 1
