"""제품 설명을 공개 검색어로 바꾸고 원문을 확인한 영업 조사 후보만 모은다."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import radar_business
import radar_industry
import radar_investment
import radar_privacy
import radar_public
import radar_minutes
import radar_open
import radar_strategy as strategy
from radar_web import public_url
from search_profile import load_search_profile
from sources_ats import _norm_company_key
from sources_kr_jobs import KST, job_deadline_passed

COLLECT = {"jobs": radar_business.jobs, "funding": radar_business.funding,
           "minutes": radar_minutes.collect, "open": radar_open.collect,
           "outsourcing": radar_public.outsourcing,
           "software": radar_public.software, "investment": radar_investment.collect,
           "industry": radar_industry.collect, "privacy": radar_privacy.collect}
FACILITIES = ("치매안심센터", "복지관", "청소년시설", "청소년센터", "체육센터", "체육시설", "도서관",
              "어린이집", "돌봄센터", "문화센터", "평생학습관", "공공시설", "주차장", "상담센터")
SW = ("챗봇", "정보화전략계획", "민원", "사이버보안", "백업", "클라우드", "데이터", "인공지능",
      "서버", "스토리지", "네트워크", "정보보호", "보안", "상담", "전자결재", "교육", "예약",
      "사이니지", "ICT장비", "전산장비", "도서관리", "문서관리", "정보화", "AI", "ERP", "CRM", "SaaS", "플랫폼", "소프트웨어")
SECTORS = {"반도체": "C26", "자동차": "C30", "배터리": "C28", "철강": "C24", "화학": "C20",
           "식품": "C10", "의약품": "C21", "특장차": "C30"}
MACHINES = ("정밀가공", "홀가공", "동도금", "도금", "레이저", "CNC", "검사장비", "패키징", "생산라인",
            "로봇", "자동화", "기계장치", "장비", "설비", "공장")
STATE = {"watch":"추적", "review":"추가 확인", "closed":"제외"}


def route(product, customer="", context=""):
    # Only constant vocabulary crosses the network boundary. Never send the user profile.
    raw = " ".join([product, customer, context]).casefold()
    data = re.sub(r"\s+", "", raw)
    def has(pattern):
        return bool(re.search(pattern, data, re.I))
    def matches(values):
        return [v for v in values if (re.search(r"(?<![a-z])" + v.casefold() + r"(?![a-z])", raw)
                                     if v.isascii() else v in data)]
    def add(key, name, terms, reason):
        choices.append(dict(id=key, name=name, terms=list(dict.fromkeys(terms)),
                            reason=reason, rows=[], warnings=[]))

    choices = []
    public = has("공공|정부|지자체|지방자치|시청|구청|군청|공기업|교육청|공무원|공단|b2g|행정기관")
    private = has("민간(?!위탁)|기업용|병의원|치과|중소기업|대기업|법인고객|스타트업|사기업|쇼핑몰|이커머스|b2b|제조사|제조업")
    sites = matches(FACILITIES)
    if not sites and has("노인복지|사회복지|돌봄|체육관|체육시설|치매|청소년|위탁운영|민간위탁"):
        sites = (["치매안심센터"] if has("치매") else ["체육시설"] if has("체육") else
                 ["청소년시설"] if has("청소년") else ["돌봄센터"] if has("돌봄") else ["복지관"])
    if sites and not (private and not public and not has("위탁")):
        add("outsourcing", "민간위탁 동의안", sites,
            f"{sites[0]} 등 시설의 운영을 위탁할 때, 관련 지자체와 향후 운영사 중 누가 구매할지 확인할 수 있습니다.")
    factory = has("제조|산업단지|산단|공장|생산라인|가공장비|산업용|산업안전|창고|물류|스마트팩토리|기계장치|물류센터")
    sectors = matches(SECTORS)
    factory = factory or bool(sectors and has("장비|설비|생산|부품|가공"))
    if factory and (private or not public):
        machines = matches(MACHINES)
        if has("장비|설비|기계|생산라인|가공|도금|증설|공장자동화|스마트팩토리|로봇|산업자동화|물류자동화"):
            add("investment", "증권신고서·투자설명서", sectors + machines or ["설비"],
                "설비 투자를 계획한 기업의 공시에서 관련 공정, 예정 금액과 설치 시기를 찾습니다.")
        if (has("산단|산업단지|입주|공장|창고|물류|산업안전|스마트팩토리|신축|이전")
                or (machines and has("제조업|제조사"))):
            add("industry", "산업단지 입주수요조사", sectors + matches(["공장","물류","자동화"]) or ["공장"],
                "새 부지에서 시설이나 물류 설비가 필요해질 수 있어 입주를 희망한 기업을 찾습니다. 계약 여부는 미확인입니다.")
    support = has("고객상담|고객센터|고객지원|채팅|고객응대|고객관리|고객문의|헬프데스크|채널톡|챗봇|상담이력|상담요약|cs자동화|zendesk|intercom")
    marketing = has("마케팅|crm|세일즈포스|salesforce|캠페인|고객데이터|hubspot")
    if (support or marketing) and (not public or private):
        add("privacy", "개인정보 처리방침 변경 공지", ["상담"] if support else ["마케팅"],
            "기존 상담·마케팅 도구와 연결할 수 있는 서비스를 찾습니다. 도구 명시는 교체 의사를 뜻하지 않습니다.")
    sw = matches(SW)
    if matches(["ISP", "BPR", "정보화전략"]):
        sw = ["ISP", "정보화전략계획"]
    if not sw and (has("전산|시스템|업무자동화|디지털전환") or matches(["SW", "ICT"])):
        sw = ["정보화"]
    if sw and (public or (not private and not factory and not support and not marketing and
                          (has("소프트웨어|시스템|클라우드|saas|서버|보안|데이터|ai|플랫폼|정보화") or not sites))):
        add("software", "공공SW 수요예보", sw[:2],
            "공공기관이 구매·구축을 계획한 사업에서 예상 규모와 발주 시기를 확인합니다. 현재 입찰 상태는 별도 확인이 필요합니다.")
    return choices


def _items(value):
    items = value if isinstance(value, list) else re.split("[,\n]", str(value or ""))
    return [s.strip().casefold() for s in items if isinstance(s, str) and s.strip()]


def explain_fit(channel, row):
    source = channel["id"]
    if row["status"] == "closed":
        return "완료·종료 근거가 있어 이번 제안에서 제외합니다."
    if channel.get("signal"):
        matches = [t for t in channel["terms"] if t.replace(" ", "").lower() in
                   (row["title"] + row["quote"]).replace(" ", "").lower()]
        context = " · ".join(matches) + " 관련 자료입니다. " if matches else ""
        return context + "추가로 확인할 내용 · " + channel["signal"]
    if source == "investment":
        matched = [t for t in channel["terms"] if t.casefold() in row["title"].casefold()]
        if "자동화" in channel["terms"] and "자동화" not in matched:
            return "설비 투자 항목입니다. 자동화가 필요한 공정인지 구매 범위를 확인하세요."
        return f"공시에 제품 관련 항목인 {', '.join(matched)} 투자 계획이 기재됐습니다."
    if source == "industry":
        return "입주 의향을 밝힌 기업입니다. 새 사업장의 설비 배치나 물류 동선이 정해지기 전인지 확인할 수 있습니다."
    if source == "privacy":
        tool = row["title"].split(" · ")[-1]
        if row["status"] == "closed":
            return f"{tool} 연동을 제안할 근거가 사라졌습니다."
        task = "상담 이력 통합" if "상담" in channel["terms"] else "고객 데이터 연동"
        return f"{tool} 관련 위탁 내역이 있어 {task}이 필요한지 확인할 수 있습니다."
    if source == "outsourcing":
        return "위탁 범위에 제품과 관련된 업무가 있는지 확인한 뒤, 지자체와 선정된 운영사 중 구매 주체를 좁히세요."
    if "ISP" in row["title"].upper():
        return "정보화 전략을 세우는 사업입니다. 후속 시스템 구축은 따로 추적하세요."
    return "등록된 사업 범위에서 제공할 수 있는 기능과 공급 조건을 확인하세요."


def investigate(profile, limit=4, plan=False, *, strategy_plan=None, planner="기본 규칙"):
    product = profile["product"].strip()
    customer = str(profile.get("customer") or "").strip()
    day = datetime.now(KST).date()
    if strategy_plan is None:
        choices = route(product, customer, str(profile.get("value_proposition") or ""))
        if not choices and profile.get("keywords"):
            choices = route(product, customer, str(profile.get("value_proposition") or "") + " " +
                            " ".join(_items(profile.get("keywords"))))
    else:
        proposal = strategy.validate(strategy_plan)
        choices = [dict(c, name=strategy.CHANNELS[c["id"]], rows=[], warnings=[]) for c in proposal["channels"]]
    report = dict(as_of=day.isoformat(), product=product, customer=customer, channels=choices,
                  excluded=0, plan=plan, planner=planner)
    if strategy_plan is not None:
        report["analysis"] = {key: proposal[key] for key in strategy.FIELDS}
        if proposal["question"]:
            report["message"] = proposal["question"]
    elif not choices:
        report["message"] = "기본 규칙으로 맞는 경로를 찾지 못했습니다. Hermes 대화에서 제품 설명으로 조사를 요청하거나 로컬 모델을 연결하세요."
    if plan or not choices:
        return report
    blocked = {_norm_company_key(s) for s in _items(profile.get("do_not_contact"))} - {""}
    negatives = _items(profile.get("exclude_keywords"))

    def run(channel):
        source = channel["id"]
        if source == "industry" and not shutil.which("pdftotext"):
            return [], ["산업단지 PDF를 읽으려면 Poppler의 pdftotext를 설치하세요."]
        try:
            return COLLECT[source](channel["terms"], max(12, limit * 3), day)
        except Exception as exc:
            # A broken source must not suppress other results or expose request parameters.
            return [], [f"조회 실패 ({type(exc).__name__}). 원문 형식과 연결 상태를 확인하세요."]

    seen = set()
    with ThreadPoolExecutor(3) as pool:
        for channel, (rows, warnings) in zip(choices, pool.map(run, choices)):
            channel["warnings"] = warnings
            terms = channel["terms"]
            for r in rows:
                if not all(r.get(k) for k in ("company","title","stage","quote","next_step","evidence_url")):
                    report["excluded"] += 1
                    continue
                url = r["evidence_url"]
                body = " ".join(str(r.get(k,"")) for k in ("company","title","quote","details")).casefold()
                key = (channel["id"], _norm_company_key(r["company"]), r["title"].casefold())
                if (not public_url(url) or key in seen or any(t in body for t in negatives)
                        or any(t in _norm_company_key(body) for t in blocked)
                        or radar_privacy.UNSAFE.search(r["quote"])):
                    report["excluded"] += 1
                    continue
                if channel["id"] == "industry":
                    codes = [SECTORS[t] for t in terms if t in SECTORS]
                    if codes and not any(c in r["details"]["industry_codes"] for c in codes):
                        report["excluded"] += 1
                        continue
                    if codes:
                        r["status"] = "review"
                        r["next_step"] = "업종 대분류만 일치합니다. 세부 생산품과 실제 입주계약을 확인하세요."
                if channel["id"] == "investment" and strategy_plan is None:
                    title = r["title"].casefold()
                    sectors = [t for t in terms if t in SECTORS]
                    machinery = [t for t in terms if t in MACHINES[:8]]
                    if (any(group and not any(t.casefold() in title for t in group) for group in (sectors, machinery))
                            or (re.search("건축|공사비|토지|매입비", title)
                                and not re.search("건축|토지|시공|건설", product))):
                        report["excluded"] += 1
                        continue
                r["fit"] = explain_fit(channel, r)
                seen.add(key)
                channel["rows"].append(r)
                if len(channel["rows"]) == limit:
                    break
    return report


def summary(report, markdown=False):
    def clean(value):
        s = " ".join(value.split())
        return re.sub(r"([\\\[\]<>*_#\x60|!])", r"\\\1", s) if markdown else s
    lines = [f"# {clean(report['product'])} · {report['as_of']}", ""]
    if report["customer"]:
        lines.append("대상 고객 · " + clean(report["customer"]))
    lines.append("조사 방식 · " + clean(report["planner"]))
    for field, value in report.get("analysis", {}).items():
        if value:
            lines.append(strategy.FIELDS[field] + " · " + clean(value))
    if report.get("message"):
        lines.append(clean(report["message"]))
    for c in report["channels"]:
        lines += ["", f"## {c['name']} · {', '.join(c['terms'])}", c["reason"]]
        if c.get("signal"):
            lines.append("찾을 근거 · " + clean(c["signal"]))
        for w in c["warnings"]:
            lines.append("주의 · " + clean(w))
        if not c["rows"] and not report["plan"]:
            lines.append("이번 조회에서 원문으로 확인한 후보가 없습니다.")
        for r in c["rows"]:
            lines += ["", f"### {STATE[r['status']]} · {clean(r['company'])} · {clean(r['title'])}",
                      " · ".join(filter(None,[r["date"], clean(r["stage"]), clean(r["quote"])])),
                      clean(r["fit"]), clean(r["next_step"])]
            url = r["evidence_url"]
            lines.append("[원문](" + quote(url, safe=":/%?&=#,+") + ")" if markdown else url)
    lines += ["", f"필터로 제외한 자료 {report['excluded']}건 · 구매 의사 미확인 · 자동 발송 없음"]
    return "\n".join(lines) + "\n"


def save_note(vault, report):
    root = Path(vault).expanduser().resolve()
    folder = root / "Market Intelligence" / "Radar"
    if not folder.resolve().is_relative_to(root):
        raise ValueError("볼트 외부 경로")
    folder.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^\w가-힣]+", "-", report["product"])[:45].strip("-") or "제품"
    base = f"{report['as_of']}-{slug}"
    for i in range(1, 1000):
        path = folder / (base + (f"-{i}" if i > 1 else "") + ".md")
        try:
            with path.open("x", encoding="utf-8") as f:
                f.write(summary(report, markdown=True))
            return path
        except FileExistsError:
            continue
    raise ValueError("저장할 이름을 지정할 수 없습니다.")


MODEL_FAILURE = (OSError, ValueError, TypeError, KeyError, OverflowError, AttributeError)


def _active(report):
    return [r for c in report["channels"] for r in c["rows"] if r["status"] != "closed"]


def research(profile, limit, plan, runtime):
    proposal = strategy.generate(runtime, profile)
    method = strategy.runtime_label(runtime)
    reports = []
    for attempt in range(2):
        current = investigate(profile, limit if plan else min(20, limit + 3), plan,
                              strategy_plan=proposal, planner=method)
        if plan or not current["channels"]:
            return current
        reports.append(current)
        rows = _active(current)
        try:
            selected = strategy.relevant(runtime, profile, rows)
        except MODEL_FAILURE:
            current["review_state"] = "pending"
            current["message"] = "모델이 관련성을 검토하지 못했습니다. 원문을 직접 대조하세요."
            for row in rows:
                row["status"] = "review"
            selected = set(range(len(rows)))
        retain = {id(rows[i]) for i in selected}
        current["excluded"] += len(rows) - len(retain)
        for channel in current["channels"]:
            channel["rows"] = [r for r in channel["rows"] if r["status"] == "closed" or id(r) in retain][:limit]
        if _active(current) or attempt:
            break
        if all(c["warnings"] and not c["rows"] for c in current["channels"]) and not rows:
            current["message"] = "모든 채널에서 조회 오류가 발생했습니다. 수요가 없는 것으로 판단할 수 없습니다."
            break
        # Refinement can select observed public phrases only. No page controls a tool call.
        previous = {c["id"]: c["terms"] for c in current["channels"]}
        try:
            alternative = strategy.refine(runtime, profile, proposal)
        except MODEL_FAILURE:
            alternative = None
        if alternative:
            alternative = strategy.focus_public_tasks(alternative, profile["product"])
        if not alternative or {c["id"]: c["terms"] for c in alternative["channels"]} == previous:
            try:
                alternative = strategy.generate(runtime, profile,
                    "첫 조사에 적합한 원문이 없었다. 더 짧은 현장 용어와 다른 출처로 다시 설계한다. "
                    + json.dumps(previous, ensure_ascii=False))
            except MODEL_FAILURE:
                break
        if not alternative["channels"] or {c["id"]: c["terms"] for c in alternative["channels"]} == previous:
            break
        proposal = alternative
    if len(reports) > 1:
        first, last = reports
        last["message"] = "첫 조사에서 적합한 후보를 찾지 못해 검색어와 자료를 다시 골랐습니다. " + last.get("message", "")
        seen = {r["evidence_url"] for c in last["channels"] for r in c["rows"]}
        for c in first["channels"]:
            c["rows"] = [r for r in c["rows"] if r["evidence_url"] not in seen]
            c["name"] += " · 첫 조사"
        last["channels"].extend(first["channels"])
        last["excluded"] += first["excluded"]
    return reports[-1]


def reviewed(path, keep, *, today=None):
    """Select from a prior discovery run. The reviewing agent cannot create a new evidence row."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("review_state") != "pending":
        raise ValueError("먼저 대화 에이전트 계획으로 조사하세요.")
    order = list(dict.fromkeys(int(t) for t in keep.split(","))) if keep != "none" else []
    accepted = set(order)
    day = today or datetime.now(KST).date()
    for channel in data["channels"]:
        if channel["id"] == "jobs":
            for row in channel["rows"]:
                if job_deadline_passed(row.get("deadline_at"), day):
                    row["status"] = "closed"
                    row["next_step"] = "마감된 채용입니다. 새 공고를 확인하세요."
                    row["fit"] = "마감되어 이번 제안에서 제외합니다."
    ids = {r["ref"] for r in _active(data)}
    if not accepted <= ids:
        raise ValueError("종료 또는 확인되지 않은 자료는 선택할 수 없습니다.")
    for c in data["channels"]:
        data["excluded"] += sum(r["ref"] not in accepted and r["status"] != "closed" for r in c["rows"])
        c["rows"] = [r for r in c["rows"] if r["ref"] in accepted or r["status"] == "closed"]
        c["rows"].sort(key=lambda row: order.index(row["ref"]) if row["ref"] in accepted else len(order))
        for r in c["rows"]:
            if c["id"] == "jobs" and r["ref"] in accepted:
                r["priority"] = order.index(r["ref"]) + 1
                if r.get("detail_verified") and r["quote"] != r["title"]:
                    basis = "공고 본문에 담당 업무가 나옵니다."
                elif r["quote"].startswith("분야"):
                    basis = "직무 분류에서 찾은 단서입니다. 실제 담당 범위는 확인이 필요합니다."
                else:
                    basis = "공고 제목에서 찾은 단서입니다. 상세 업무를 확인하세요."
                r["fit"] = " ".join(filter(None, (basis, c.get("signal"))))
            if not public_url(r["evidence_url"]):
                raise ValueError("원문을 확인할 수 없습니다.")
    # Same file can be passed to the existing job_signal importer. Never export closed rows.
    if any(c["id"] == "jobs" for c in data["channels"]):
        data["records"] = [dict(company=r["company"], title=r["title"], description=r["quote"],
                                url=r["evidence_url"], published_at=r.get("date") or None,
                                deadline_at=r.get("deadline_at") or None,
                                source=r.get("source_label") or "jobs")
                           for c in data["channels"] if c["id"] == "jobs"
                           for r in c["rows"] if r["status"] != "closed"]
    data["review_state"] = "reviewed"
    data["message"] = "대화 에이전트가 제품과 원문의 관련성을 대조했습니다. 실제 구매 여부는 추가 확인이 필요합니다."
    return data


def execute(profile, args):
    if args.strategy:
        try:
            raw = sys.stdin.read(32769) if args.strategy == "-" else Path(args.strategy).read_text(encoding="utf-8")
            if len(raw) > 32768:
                raise ValueError
            data = investigate(profile, args.limit, args.plan, strategy_plan=json.loads(raw),
                               planner="대화 에이전트의 제품 분석")
            if not args.plan and data["channels"]:
                data["review_state"] = "pending"
                data["message"] = "관련성 검토 전 자료입니다. 제품 용도와 구매 주체가 일치하는지 원문을 대조하세요."
                for i, row in enumerate((r for c in data["channels"] for r in c["rows"]), 1):
                    row["ref"] = i
            return data
        except (ValueError, OSError, RecursionError):
            raise ValueError("조사 계획이 유효하지 않아 검색하지 않았습니다. --brief로 형식을 확인하세요.") from None
    if args.planner == "rules":
        return investigate(profile, args.limit, args.plan)
    try:
        with strategy.local_runtime() as runtime:
            return research(profile, args.limit, args.plan, runtime)
    except MODEL_FAILURE:
        if args.planner == "local":
            raise ValueError("로컬 모델 실행 또는 계획 검증에 실패했습니다. Ollama 설치와 모델을 확인하세요.") from None
        result = investigate(profile, args.limit, args.plan)
        result["planner"] = "로컬 모델 사용 불가 · 기본 규칙 사용"
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="구매 상황을 분석해 근거가 남을 채널과 검색어를 선택합니다.")
    parser.add_argument("--product", help="제품이 하는 일과 쓰는 업종")
    parser.add_argument("--customer", help="주요 고객")
    parser.add_argument("--config", type=Path, help="저장한 영업 프로필 또는 setup.json")
    parser.add_argument("--limit", type=int, default=4, help="채널당 최대 표시 건수 (1~20)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--review", type=Path, help="에이전트가 대조한 이전 --strategy JSON 파일")
    parser.add_argument("--keep", help="검토 후 남길 자료 번호 목록 또는 none")
    mode.add_argument("--strategy", help="대화 에이전트가 작성한 계획 JSON 파일 또는 표준 입력(-)")
    mode.add_argument("--planner", choices=["auto", "local", "rules"], default="rules",
                      help="기본은 규칙만 사용. local과 auto는 기존 로컬 모델 사용")
    mode.add_argument("--brief", action="store_true", help="대화 에이전트용 지침과 형식 출력")
    parser.add_argument("--plan", action="store_true", help="검색 없이 채널과 선정 이유 확인")
    parser.add_argument("--json", action="store_true", help="표준 출력에 JSON 표시")
    parser.add_argument("--html", type=Path, help="브라우저용 보고서 파일")
    parser.add_argument("--vault", type=Path, help="Obsidian 조사 노트 저장")
    args = parser.parse_args(argv)
    if not 1 <= args.limit <= 20:
        parser.error("--limit 범위는 1~20입니다.")
    if args.review is not None or args.keep is not None:
        if not args.review or not args.keep or args.plan:
            parser.error("--review와 --keep을 함께 사용하세요.")
        try:
            report = reviewed(args.review, args.keep)
        except (ValueError, OSError, TypeError, KeyError, AttributeError):
            parser.error("검토 자료 또는 선택 번호를 확인하세요.")
        return output(report, args)
    if args.plan and (args.html or args.vault):
        parser.error("--plan은 조회와 저장을 생략합니다.")
    try:
        data = load_search_profile(args.config)
    except (OSError, ValueError):
        parser.error("제품 설정 JSON을 확인하세요.")
    if args.product is not None:
        for key in ("keywords", "value_proposition", "customer"):
            data.pop(key, None)
        data["product"] = args.product
    if args.customer is not None:
        data["customer"] = args.customer
    if not isinstance(data.get("product"), str) or not data["product"].strip():
        parser.error("--product에 제품 설명을 적거나 제품 프로필을 저장하세요.")
    if args.brief:
        print(json.dumps({"task": strategy.prompt(data), "schema": strategy.SCHEMA}, ensure_ascii=False))
        return 0
    try:
        report = execute(data, args)
    except ValueError as error:
        parser.error(str(error))
    return output(report, args)


def output(report, args):
    if args.html:
        from radar_report import render
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(render([report]), encoding="utf-8")
    if args.vault and report.get("review_state") != "pending" and any(c["rows"] for c in report["channels"]):
        save_note(args.vault, report)
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else summary(report))
    return 0 if report["channels"] else 2
