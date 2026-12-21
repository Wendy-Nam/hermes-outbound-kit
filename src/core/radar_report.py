"""Standalone HTML for product-specific sales research."""
from __future__ import annotations

import re
from html import escape
from urllib.parse import parse_qsl, urlsplit

from radar_web import public_url
from radar_strategy import FIELDS


CSS = """
* { box-sizing: border-box; }
:root {
  color-scheme: light;
  --text: #15333d; --muted: #4b6168; --green: #006352; --border: #d6e2df;
  --page: #f5f8f7; --tint: #e8f4ee; --warning: #684211;
}
body {
  margin: 0; background: var(--page); color: var(--text);
  font: 16px/1.6 system-ui, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif;
  overflow-wrap: anywhere;
}
main { max-width: 1040px; margin: auto; padding: 42px 28px 64px; }
header { border-top: 4px solid var(--green); padding-top: 24px; }
h1, h2, h3, h4 { margin: 0; line-height: 1.32; }
h1 { font-size: clamp(2rem, 5.2vw, 3.1rem); letter-spacing: -.045em; }
h2 { font-size: clamp(1.4rem, 3.5vw, 2rem); letter-spacing: -.025em; }
h3 { font-size: 1.23rem; }
h4 { font-size: 1.07rem; }
p { margin: 0; }
.brand, .label { font-weight: 750; font-size: .85rem; }
.brand { color: var(--green); margin-bottom: 8px; }
.intro { margin-top: 12px; max-width: 55ch; color: var(--muted); }
a { color: var(--green); font-weight: 680; text-underline-offset: .19em; }
a:focus-visible { outline: 2px solid currentColor; outline-offset: 4px; border-radius: 2px; }
nav { margin-top: 26px; border: 1px solid var(--border); padding: 14px 20px; border-radius: 12px; background: white; }
nav ol { margin: 6px 0 0; padding-left: 1.4rem; }
.product { margin-top: 36px; }
.product-header { padding: 20px 24px; background: #143e39; color: white; border-radius: 12px; }
.product-header .label, .product-header .meta { color: #c2e8dd; }
.product-header .meta { margin-top: 10px; }
.metrics, .terms { margin: 10px 0 0; }
.metrics { font-weight: 650; }
.meta, .terms, .status, .note { font-size: .88rem; }
.product-header + .card { margin: 14px 0 8px; }
.card dd + dt { margin-top: 10px; }
.channel { margin-top: 24px; }
.channel-head { border-bottom: 1px solid var(--border); padding-bottom: 10px; }
.reason { margin-top: 6px; }
.terms, .meta, .note { color: var(--muted); }
.warnings { background: #fff6e9; color: var(--warning); margin: 12px 0 0; border-radius: 8px; padding: 10px 12px 10px 32px; font-size: .9rem; }
.cards { display: grid; gap: 12px; margin-top: 12px; }
.card { padding: 18px 20px; border-radius: 12px; border: 1px solid var(--border); background: white; }
.card-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 7px; }
.card-head p { color: var(--green); font-weight: 750; }
.status { border-radius: 999px; padding: 3px 10px; font-weight: 700; background: #f0f3f2; color: var(--muted); }
.status.watch { background: var(--tint); color: var(--green); }
.status.review { background: #fff6e9; color: var(--warning); }
.stage { margin-top: 6px; }
.evidence { margin: 12px 0; padding: 10px 12px; border-left: 3px solid #56897d; background: #f3f7f6; border-radius: 0 6px 6px 0; }
.evidence p + p { margin-top: 4px; }
dl { margin: 10px 0; }
dt { font-weight: 700; }
dd { margin: 3px 0 0; }
.empty { padding: 12px 0; color: var(--muted); }
@media (max-width: 600px) {
  main { padding: 20px 16px 38px; }
  .product-header, .card { padding: 15px; }
}
@media print {
  body { background: white; }
  main { max-width: none; padding: 0; }
  .product-header, .product-header .label, .product-header .meta { color: var(--text); background: white; }
  .product-header { border: 1px solid var(--border); }
  .card { break-inside: avoid; }
}
"""

STATUS = {"watch": "추적 후보", "review": "추가 확인", "closed": "제외"}

CAVEATS = {
    "minutes": "의회 발언만으로 예산 확정 여부를 알 수 없습니다. 사업계획, 확정예산과 발주 내역을 이어서 확인하세요.",
    "open": "공식 공고의 원문을 확인했습니다. 지원 대상과 발주 주체는 다를 수 있습니다. 첨부문서의 마감일과 정정 여부를 확인하세요.",
    "software": "수요예보의 금액과 분기는 계획 기준입니다. 같은 사업의 최신 발주 상태를 확인하세요.",
    "outsourcing": "운영기관, 계약 종료일과 후속 공모 일정은 최신 공고나 선정 결과에서 확인하세요.",
    "investment": "투자 계획의 변경 여부와 실제 장비 발주는 최신 정정 공시와 구매 공고로 확인하세요.",
    "industry": "입주 수요 조사는 기업의 입주 의향을 보여줍니다. 입주 계약과 설비 구매 계획은 후속 자료에서 확인하세요.",
    "industrial": "입주 수요 조사는 기업의 입주 의향을 보여줍니다. 입주 계약과 설비 구매 계획은 후속 자료에서 확인하세요.",
    "privacy": "위탁 목록과 변경 내용을 통해 업무에 쓰이는 도구를 살펴볼 수 있습니다. 최근 계약 및 운영 방식은 별도 확인이 필요합니다.",
}

SECRET_PARAMETERS = {"apikey", "servicekey", "token", "password", "accesstoken", "sessionid"}


def _text(value: object) -> str:
    return escape(str(value) if value is not None else "")


def _link(value: object, label: str = "원문 열기") -> str:
    if not isinstance(value, str) or re.search(r'[\s<>"\']', value) or not public_url(value):
        return ""
    if any(re.sub("[^a-z]", "", name.lower()) in SECRET_PARAMETERS
           for name, _ in parse_qsl(urlsplit(value).query)):
        return ""
    return f'<a href="{escape(value, quote=True)}" rel="noreferrer">{label}</a>'


def _card(row: dict) -> str:
    status = row.get("status")
    if status not in STATUS:
        status = "review"
    page = row.get("page")
    label = f"원문 {page}쪽 열기" if type(page) is int and page > 0 else "원문 열기"
    link = _link(row.get("evidence_url"), label)
    amount = row.get("amount_won")
    amount_label = f'<p class="meta">자료 기재 금액 {amount:,}원</p>' if type(amount) is int and amount > 0 else ""
    when = row.get("date")
    date_label = f'<span> · {escape(when)}</span>' if isinstance(when, str) and when else ""
    details = row.get("details")
    detail_label = f'<p class="meta">{_text(details)}</p>' if isinstance(details, str) and details else ""
    notice_link = _link(details.get("notice_url"), "공식 고시 열기") if isinstance(details, dict) else ""
    if notice_link:
        detail_label += f'<p>{notice_link}</p>'
    priority = row.get("priority")
    rank = f"{priority}순위 · " if type(priority) is int and priority > 0 else ""
    fit = f'<dl><dt>제품과의 연결</dt><dd>{_text(row["fit"])}</dd></dl>' if row.get("fit") else ""
    parts = [
        '<article class="card"><div class="card-head">',
        f'<p>{rank}{_text(row.get("company"))}</p><span class="status {status}">{STATUS[status]}</span></div>',
        f'<h4>{_text(row.get("title"))}</h4>',
        f'<p class="meta stage">{_text(row.get("stage"))}{date_label}</p>',
        '<div class="evidence"><p class="label">원문에서 확인한 내용</p>',
        f'<p>{_text(row.get("quote"))}</p>{amount_label}{detail_label}</div>',
        fit,
        f'<dl><dt>다음 확인</dt><dd>{_text(row.get("next_step"))}</dd></dl>',
        link or '<p class="note">표시할 수 있는 원문 링크가 없습니다.</p>',
        '</article>',
    ]
    return "".join(parts)


def _channel(channel: dict, planned: bool = False) -> str:
    reason = f'<p class="reason">{_text(channel["reason"])}</p>' if channel.get("reason") else ""
    terms = " · ".join(_text(term) for term in channel.get("terms", []))
    terms_label = f'<p class="terms"><span class="label">선정 키워드</span> {terms}</p>' if terms else ""
    if channel.get("signal"):
        terms_label += f'<p class="terms"><span class="label">찾을 근거</span> {_text(channel["signal"])}</p>'
    caveat = channel.get("caveat") or CAVEATS.get(channel.get("id"), "")
    note = f'<p class="note terms">{_text(caveat)}</p>' if caveat else ""
    warnings = channel.get("warnings", [])
    warning_list = ("<ul class=\"warnings\">" + "".join(f"<li>{_text(w)}</li>" for w in warnings)
                    + "</ul>") if warnings else ""
    rows = channel.get("rows", [])
    if rows:
        results = '<div class="cards">' + "".join(_card(row) for row in rows) + "</div>"
    elif planned:
        results = '<p class="empty">검색 계획만 표시합니다.</p>'
    else:
        message = "확인한 후보가 없습니다. 위 조회 상태를 참고하세요." if warnings else "이 채널에서 제품과 맞는 원문 근거를 찾지 못했습니다."
        results = f'<p class="empty">{message}</p>'
    return (f'<section class="channel"><div class="channel-head"><h3>{_text(channel.get("name"))}</h3>'
            f'{reason}{terms_label}{note}</div>{warning_list}{results}</section>')


def _product(report: dict, index: int) -> str:
    channels = report.get("channels", [])
    planned = report.get("plan") is True or report.get("planned") is True or report.get("mode") == "plan"
    excluded = report.get("excluded", 0)
    count = sum(row.get("status") != "closed" for channel in channels for row in channel.get("rows", []))
    closed = sum(row.get("status") == "closed" for channel in channels for row in channel.get("rows", []))
    customer = report.get("customer")
    date_label = _text(report.get("as_of"))
    customer_label = f'<p class="meta"><span class="label">대상 고객</span> {_text(customer)}</p>' if customer else ""
    metrics = f'조회 채널 {len(channels)}개 · 후보 {count}건'
    if closed:
        metrics += f' · 근거상 제외 {closed}건'
    if type(excluded) is int and excluded > 0:
        metrics += f' · 검토에서 걸러진 자료 {excluded}건'
    if planned:
        metrics = f'검색 계획 · 예정 채널 {len(channels)}개'
    analysis = "".join(f"<dt>{label}</dt><dd>{_text(report['analysis'][field])}</dd>"
                       for field, label in FIELDS.items() if report.get("analysis", {}).get(field))
    insight = f'<article class="card"><h3>제품을 이렇게 이해했습니다</h3><dl>{analysis}</dl></article>' if analysis else ""
    if report.get("planner"):
        insight += f'<p class="meta">조사 방식 · {_text(report["planner"])}</p>'
    if channels and report.get("message"):
        insight += f'<p class="note">{_text(report["message"])}</p>'
    if channels:
        results = "".join(_channel(channel, planned) for channel in channels)
    else:
        message = report.get("message") or "이 설명에 맞는 채널을 찾지 못했습니다. 적용 업무나 구매 주체를 제품 설명에 추가해 보세요."
        results = f'<p class="empty">{_text(message)}</p>'
    return (f'<section class="product" id="product-{index}" aria-labelledby="title-{index}">'
            f'<div class="product-header"><p class="label">검색 제품</p>'
            f'<h2 id="title-{index}">{_text(report.get("product"))}</h2>{customer_label}'
            f'<p class="meta"><span class="label">조사 기준일</span> {date_label}</p>'
            f'<p class="metrics">{metrics}</p></div>{insight}{results}</section>')


def render(reports: list[dict]) -> str:
    """Render one or more radar results without external assets or scripts."""
    navigation = ""
    if len(reports) > 1:
        links = "".join(f'<li><a href="#product-{i}">{_text(report.get("product"))}</a></li>'
                        for i, report in enumerate(reports, 1))
        navigation = f'<nav aria-label="제품별 결과"><p class="label">제품별 결과로 이동</p><ol>{links}</ol></nav>'
    content = "".join(_product(report, i) for i, report in enumerate(reports, 1))
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>영업기회 레이더 | Hermes Outbound Kit</title>
<style>{CSS}</style>
</head>
<body><main>
<header>
<p class="brand">Hermes Outbound Kit</p>
<h1>영업기회 레이더</h1>
<p class="intro">제품과 관련된 공개자료를 조사합니다. 결과에서 원문과 다음 확인 사항을 보고 접근 여부를 판단하세요.</p>
</header>
{navigation}{content or '<p class="empty">표시할 조사 결과가 없습니다.</p>'}
</main></body>
</html>
"""
