"""Reviewable local buyer report. No trackers, automatic delivery or hidden contacts."""
from __future__ import annotations

from html import escape
from pathlib import Path
import csv
import json
from world_report import valid_source
from world_strategy import MARKETS


def link(url, label):
    if not valid_source(url):
        return ""
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noreferrer">{escape(label)} ↗</a>'


def render(report):
    from buyers import STAGES, ORIGINS
    parts = ["""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>해외 바이어 조사 | Hermes</title>
<style>
*{box-sizing:border-box}body{background:#f4f6f8;color:#17314a;margin:0;font:16px/1.65 -apple-system,BlinkMacSystemFont,'Malgun Gothic',sans-serif;word-break:keep-all;overflow-wrap:anywhere}
main{margin:auto;max-width:840px;padding:32px 16px 60px}article{background:white;padding:clamp(16px,4vw,30px);border-top:3px solid #12675a;margin:26px 0}
h1,h2,h3{line-height:1.35;letter-spacing:-.02em;margin:.6em 0}h1{font-size:clamp(25px,5vw,34px)}
b,small{color:#07675c}small{font-weight:bold}a{color:#0958a1;text-underline-offset:3px;margin-right:12px;font-size:15px}
p{margin:10px 0}aside{padding:12px 16px;background:#fff3dd;margin:12px 0}blockquote{margin:8px 0 14px;padding-left:16px;border-left:3px solid #c3d3db;color:#465f71;font-size:14px}
.letter{padding:18px;background:#edf8f6;white-space:pre-wrap;word-break:normal}summary{cursor:pointer}details{margin-top:14px}
</style><main>""", f'<small>HERMES　/　{escape(report["as_of"])}　/　미발송</small>',
             f'<h1>{escape(report["product"])}</h1>', f'<p>{escape(report["coverage"])}</p>']
    rows = report["rows"]
    parts.append("<b>" + "　·　".join(f'{label} {sum(x["status"] == k for x in rows)}곳'
                                        for k, label in STAGES.items()) + "</b>")
    parts.append('<p>과거 거래나 한국산 취급 이력만으로 신규 구매를 확정할 수 없습니다. 발송 전에 직책과 공급 조건을 확인하세요.</p>')
    parts.append('<a href="buyers.csv">명단과 초안 CSV</a>')
    for message in report["warnings"]:
        parts.append(f'<aside>{escape(message)}</aside>')
    if not rows:
        parts.append("<aside>이번 조회에서 검토할 업체를 찾지 못했습니다. 연결된 AI가 제품의 다른 영문명과 수입사 공식 자료를 확인해야 합니다.</aside>")
    for row in rows:
        person, trade, catalog = row["person"], row["trade"], row["catalog"]
        market = MARKETS.get(row["country"], row["country"])
        parts.append(f'<article><small>{escape(market)}　/　{STAGES[row["status"]]}</small>'
                     f'<h2>{escape(row["company"])}</h2><b>{ORIGINS[row["origin"]]}</b>')
        parts.append('<p>' + escape(row["supply_check"]) + '</p>')
        if trade:
            label = "AI가 읽은 선적 표 · 자동 대조 미완료" if trade.get("method") == "agent" else "선적 원문"
            parts.append('<p>' + link(trade["evidence_url"], label) + escape(trade.get("bill", "")) +
                         ' ' + link(trade.get("legal_url", ""), "브랜드와 법인 대조") + '</p><blockquote>' +
                         escape(trade["quote"]) + '</blockquote>')
        else:
            parts.append("<p>해당 회사의 선적 기록 미확인</p>")
        if catalog:
            parts.append(link(catalog["url"], "공식 제품·조달 자료") + '<blockquote>' +
                         escape(catalog["quote"]) + '</blockquote>')
        parts.append("<h3>연락할 곳</h3>")
        if person:
            note = "기사 게재 당시 직책 · 현직 재확인" if person.get("role_context") else "공식 사이트 기재"
            parts.append(f'<p>{escape(person["name"])} · {escape(person["role"])}</p>' + link(person["url"], note))
            if row.get("category_role"):
                other = row["category_role"]
                parts.append("<p>" + link(other["url"], "담당 품목 확인 · " + other["role"]) + "</p>")
        if not person or person["kind"] != "procurement":
            parts.append("<p>구매 실무자 미확인. 대표 창구에 구매팀 연결을 요청하세요.</p>")
        if row.get("reference"):
            parts.append('<p>' + link(row["reference"], "외부 직무 참고 · 재확인 필요") + escape(row.get("role_hint","")) + '</p>')
        for c in row["contacts"]:
            parts.append("<p>" + link(c["url"], "공급사·제휴 안내" if c.get("supplier") else "공식 문의 양식" if c["form"] else "공식 연락 페이지") + escape(c["phone"]) + "</p>")
        for warning in row["warnings"]:
            parts.append(f'<aside>{escape(warning)}</aside>')
        mail = row["draft"]
        if mail and mail["qa"]["passed"]:
            parts.append("<h3>영문 제안" + (" · 발신자 서명 필요" if mail["signature_needed"] else "") +
                         '</h3><div class="letter"><b>' + escape(mail["subject"]) + "</b>\n\n" + escape(mail["body"]) + "</div>")
            for msg in mail["qa"]["warnings"]:
                parts.append(f"<p>{escape(msg)}</p>")
        parts.append("</article>")
    return "\n".join(parts) + "</main></html>"


def save(report, folder):
    from buyers import STAGES, ORIGINS
    # Create a new folder rather than overwriting a previous campaign.
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "index.html").write_text(render(report), encoding="utf-8")
    with (folder / "buyers.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["회사","시장","상태","한국 관련 근거","신규 납품","미국 도착일","선적 확인 방식","공개 기록","공식 제품","실명","직책","직책 출처",
                         "직책 확인 범위","공식 연락처","문의 경로","외부 참고","제목","본문","서명 필요","발송"])
        for row in report["rows"]:
            m, p, t = row["draft"] or {}, row["person"] or {}, row["trade"] or {}
            values = [row["company"], row["country"], STAGES[row["status"]], ORIGINS[row["origin"]],
                      row["supply_check"], t.get("date",""),
                      "AI 전사 · 자동 대조 미완료" if t.get("method") == "agent" else "직접 조회" if t else "미확인",
                      t.get("evidence_url",""), row["catalog"].get("url",""),
                      p.get("name",""), p.get("role",""), p.get("url",""),
                      "기사 당시" if p.get("role_context") else "공식 페이지" if p else "미확인",
                      " / ".join(dict.fromkeys(c["phone"] for c in row["contacts"] if c["phone"])),
                      " ".join(c["url"] for c in row["contacts"]), row.get("reference",""),
                      m.get("subject",""), m.get("body",""), "예" if m.get("signature_needed") else "", "미발송"]
            writer.writerow("'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v for v in values)
