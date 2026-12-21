"""Standalone Korean HTML report for the public sales workflow."""
from __future__ import annotations

from html import escape
import re
from urllib.parse import parse_qsl, urlsplit


CSS = """
* { box-sizing: border-box; }
:root {
  color-scheme: light; --ink: #11284b; --muted: #4c6078; --line: #dce4ed;
  --blue: #123469; --teal: #006252; --teal-bg: #e4f5ef; --soft: #f1f5f9;
}
body { margin: 0; background: #f3f6fa; color: var(--ink); font: 16px/1.65 -apple-system,
       BlinkMacSystemFont, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif; overflow-wrap: anywhere; }
main { max-width: 1032px; margin: auto; padding: 30px 24px 54px; }
header { display: flex; justify-content: space-between; align-items: baseline;
         gap: 14px; padding-bottom: 14px; border-bottom: 1px solid var(--line); }
.brand { font-weight: 800; color: var(--blue); }
.brand span { font-size: .78em; margin-left: .65em; color: var(--muted); font-weight: 600; }
.date, .source, .note, footer { color: var(--muted); font-size: .875rem; }
.hero { padding: 32px 0 23px; }
.meta { margin: 0; color: var(--blue); font-weight: 700; }
h1 { font-size: clamp(1.8rem, 4vw, 2.8rem); line-height: 1.21; margin: 8px 0 16px; }
.demo { background: #fff0ce; color: #755017; border-radius: 4px; padding: 4px 8px;
        font-size: .76rem; vertical-align: middle; margin-left: 8px; font-weight: 700; }
.action { padding: 23px 26px; background: #133364; border-radius: 14px; color: white;
          display: grid; grid-template-columns: minmax(160px, 1fr) minmax(0, 2fr); gap: 10px 22px;
          align-items: center; }
.action .label { color: #a5e6d9; }
.action h2 { margin: 2px 0 0; font-size: 1.35rem; line-height: 1.35; }
.action p { margin: 0; color: #eef4fb; }
.label { font-size: .8rem; font-weight: 700; }
.evidence { display: grid; gap: 14px; margin-top: 22px; }
.card { background: white; border: 1px solid var(--line); border-radius: 12px; padding: 20px 24px; }
.card-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; }
.source { font-weight: 700; }
.pill { display: inline-block; padding: 3px 10px; border-radius: 99px; color: var(--blue);
        background: var(--soft); font-size: .77rem; font-weight: 700; }
.confirmed { color: var(--teal); background: var(--teal-bg); }
h3 { font-size: 1.23rem; margin: 4px 0 12px; line-height: 1.35; }
blockquote { margin: 9px 0; background: var(--soft); border-left: 3px solid #9aabbe;
             border-radius: 0 6px 6px 0; padding: 10px 15px; font-size: .94rem; }
.verified-budget blockquote { background: var(--teal-bg); border-color: var(--teal); }
.note { margin: 10px 0 0; }
a { color: var(--teal); font-size: .875rem; font-weight: 700; text-underline-offset: .2em; }
a:hover { color: var(--blue); }
a:focus-visible { outline: 2px solid currentColor; outline-offset: 3px; }
.link { display: inline-block; margin-top: 9px; }
.record { border-top: 1px solid var(--line); padding: 12px 0 6px; }
.record h4 { margin: 0 0 9px; font-size: .96rem; }
.record h4 .pill { margin-left: 6px; }
.notice { color: var(--muted); font-size: .78rem; font-weight: 500; }
dl { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); margin: 0; gap: 8px 16px; }
.conditions { grid-column: 1 / -1; }
dt { color: var(--muted); font-size: .8rem; font-weight: 600; }
dd { margin: 2px 0 0; font-size: .94rem; }
footer { padding: 20px 2px 0; }
@media (max-width: 580px) {
  main { padding: 18px 16px 34px; }
  header { flex-wrap: wrap; gap: 2px 12px; }
  .hero { padding-top: 23px; }
  .card, .action { padding: 16px; }
  .action { grid-template-columns: minmax(0, 1fr); }
}
@media print {
  body { background: white; }
  main { max-width: none; padding: 0; }
  .action { background: white; border: 1px solid var(--blue); }
  .action, .action p, .action .label { color: var(--ink); }
  .card, .record { break-inside: avoid; }
}
"""

SEARCH_LABELS = {"minutes": "회의록", "plan": "업무계획서", "budget": "확정예산서", "g2b": "나라장터"}
PERIOD_LABELS = {"order_plan": "발주 예정", "prespec": "의견 제출 기한", "bid_notice": "입찰 마감"}


def _text(value: object) -> str:
    return escape(str(value) if value is not None else "")


def _safe_link(value: str, *, search: bool = False) -> str:
    if not value or re.search(r"[\s\\<>]", value):
        return ""
    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        if parsed.scheme != "https" or parsed.username is not None or parsed.password is not None or parsed.port is not None:
            return ""
        if any(re.sub("[^a-z]", "", key.lower()) in {
            "servicekey", "token", "apikey", "accesstoken", "password",
        } for key, _ in parse_qsl(parsed.query)):
            return ""
        if search:
            return value if host == "www.google.com" and parsed.path == "/search" else ""
        return value if re.fullmatch(r"(?:[a-z0-9-]+\.)+go\.kr", host) else ""
    except ValueError:
        return ""


def _anchor(url: str, label: str, *, search: bool = False) -> str:
    safe = _safe_link(url, search=search)
    return f'<a class="link" href="{_text(safe)}">{_text(label)}</a>' if safe else ""


def _won(amount: str) -> str:
    if not amount:
        return "미확인"
    if len(amount) < 28 and re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)", amount):
        return f"{int(amount.replace(',', '')):,}원"
    return amount


def _period(period: str) -> str:
    if not period:
        return "미확인"
    if re.fullmatch(r"[0-9]{6}", period):
        return f"{period[:4]}년 {int(period[4:])}월"
    if re.fullmatch(r"[0-9]{12}", period):
        return f"{period[:4]}-{period[4:6]}-{period[6:8]} {period[8:10]}:{period[10:]}"
    return period


def _procurement_record(row: dict, stage_label: str, status_label: str, demo: bool) -> str:
    stage = row.get("stage")
    status = row.get("status")
    pill = "pill confirmed" if status == "open" else "pill"
    number = row.get("notice_no", "")
    number_html = f'<span class="notice">문서번호 {_text(number)}</span>' if number and not demo else ""
    url = row.get("url", "")
    label = "나라장터에서 문서번호 검색" if url.rstrip("/") == "https://www.g2b.go.kr" else f"{stage_label} 원문"
    link = "" if demo else _anchor(url, label)
    return f"""<article class="record">
      <h4>{_text(stage_label)} <span class="{pill}">{_text(status_label)}</span> {number_html}</h4>
      <dl>
        <div><dt>{_text(PERIOD_LABELS.get(stage, "일정"))}</dt><dd>{_text(_period(row.get("expected_period", "")))}</dd></div>
        <div><dt>나라장터에 표시된 금액</dt><dd>{_text(_won(row.get("budget", "")))}</dd></div>
        <div class="conditions"><dt>조건</dt><dd>{_text(row.get("conditions") or "미확인. 원문과 첨부파일을 확인하세요.")}</dd></div>
      </dl>{link}</article>"""


def _budget_history(rows):
    chunks = []
    for row in rows:
        prior = row["prior_won"]
        delta = "" if prior is None else f" · 증감 {row['amount_won']-prior:+,}원"
        url = row["source"] + "#page=" + str(row["page"])
        chunks.append(f"""<article class="record">
          <h4>{_text(row['label'])}　{row['amount_won']:,}원 <span class="notice">{delta}</span></h4>
          <div class="note">{_text(row['file'])} · {_text(row['basis'])} · 단위 {_text(row['unit'])}</div>
          <blockquote>{_text(" ".join(row['quote'].split()))}</blockquote>
          {_anchor(url, "예산서 PDF " + str(row["page"]) + "쪽")}</article>""")
    return "".join(chunks)


def render_html(report: dict) -> str:
    """Render the result of public_sales.check without scripts or hosted assets."""
    from public_sales import SOURCES, STAGES, STATUSES

    demo = report["demo"]
    cards = []
    for key, (label, question) in SOURCES.items():
        doc = report["docs"][key]
        source = doc.get("source", "")
        status = doc["status"]
        verified = key == "budget" and status in {"검토 행 일치", "예산서 대조"}
        card_class = "card verified-budget" if verified else "card"
        pill_class = "pill" if status in {"미확인", "열람 실패", "복수 후보", "예산 변동 재검토", "관련 공고 마감"} else "pill confirmed"
        if key == "g2b":
            evidence = "".join(
                _procurement_record(row, STAGES.get(row["stage"], row["stage"]),
                                    STATUSES.get(row.get("status"), "상태 미확인"), demo)
                for row in doc.get("records", [])
            )
        else:
            evidence = "".join(f"<blockquote>{_text(quote)}</blockquote>" for quote in doc.get("quotes", []))
        if doc.get("history"):
            evidence = _budget_history(doc["history"])
            source = ""
        for item in doc.get("candidates", []):
            evidence += _anchor(item["source"] + "#page=" + str(item["page"]), item["file"] + " 원문") + "　"
        if doc.get("package"):
            package = doc["package"]
            evidence += "".join(f"<blockquote>{_text(q)}</blockquote>" for q in package["quotes"])
            evidence += f'<p class="note">{_text(package["note"])}</p>' + _anchor(package["source"], "개별 공고 PDF")
        if doc.get("date"):
            evidence = f'<time class="note">{_text(doc["date"])}</time>' + evidence
        link = ""
        if not demo:
            if source:
                if doc.get("page"):
                    source += "#page=" + str(doc["page"])
                link = _anchor(source, f"{label} 원문")
                if "://" not in source:
                    link = f'<p class="note">사용한 파일 {_text(source)}</p>'
            if doc.get("index"):
                link += "　" + _anchor(doc["index"], "공식 게시 페이지")
            if not link and status in {"미확인", "열람 실패"}:
                link = _anchor(report.get("search", {}).get(SEARCH_LABELS[key], ""), f"{label} 검색", search=True)
        cards.append(
            f'<section class="{card_class}"><div class="card-head"><span class="source">{_text(label)}</span>'
            f'<span class="{pill_class}">{_text(status)}</span></div>'
            f'<h3>{_text(question)}</h3>{evidence}<p class="note">{_text(doc["note"])}</p>{link}</section>'
        )
    summary = "".join(f'<div>{_text(t)}</div>' for t in report.get("comparison", []))
    if summary:
        summary = '<section class="card" style="margin-top:14px"><h3>금액 대조</h3>' + summary + '</section>'
    demo_badge = '<span class="demo">가상 자료</span>' if demo else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{_text(report['project'])} | 헤르메스 공공영업</title>
<style>{CSS}</style>
</head>
<body><main>
  <header><div class="brand">Hermes Outbound Kit <span>공공영업</span></div>
    <div class="date">대조 기준일 <time datetime="{_text(report['as_of'])}">{_text(report['as_of'])}</time></div></header>
  <section class="hero" aria-labelledby="project">
    <p class="meta">{_text(report['agency'])} · {_text(report['year'])} 회계연도 {demo_badge}</p>
    <h1 id="project">{_text(report['project'])}</h1>
  </section>
  <section class="action" aria-labelledby="action-title">
    <div><div class="label">다음에 확인할 일</div><h2 id="action-title">{_text(report['action'])}</h2></div>
    <p>{_text(report['reason'])}</p>
  </section>
  {summary}<div class="evidence">{''.join(cards)}</div>
  <footer>공개 자료를 대조한 결과입니다. 입찰 참가 자격과 최신 공고의 변경 내용은 담당자가 원문에서 확인하세요.</footer>
</main></body>
</html>
"""
