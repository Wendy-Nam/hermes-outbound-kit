"""Render overseas research as a self-contained Korean HTML report."""

from collections import Counter
from datetime import date
from html import escape
import re
from urllib.parse import parse_qsl, urlsplit

from radar_web import public_url
from world_strategy import LABELS, MARKETS, ROLE

STYLE = """
:root{color-scheme:light;--ink:#182235;--muted:#56637b;--page:#f4f6fb;--line:#dce2ed;
--navy:#14233c;--link:#264faf;--blue:#eaf0ff;--green:#def7ec;--amber:#fff1d5}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:16px/1.65 system-ui,-apple-system,
'Apple SD Gothic Neo','Malgun Gothic',sans-serif;word-break:keep-all;overflow-wrap:anywhere}
main{width:min(100% - 32px,1080px);margin:0 auto;padding:26px 0 68px}
h1,h2,h3,h4,p,dl,dd{margin:0}h1,h2,h3,h4{line-height:1.23;letter-spacing:-.035em}
h1{font-size:clamp(2.1rem,6vw,4rem);margin:12px 0}
h2{font-size:clamp(1.5rem,4vw,2.4rem)}h3{font-size:clamp(1.16rem,3vw,1.45rem)}
h4{font-size:1.14rem}a{color:var(--link);text-underline-offset:.2em;font-weight:650}
a:focus-visible{outline:3px solid #3f64cc;outline-offset:4px;border-radius:4px}
.hero{padding:clamp(22px,5vw,52px);background:var(--navy);color:white;border-radius:24px;
background:linear-gradient(135deg,#14233c,#263f77)}
.hero p{max-width:54ch;color:#e5ecfd}
.brand{color:#bde9d8;font-size:.8rem;font-weight:800;letter-spacing:.07em}
.index,.product,.channel,.record{min-width:0}
.index{margin:20px 0;display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr))}
.index a{background:white;border:1px solid var(--line);padding:10px 13px;border-radius:12px;text-decoration:none}
.index span{display:block;color:var(--muted);font-size:.78rem}
.product{margin-top:48px;scroll-margin-top:20px}
.product-head{border-bottom:2px solid var(--navy);padding-bottom:15px}
.meta{font-size:.84rem;color:var(--muted)}.product-head p,.channel p{margin-top:7px}
.facts{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));
margin:14px 0;background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px}
.facts dt,.details dt{font-size:.8rem;color:var(--muted);font-weight:760}
.facts dd,.details dd{margin-top:3px}.facts dd{font-size:.91rem}
.market-list,.metrics{list-style:none;margin:12px 0;padding:0;display:flex;gap:6px 10px;flex-wrap:wrap}
.metrics li,.market-list li{padding:3px 10px;border-radius:7px;background:var(--blue);font-size:.84rem}
.noise,.notice{padding:10px 14px;background:var(--amber);border-radius:10px;color:#5e420e}
.channel{margin-top:26px;padding:clamp(15px,3.2vw,25px);border:1px solid var(--line);border-radius:18px;background:#fff}
.channel-info{margin:8px 0 12px}.channel-info p{font-size:.92rem}
.noise{padding-left:32px;font-size:.84rem}.empty{color:var(--muted);margin-top:12px}
.records{display:grid;gap:12px;margin-top:15px;grid-template-columns:repeat(auto-fit,minmax(min(100%,335px),1fr))}
.record{border:1px solid var(--line);border-radius:12px;background:#fbfcff;padding:15px;
display:flex;flex-direction:column;gap:9px}
.record.watch{border-top:3px solid #29735e}.record.closed{background:#f5f6f8}
.record p{margin:0}
.tags{display:flex;flex-wrap:wrap;gap:5px}.tag{font-weight:750;font-size:.73rem;padding:3px 7px;
border-radius:5px;background:#e8ecf4;color:#263850}
.tag.watch{background:var(--green);color:#165b49}.tag.closed{color:#444e62}
.tag.pending{background:var(--amber);color:#5e420e}
.quote{border-left:3px solid #9ab0df;background:#eef2fb;padding:8px 10px;border-radius:0 6px 6px 0;font-size:.9rem}
.quote strong{display:block;font-size:.77rem;margin-bottom:3px}
.details{font-size:.9rem}.details dt:not(:first-child){margin-top:8px}
.source{margin-top:auto;padding-top:5px}.back{margin-top:16px;font-size:.85rem}
@media print{body,.product,.channel,.record{background:#fff;color:#111}.hero{background:#fff;color:#111;padding:10px 0}
.hero p,.brand{color:#111}.record{break-inside:avoid}.index,.back{display:none}}
"""

STATES = {"watch": "살펴볼 기회", "review": "검토 필요", "closed": "종료"}
REVIEW = {"reviewed": "검토 완료", "pending": "검토 전 자료", "plan": "조사 계획"}
PRIVATE_QUERY = re.compile(r"auth|token|secret|password|signature|email|code_verifier|passwd|session|api.?key|^key$", re.I)
CHANNEL_NOTES = {
    "canada": "품목별 수입 이력입니다. 현재 발주 여부를 확인하세요.",
    "cordis": "연구 참여 기록입니다. 기술 협력 범위와 과제 일정을 확인하세요.",
    "epa": "환경 인허가 정보입니다. 시설 운영사와 개선 계획을 확인하세요.",
    "ofwat": "실증·연구 과제입니다. 참여사 역할과 후속 계획을 확인하세요.",
    "cases": "공급사가 공개한 도입 이력입니다. 현재 운영사와 유통 범위를 확인하세요.",
}


def _text(value):
    return escape(str(value or ""), quote=True)


def _market(code):
    return MARKETS.get(code, code or "국가 미확인")


def valid_source(value):
    if not isinstance(value, str) or not public_url(value) or re.search(r"\s", value):
        return False
    try:
        query = parse_qsl(urlsplit(value).query, keep_blank_values=True, max_num_fields=100)
    except ValueError:
        return False
    if any(PRIVATE_QUERY.search(name) for name, _ in query):
        return False
    return True


def _source(value):
    if not valid_source(value):
        return ""
    return f'<a href="{_text(value)}" rel="noreferrer nofollow noopener">공개 원문 열기</a>'


def _state(row, as_of):
    try:
        if date.fromisoformat(row.get("deadline") or "") < date.fromisoformat(as_of):
            return "closed"
    except (TypeError, ValueError):
        pass
    return row.get("status") if row.get("status") in STATES else "review"


def _record(row, as_of, review):
    state = _state(row, as_of)
    decision = row.get("decision") or STATES[state]
    if state == "closed":
        decision = STATES[state]
    context = _text(row.get("details"))
    fit = f'<dt>검토 의견</dt><dd>{_text(row["fit"])}</dd>' if row.get("fit") else ""
    follow_up = f'<dt>다음 확인</dt><dd>{_text(row["next_step"])}</dd>' if row.get("next_step") else ""
    dates = []
    if row.get("date"):
        dates.append(f'자료 날짜 {_text(row["date"])}')
    if row.get("deadline"):
        label = "공고 유효기간 종료일" if row.get("role") == "anonymous" else "원문 마감일"
        dates.append(f'{label} {_text(row["deadline"])}')
    details = " · ".join(filter(None, [_text(row.get("stage")), *dates]))
    pending = ' <span class="tag pending">판단 대기</span>' if review == "pending" else ""
    source = _source(row.get("evidence_url")) or '<span class="meta">표시 가능한 원문 링크 없음</span>'
    supplemental = _source(row.get("supplemental_url"))
    supplement = (
        f'<p class="quote"><strong>보강 원문</strong>{_text(row["supplemental_quote"])}</p>'
        f'<p class="source">{supplemental}</p>'
        if supplemental and row.get("supplemental_quote") else ""
    )
    role = ROLE.get(row.get("role"), "역할 미확인")
    role_tag = f'<span class="tag">{_text(role)}</span>' if role != decision else ""
    return f"""<article class="record {state}">
      <div class="tags"><span class="tag">{_text(_market(row.get("country")))}</span>
        {role_tag}
        <span class="tag {state}">{_text(decision)}</span>{pending}</div>
      <h4>{_text(row.get("company") or "이름 비공개")}</h4>
      <p>{_text(row.get("title"))}</p>
      <p class="meta">{details}</p>
      <p class="quote"><strong>원문에서 확인한 내용</strong>{_text(row.get("quote"))}</p>
      {f'<p class="meta">{context}</p>' if context else ''}
      <dl class="details">{fit}{follow_up}</dl>
      <p class="source">{source}</p>{supplement}
    </article>"""


def _channel(section, as_of, review):
    channel = section.get("id")
    label = LABELS.get(channel, channel or "공개 자료")
    name = _text(label)
    markets = " · ".join(_text(_market(c)) for c in section.get("countries", []))
    terms = " · ".join(_text(t) for t in section.get("terms", []))
    explanation = []
    for field, heading in (("reason", "선택 이유"), ("signal", "확인할 내용")):
        if section.get(field):
            explanation.append(f'<p><strong>{heading}</strong> {_text(section[field])}</p>')
    if terms:
        explanation.append(f'<p class="meta">검색어 {terms}</p>')
    if CHANNEL_NOTES.get(channel):
        explanation.append(f'<p class="meta">{_text(CHANNEL_NOTES[channel])}</p>')
    warnings = "".join(f"<li>{_text(warning)}</li>" for warning in section.get("warnings", []))
    rows = sorted(section.get("rows", []), key=lambda row: (
        {"watch": 0, "review": 1, "closed": 3}[_state(row, as_of)] + (row.get("role") == "context")
    ))
    if rows:
        content = f'<div class="records">{"".join(_record(r, as_of, review) for r in rows)}</div>'
    else:
        message = "수집 전 계획입니다." if review == "plan" else "표시할 자료가 없습니다. 조회 제한 안내를 확인하세요." if warnings else "이번 조회에서 기준에 맞는 공개 원문을 찾지 못했습니다."
        content = f'<p class="empty">{message}</p>'
    return f"""<section class="channel">
      <h3>{name}</h3><p class="meta">조사 국가 {markets}</p>
      <div class="channel-info">{"".join(explanation)}</div>
      {f'<ul class="noise">{warnings}</ul>' if warnings else ''}
      {content}
    </section>"""


def _product(report, index):
    date_value = report.get("as_of", "")
    review = report.get("review_state")
    review_label = REVIEW.get(review, "검토 상태 미확인")
    channels = report.get("channels", [])
    rows = [r for c in channels for r in c.get("rows", [])]
    markets = list(dict.fromkeys(code for c in channels for code in c.get("countries", [])))
    counts = Counter(_state(row, date_value) for row in rows)
    sources = {row["evidence_url"] for row in rows if row.get("evidence_url")}
    metrics = [f"채널 {len(channels)}개", f"공개 원문 {len(sources)}건", f"결과 항목 {len(rows)}건"]
    for key, label in (("watch", "살펴볼 기회"), ("review", "검토 필요"), ("closed", "종료")):
        if counts[key]:
            metrics.append(f"{label} {counts[key]}건")
    if report.get("excluded"):
        metrics.append(f'제외 {_text(report["excluded"])}건')
    if report.get("closed_count"):
        metrics.append(f'제외 중 마감·계약 결과·기한 미확인 {_text(report["closed_count"])}건')
    facts = []
    for key, label in (("customer", "요청한 고객"), ("use", "제품의 쓰임"), ("buyer", "예상 구매 구조"), ("avoid", "제외 기준")):
        value = report.get(key)
        if key in ("use", "buyer", "avoid") and not value and isinstance(report.get("analysis"), dict):
            value = report["analysis"].get(key)
        if value:
            facts.append(f"<div><dt>{label}</dt><dd>{_text(value)}</dd></div>")
    question = f'<p class="notice">{_text(report["question"])}</p>' if report.get("question") else ""
    message = f'<p class="notice">{_text(report["message"])}</p>' if report.get("message") else ""
    if review == "pending" and not message:
        message = '<p class="notice">원문 수집이 끝났습니다. 결과별 관련성과 참여 요건을 검토하세요.</p>'
    if not channels and not question:
        question = '<p class="empty">제품에 맞는 조사 경로가 아직 선택되지 않았습니다.</p>'
    markets_html = "".join(f'<li>{_text(_market(code))}</li>' for code in markets)
    return f"""<section class="product" id="product-{index}">
      <header class="product-head"><h2>{_text(report.get("product"))}</h2>
        <p class="meta">{_text(date_value)} · {_text(review_label)} · {_text(report.get("planner"))}</p></header>
      {f'<dl class="facts">{"".join(facts)}</dl>' if facts else ''}
      {f'<ul class="market-list" aria-label="조사 국가">{markets_html}</ul>' if markets else ''}
      <ul class="metrics" aria-label="조사 요약">{"".join(f'<li>{line}</li>' for line in metrics)}</ul>
      {question}{message}
      {"".join(_channel(section, date_value, review) for section in channels)}
      <p class="back"><a href="#top">보고서 처음으로</a></p>
    </section>"""


def render(reports: list[dict]) -> str:
    """Return a standalone report for one or more products."""
    links, products = [], []
    for idx, report in enumerate(reports, 1):
        countries = dict.fromkeys(_market(code) for c in report.get("channels", []) for code in c.get("countries", []))
        summary = " · ".join(countries)
        links.append(f'<a href="#product-{idx}">{_text(report.get("product"))}<span>{_text(summary)}</span></a>')
        products.append(_product(report, idx))
    nav = f'<nav class="index" aria-label="제품별 결과로 이동">{"".join(links)}</nav>' if len(links) > 1 else ""
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>해외영업 기회 보고서 | Hermes Outbound Kit</title>
<style>{STYLE}</style></head><body><main id="top">
<header class="hero"><span class="brand">Hermes Outbound Kit</span>
<h1>해외영업 기회 보고서</h1><p>제품별로 국가와 채널을 고른 이유를 확인하고, 공개 원문과 다음 확인 사항을 살펴보세요.</p></header>
{nav}{"".join(products) or '<p class="empty">표시할 조사 결과가 없습니다.</p>'}
</main></body></html>
"""
