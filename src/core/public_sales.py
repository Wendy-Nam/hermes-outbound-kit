"""Evidence-first public sector research. Never creates contacts or sends messages."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode

from public_documents import read_document, validate_public_document_url
from public_g2b import match_g2b
from note_revisions import save_vault_note

SAMPLES = Path(__file__).resolve().parents[2] / "samples" / "public"
PROC = Path("Market Intelligence") / "Procurement"
KST = timezone(timedelta(hours=9))
SOURCES = {"minutes": ("지방의회 회의록", "무엇이 불편한가요?"),
           "plan": ("업무계획서", "어떤 일을 추진하나요?"),
           "budget": ("확정예산서", "얼마를 확보했나요?"),
           "g2b": ("나라장터", "언제, 어떤 조건으로 구매하나요?")}
STAGES = {"order_plan": "발주계획", "prespec": "사전규격", "bid_notice": "입찰공고"}
STATUSES = {"planned": "발주 예정", "prespec": "규격 검토", "open": "마감 전",
            "closed": "마감", "cancelled": "취소", "unknown": "상태 미확인"}


def clean(text):
    return " ".join(text.split())


def compact(text):
    return re.sub(r"\s+", "", text).casefold()


def search_links(agency, project, year):
    terms = [("회의록", "site:clik.nanet.go.kr 회의록"), ("업무계획서", "site:go.kr 주요업무계획"),
             ("확정예산서", "site:go.kr 세출예산 사업명세서"), ("나라장터", "site:g2b.go.kr")]
    return {name: "https://www.google.com/search?" + urlencode(
        {"q": f'{term} "{agency}" {year} "{project}"'}) for name, term in terms}


def excerpts(body, term):
    pattern = r"\s*".join(map(re.escape, compact(term)))
    pieces = []
    for hit in re.finditer(pattern, body, re.I):
        pieces.append(body[max(0, hit.start()-110):hit.end()+126])
        if len(pieces) == 3:
            break
    return pieces


def has_agency(text, agency):
    name = r"\s*".join(map(re.escape, compact(agency)))
    return re.search(r"(?<!\w)" + name + r"(?:의회|청)?(?!\w)", text, re.I) is not None


def budget_item(body, project, row):
    # A reviewed item is one named expense. Do not infer amounts from neighbouring rows.
    match = re.fullmatch(r"(.+?)\s*[:|·]?\s+([1-9](?:[0-9]*|[0-9]{0,2}(?:,[0-9]{3})+))\s*((?:천|백만|만|억)?원)?", row)
    if not match or compact(match[1]) != compact(project):
        return []
    occurrence = re.search(r"(?<!\w)" + re.escape(row) + r"(?![\w,.])", body)
    if not occurrence or re.match(r"\s*(?:전액\s*)?(?:감액|삭감|미반영|취소|보류|요구|요청|검토|예정|미확정)", body[occurrence.end():]):
        return []
    if match[3]:
        return [row]
    # A unitless number is usable only when the table labels the unit explicitly.
    units = re.findall(r"단위\s*[:：]\s*((?:천|백만|만|억)?원)", body[max(0, occurrence.start()-280):occurrence.start()])
    if len(set(units)) != 1:
        return []
    return [f"{row} (표 단위 · {units[0]})"]


def check_doc(kind, source, agency, project, year, keyword="", line=""):
    result = {"status": "미확인", "source": "", "quotes": [], "note": "원문을 추가해 주세요."}
    if not source:
        return result
    try:
        online = "://" in source
        result["source"] = validate_public_document_url(source) if online else Path(source).name
        if kind == "budget" and online:
            from public_archives import review_water_expense
            listed = review_water_expense(result["source"], agency, year, project)
            if listed:
                if line:
                    row = re.fullmatch(r"(.+?)\s*[:|·]?\s+([0-9][0-9,]*)\s*(천원|원)?", clean(line))
                    official = listed["history"][0]["quote"]
                    recorded = official.rsplit("=", 1)[0].strip()[1:].split("  ", 1)[0].strip()
                    if row and compact(row[1]) in (compact(project), compact(recorded)):
                        units = 1 if row[3] == "원" else 1000
                        value_matches = int(row[2].replace(",", "")) * units == listed["amount_won"]
                    else:
                        value_matches = False
                    if not value_matches:
                        return dict(result, note="검토한 행의 사업명과 금액이 공식 예산서와 일치하지 않습니다.")
                return listed
        body = read_document(source)
    except ValueError as err:
        return dict(result, status="열람 실패", note=str(err))
    term = keyword if kind == "minutes" and keyword else project
    quotes = excerpts(body, term)
    if not quotes:
        return dict(result, note="원문에서 검색어를 찾지 못했습니다. 표기와 사업명을 확인하세요.")
    if not has_agency(body[:2000], agency):
        return dict(result, note="원문에서 같은 기관명을 확인하지 못했습니다.")
    if kind == "minutes":
        if keyword and not any(compact(project) in compact(q) for q in quotes):
            return dict(result, status="미확인", quotes=quotes, note="검색어 주변에서 사업명이 일치하지 않습니다. 해당 발언의 사업 범위를 대조하세요.")
        return dict(result, quotes=quotes, status="발언 확인", note="발언자와 대상 사업, 회계연도를 대조하세요. 예산 요청은 확정 전입니다.")
    header = compact(body[:1200])
    years = re.findall(r"(?<![0-9])(20[0-9]{2})(?:회계연도|년)", header)
    if not years or years[0] != str(year) or not has_agency(body[:1200], agency):
        return dict(result, note="문서 첫 부분에서 기관명과 회계연도를 대조할 수 없습니다.")
    result["quotes"] = quotes
    if kind == "plan":
        if not re.search("업무(추진)?계획|사업계획", header):
            return dict(result, note="업무계획서 제목을 확인해 주세요.")
        return dict(result, status="사업명 확인", note="추진 일정과 담당 부서를 확인하세요.")
    # Finality is an explicit human assertion. A number near a mention is never sufficient.
    if not line:
        return dict(result, note="최종 의결본에서 해당 사업명과 금액이 함께 적힌 행을 검토하세요.")
    row = clean(line)
    checked = budget_item(body, project, row)
    if (not checked or not re.search(r"예산서|세출예산사업명세서", header)
            or re.search(r"예산안|예산(서)?\(안\)|요구서|심의자료|회의록|미확정|요청서", header)):
        return dict(result, note="예산서 종류 또는 검토한 행의 사업명·금액·단위를 대조할 수 없습니다.")
    return dict(result, status="검토 행 일치", quotes=checked, note="사용자가 지정한 확정예산 항목입니다. 계약 금액은 별도로 확인하세요.")


def choose(docs, records):
    quotes = " ".join(docs["minutes"]["quotes"]) if docs["minutes"]["status"] == "발언 확인" else ""
    # Keep bid status separate from any signs of existing use in council minutes.
    bids = [r for r in records if r["stage"] == "bid_notice"]
    if bids and all(r["status"] in {"closed", "cancelled"} for r in bids):
        return "마감·취소", "현재 공고는 신규 대상에서 빼고 재공고 여부만 확인하세요."
    if bids:
        states = {r["status"] for r in bids}
        if len(states) > 1 or "unknown" in states:
            return "공고 상태 대조", "공고번호별 최종 정정·취소 여부와 마감 시각을 확인하세요."
        if "open" in states:
            return "입찰 요건 검토", "최신 정정 공고와 첨부파일에서 참가 자격, 제한 조건, 마감 시각을 확인하세요."
    if re.search(r"구입(을)?\s*(완료|했)|구매(를)?\s*(완료|했)|도입\s*완료|사용\s*중|운영\s*중|보유하고", quotes):
        if not docs["minutes"].get("existing_reviewed"):
            return "기존 사용 여부 확인", "이미 사용 중이라는 발언이 이 기관의 같은 사업을 가리키는지 확인하세요. 그전까지 신규 구매 판단을 보류합니다."
        if not re.search(r"(교체|증설|추가\s*구매).{0,18}(계획|추진|요청|편성|예정)", quotes):
            return "신규 구매 제외", "기존 도입·사용 표현이 있습니다. 같은 사업의 교체나 증설 근거가 생기면 다시 보세요."
        return "교체·증설 검토", "기존 도입 기록과 추가 수요가 함께 보입니다. 대상과 수량을 구분하세요."
    if records and all(r["status"] in {"cancelled", "unknown"} for r in records):
        return "발주 상태 확인", "취소되었거나 상태를 알 수 없는 기록입니다. 공식 원장에서 다시 확인하세요."
    if any(r["status"] == "prespec" for r in records):
        return "사전규격 검토", "규격과 의견 제출 기한을 확인하세요. 입찰공고는 아직 확인되지 않았습니다."
    if records:
        return "발주계획 추적", "발주 예정 시기와 사업 범위를 확인하고 실제 공고를 기다리세요."
    if docs["budget"]["status"] == "복수 후보":
        return "소관 부서 확인", "같은 이름의 예산 행이 여러 파일에서 발견됐습니다. 업무계획에 나온 담당 부서와 대조하세요."
    if docs["budget"]["status"] == "예산 변동 재검토":
        return "예산 변동 재검토", "직전 예산과 추경의 기정액이 다릅니다. 변경 내역이 확인될 때까지 금액 판단을 보류하세요."
    if docs["budget"]["status"] in {"검토 행 일치", "예산서 대조"}:
        return "발주 여부 확인", "나라장터에서 같은 사업의 발주계획과 공고를 확인하세요."
    if docs["plan"]["status"] == "사업명 확인":
        return "예산 확인", "해당 연도 확정예산서에서 사업별 금액과 추경 변경 여부를 확인하세요."
    if quotes:
        return "사업계획 확인", "의회에서 나온 논의가 담당 부서 업무계획에 반영됐는지 확인하세요."
    return "자료 보완", "기관과 사업을 특정할 수 있는 원문을 먼저 확인하세요."


def load_g2b(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as err:
        raise ValueError("나라장터 자료를 읽을 수 없습니다. JSON 파일을 확인하세요.") from err
    if not isinstance(data, dict) or not any(isinstance(data.get(k), t) for k, t in
            (("items", dict), ("records", list), ("new_actionable", list), ("changed_actionable", list))):
        raise ValueError("나라장터 원장 또는 조회 결과 JSON이 필요합니다.")
    return data


def won(amount):
    return f"{amount//100_000_000:,}억 원" if amount and amount % 100_000_000 == 0 else f"{amount:,}원"


def comparison(docs, project, year):
    """Compare only explicit amounts next to the project. Never sum plans and appropriations."""
    history = docs["budget"].get("history")
    if not history:
        return []
    latest = history[-1]
    result = [f"{year}년 {latest['label']}에서 확인한 사업 예산은 {won(latest['amount_won'])}입니다."]
    if latest["prior_won"] is not None:
        delta = latest["amount_won"] - latest["prior_won"]
        mentions = " ".join(docs["minutes"]["quotes"])
        match = re.search(re.escape(compact(project)) + r"(?:사업)?([0-9,]+)억원", compact(mentions))
        if match and int(match[1].replace(",", "") or 0) * 100_000_000 == delta:
            result.append(f"회의록의 {match[1]}억 원은 {latest['label']} 증액분과 일치합니다. 직전 예산은 {won(latest['prior_won'])}입니다.")
    if docs["plan"]["status"] == "사업명 확인":
        plan = compact(" ".join(docs["plan"]["quotes"]))
        total = re.search(r"(20\d{2})[~∼～-](20\d{2})/([0-9,]+)억원", plan)
        if total and int(total[1]) <= year <= int(total[2]) and total[1] != total[2]:
            result.append(f"업무계획서의 {total[3]}억 원은 {total[1]}~{total[2]}년 전체 사업비입니다.")
        million = re.search(r"소요예산[:：]([0-9,]+)백만원", plan)
        if million and int(million[1].replace(",", "") or 0) == (latest["amount_won"] + 500000) // 1000000:
            result.append(f"업무계획서의 {million[1]}백만 원은 예산서 금액을 백만 원 단위로 반올림한 값과 일치합니다.")
    return result


def check(args):
    agency, project, year = clean(args.agency), clean(args.project), args.year
    if not (1 <= len(agency) <= 100 and 2 <= len(project) <= 160 and 2000 <= year <= 2100):
        raise ValueError("기관명, 사업명(2~160자), 회계연도(2000~2100)를 확인하세요.")
    if args.command == "auto":
        agency = re.sub(r"(?<=[시군구도])청$", "", agency)
        agency = {"서울시": "서울특별시", "울산시": "울산광역시"}.get(agency, agency)
    if args.keyword and not (2 <= len(clean(args.keyword)) <= 100):
        raise ValueError("회의록 검색어는 2~100자입니다.")
    if args.budget_line and (not args.budget or len(args.budget_line) > 180):
        raise ValueError("확정예산서 원문과 검토한 한 행(180자 이하)을 함께 지정하세요.")
    docs = {k: check_doc(k, getattr(args, k), agency, project, year, args.keyword, args.budget_line)
            for k in ("minutes", "plan", "budget")}
    if args.command == "auto":
        from concurrent.futures import ThreadPoolExecutor
        from public_archives import research
        from public_discovery import find_minutes

        if args.as_of != datetime.now(KST).date():
            raise ValueError("자동 조사는 현재 공개된 자료만 대조합니다. 과거 기준일은 check로 지정하세요.")
        if not 2 <= len(agency) <= 60 or len(project)>100 or year>2099:
            raise ValueError("공개 기관명 2~60자, 사업명 2~100자, 대상 연도 2000~2099를 사용하세요.")
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = {k: pool.submit(research, agency, year, project, k)
                    for k in ("plan", "budget") if not getattr(args, k)}
            if not args.minutes:
                jobs["minutes"] = pool.submit(find_minutes, agency, project, year, args.keyword)
            for k, job in jobs.items():
                docs[k] = job.result()
    if args.existing_reviewed:
        if docs["minutes"]["status"] != "발언 확인":
            raise ValueError("기존 사용을 확인하려면 대상 사업의 회의록 발언을 먼저 대조하세요.")
        docs["minutes"]["existing_reviewed"] = True
        docs["minutes"]["note"] += " 사용자가 해당 기관의 기존 도입을 확인했습니다."
    path = Path(args.g2b).expanduser() if args.g2b else None
    if not path and args.vault:
        default = Path(args.vault).expanduser() / PROC / ".g2b-order-plan-state.json"
        if default.is_file():
            path = default
    data = load_g2b(path) if path else {}
    records = match_g2b(data, agency, project, year, args.as_of) if data else []
    action, reason = choose(docs, records)
    info = "같은 기관·사업·연도의 기록이 없습니다. 표기 차이나 조회 범위를 확인하세요." if path else "나라장터 자료를 연결하지 않았습니다."
    if records:
        info = "수집 당시 기록입니다. 참가 자격과 최신 변경 내용은 원문에서 확인하세요."
    if any(row.get("year_inferred") for row in records):
        info += " 게시일과 예정일로 연도를 추정한 항목이 있어 회계연도 확인이 필요합니다."
    if data.get("errors") or data.get("partial"):
        info += " 일부 조회가 실패했습니다."
    docs["g2b"] = {"status": f"{len(records)}건 대조" if records else "미확인",
                   "quotes": [], "source": "", "note": info, "records": records}
    if getattr(args, "notice", ""):
        from public_package import related_notice
        package = related_notice(args.notice, agency, project, year, args.as_of)
        docs["g2b"]["package"] = package
        if not records:
            docs["g2b"]["status"] = package["status"]
            docs["g2b"]["note"] = "검색으로 찾은 개별 공고입니다. 전체 사업의 낙찰·계약이나 다른 발주 여부는 미확인입니다."
            if package["status"] == "관련 공고 마감" and action == "발주 여부 확인":
                action, reason = "다른 발주 확인", "확인한 개별 공고는 마감됐습니다. 사업 예산 전체를 영업 기회로 잡지 말고 다른 품목의 공고를 따로 확인하세요."
    return dict(agency=agency, project=project, year=year, as_of=args.as_of.isoformat(),
                comparison=comparison(docs, project, year),
                demo=args.command=="demo" or bool(path and path.resolve() == (SAMPLES/"records.json").resolve()), action=action, reason=reason, docs=docs,
                search=search_links(agency, project, year), review_required=True, sent=False,
                eligibility_status="not_assessed")


def md(text):
    return re.sub(r"([\\`*_{}\[\]<>|!#~])", r"\\\1", clean(str(text)))


def markdown(report):
    name = f"{report['agency']} · {report['project']} ({report['year']})"
    lines = ["# " + ("[가상 실습] " if report["demo"] else "") + md(name), "",
             f"검토 기준일 {report['as_of']} · 자격 미판정 · 자동 발송 없음", "",
             f"**{report['action']}**  ", report["reason"], ""]
    if report.get("comparison"):
        lines += ["## 금액 대조", ""] + ["- " + md(t) for t in report["comparison"]] + [""]
    for key, (label, question) in SOURCES.items():
        doc = report["docs"][key]
        lines += [f"## {label} · {question}", "", f"**{doc['status']}**  ", doc["note"], ""]
        for quote in doc["quotes"]:
            lines.extend(["> " + md(quote), ""])
        for item in doc.get("candidates", []):
            lines.append(f"- [{md(item['file'])} · PDF {item['page']}쪽](<{item['source']}#page={item['page']}>)")
        for row in doc.get("history", []):
            lines.extend([f"- [{row['label']} · {md(row['file'])} · PDF {row['page']}쪽](<{row['source']}#page={row['page']}>) · **{row['amount_won']:,}원**",
                          f"  - {md(row['quote'])} · {md(row['unit'])} · {md(row['basis'])}"])
        if doc.get("index"):
            lines.append(f"[공식 게시 페이지](<{doc['index']}>)")
        if doc.get("package"):
            package = doc["package"]
            lines += [f"[{package['status']}](<{package['source']}>)", *["> "+md(q) for q in package["quotes"]], package["note"]]
        source = doc["source"]
        if source:
            lines.append(f"[원문](<{source}>)" if source.startswith("https://") else "로컬 자료 · " + md(source))
        for row in doc.get("records", []):
            when = {"order_plan":"발주 예정", "prespec":"의견 기한", "bid_notice":"마감"}[row["stage"]]
            amount = row["budget"]
            if re.fullmatch("[0-9]{1,18}", amount):
                amount = f"{int(amount):,}원"
            lines += [f"- **{STAGES[row['stage']]} · {STATUSES[row['status']]}** · {md(row['notice_no'])}",
                      f"  - {when} {md(row['expected_period'] or '미확인')} · 금액 {md(amount or '미확인')}",
                      f"  - 조건 · {md(row['conditions'] or '공고문과 첨부파일에서 확인')}"]
            if row["url"] and not report["demo"]:
                lines.append(f"  - [나라장터](<{row['url']}>)")
        lines.append("")
    if not report["demo"]:
        lines += ["## 더 찾아볼 자료", "", " · ".join(
            f"[{name} 검색](<{url}>)" for name, url in report["search"].items()), ""]
    return "\n".join(lines)


def save_note(vault, report):
    folder = Path(vault).expanduser() / PROC / "Public"
    identity = [compact(report["agency"]), compact(report["project"]), report["year"]]
    key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:16]
    target = folder / f"사업-{key}.md"
    if any(p.is_symlink() for p in [folder, folder.parent, folder.parent.parent, target]):
        raise ValueError("심볼릭 링크에 사업 기록을 쓸 수 없습니다.")
    folder.mkdir(parents=True, exist_ok=True)
    return save_vault_note(target, markdown(report), folder / "Updates")


def main(argv=None):
    parser = argparse.ArgumentParser(description="공공영업 자료를 찾아 사업별로 대조합니다.")
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("search", help="지방의정포털 검색과 원문 대조")
    search.add_argument("keyword", help="공개해도 되는 사업·문제 키워드")
    search.add_argument("--limit", type=int, default=5, help="첫 페이지에서 확인할 원문 수 (1~10)")
    review = argparse.ArgumentParser(add_help=False)
    review.add_argument("--agency", required=True, help="기관명")
    review.add_argument("--project", required=True, help="사업명")
    review.add_argument("--year", type=int, required=True, help="회계연도")
    for key in ("minutes", "plan", "budget"):
        review.add_argument("--"+key, default="", help=SOURCES[key][0] + " 공식 URL 또는 파일")
    review.add_argument("--keyword", default="", help="회의록에서 사업명 대신 찾을 표현")
    review.add_argument("--existing-reviewed", action="store_true", help="기존 사용 발언이 대상 기관과 사업에 해당한다고 직접 확인한 경우")
    review.add_argument("--budget-line", default="", help="최종 의결본임을 직접 확인한 예산서의 사업명과 금액이 있는 한 행")
    review.add_argument("--g2b", help="나라장터 감시 원장 또는 조회 JSON")
    review.add_argument("--vault", help="Obsidian 볼트에서 나라장터를 읽고 사업별 검토 노트 갱신")
    review.add_argument("--as-of", type=date.fromisoformat, default=datetime.now(KST).date())
    manual = commands.add_parser("check", parents=[review], help="지정한 자료만 대조")
    auto = commands.add_parser("auto", parents=[review], help="기관명·사업명·연도로 회의록과 업무계획서, 예산서 자동 조사")
    auto.add_argument("--notice", help="에이전트가 별도로 찾은 나라장터 공개 공고 PDF 주소")
    demo = commands.add_parser("demo", help="가상 사례로 공개자료 네 종류 비교 (오프라인)")
    demo.set_defaults(agency="해솔시", project="민원 자동 분류 시스템", year=2027,
                      as_of=date(2027, 3, 5), minutes=str(SAMPLES/"minutes.md"),
                      plan=str(SAMPLES/"plan.md"), budget=str(SAMPLES/"budget.md"),
                      budget_line="민원 자동 분류 시스템 150,000,000원",
                      g2b=str(SAMPLES/"records.json"), vault=None, keyword="", existing_reviewed=False)
    for sub in (manual, auto, demo):
        sub.add_argument("--html", help="한 페이지 보고서를 저장할 .html 경로")
    for sub in (search, manual, auto, demo):
        sub.add_argument("--json", action="store_true", help="JSON 출력")
    args = parser.parse_args(argv)
    try:
        if args.command == "search":
            from public_discovery import discover
            rows = discover(args.keyword, args.limit)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
            else:
                print(f"검색 결과 {len(rows)}건 중 원문 대조 {sum(not r['error'] for r in rows)}건")
                for r in rows:
                    print(f"\n{r['date']}  {r['council']} · {r['title']}\n{r['quote'] or r['error']}\n{r['url']}")
            return 0 if not rows or any(not r["error"] for r in rows) else 1
        report = check(args)
        if args.html:
            from public_report import render_html
            dest = Path(args.html).expanduser()
            if dest.suffix.lower() != ".html" or dest.is_symlink():
                raise ValueError("--html에는 .html 파일 경로를 지정하세요.")
            if args.command != "demo" and any(dest.resolve() == Path(s).expanduser().resolve()
                    for s in [args.minutes, args.plan, args.budget, args.g2b] if s and "://" not in s):
                raise ValueError("보고서를 입력 자료와 다른 경로에 저장하세요.")
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_text(render_html(report), encoding="utf-8")
        if args.vault and not report["demo"]:
            report["note"] = str(save_note(args.vault, report))
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else markdown(report))
        return 1 if any(d["status"] == "열람 실패" for d in report["docs"].values()) else 0
    except (ValueError, OSError) as err:
        print(f"공공영업 조사 오류 · {err}", file=sys.stderr)
        return 2
