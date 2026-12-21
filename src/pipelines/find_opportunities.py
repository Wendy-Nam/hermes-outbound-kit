"""Run both product-led searches from a single, public-facing product description."""
from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from datetime import datetime
from html import escape
from pathlib import Path

import radar
import radar_report
import radar_strategy
import world
import world_report

ROOT = Path(__file__).resolve().parents[2]
MODEL_HELP = """조사에 사용할 로컬 대화 모델을 찾지 못했습니다.
Ollama를 설치하고 앱을 연 뒤 터미널에서 ollama list 로 모델을 확인하세요.
모델이 없으면 README의 다운로드 용량을 확인한 뒤 ollama pull gemma4:e4b 를 실행하세요.
이미 사용하는 AI 에이전트가 있다면 README의 '에이전트에서 조사하기'로 진행할 수 있습니다."""


def profile_from(path, product=None):
    data = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    if not isinstance(data, dict):
        raise ValueError
    # Avoid preset copy, proof, prices and legacy keywords in a new product search.
    profile = {k: data[k] for k in ("do_not_contact", "exclude_keywords") if k in data}
    if product is None:
        product = data.get("product")
        if not product and sys.stdin.isatty():
            product = input("어떤 제품을 어디에 쓰나요? 공개 가능한 설명을 한 문장으로 적으세요.\n> ")
        elif product:
            profile["customer"] = data.get("customer") or ""
    if not isinstance(product, str) or not product.strip() or not isinstance(profile.get("customer", ""), str):
        raise ValueError
    profile["product"] = product.strip()
    return profile


def describe(report):
    if not report:
        return "조사 중단", "모델 응답이나 연결을 확인한 뒤 다시 실행하세요."
    rows = [r for c in report["channels"] for r in c["rows"] if r["status"] != "closed"]
    if not report["channels"]:
        return "추가 설명 필요", report.get("question") or report.get("message") or "제품을 쓰는 현장과 사용자를 덧붙여 주세요."
    count = len({r["evidence_url"] for r in rows})
    warnings = any(c["warnings"] for c in report["channels"])
    if not count:
        label = "조회 제한 · 후보 없음" if warnings else "관련 원문 없음"
        return label, "상세 보고서에서 검색어와 조회 범위를 확인하세요. 다른 현장 용어나 판매 대상을 추가해 보세요."
    rows.sort(key=lambda row: row.get("role") in {"buyer", "context"})
    names = list(dict.fromkeys(
        r["company"] + (f" ({r['decision']})" if r.get("decision") else "") for r in rows))
    text = " · ".join(names[:3])
    if len(names) > 3:
        text += f" 외 {len(names)-3}곳"
    if warnings:
        text += " (일부 자료 조회 제한)"
    if report.get("review_state") == "pending" or "검토하지 못" in report.get("message", ""):
        text += " · 관련성 검토 미완료"
    return f"검토할 원문 {count}건", text


def landing(product, results, timestamp):
    cards = []
    for name, filename, result in results:
        status, detail = describe(result)
        link = f'<a href="{filename}">{name} 상세 보고서 열기 ↗</a>' if result else ""
        cards.append(f'<section><h2>{name}</h2><h3>{status}</h3><p>{escape(detail)}</p>{link}</section>')
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none'">
<title>국내·해외 영업기회 | Hermes</title>
<style>
*{{box-sizing:border-box}}body{{max-width:1024px;margin:5vw auto;padding:20px;color:#142944;background:#f5f7fb;
font:17px/1.65 system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}}header{{padding:clamp(22px,4vw,46px);background:#182e50;color:#fff;border-radius:20px}}
h1{{line-height:1.32;font-size:clamp(24px,3vw,38px);margin:14px 0}}small{{color:#c4defc}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:18px;margin:24px 0}}
section{{display:flex;flex-direction:column;background:white;border:1px solid #dce2eb;padding:24px;border-radius:16px}}
h2,h3{{margin:0}}h2{{font-size:16px;color:#17634e}}h3{{margin-top:8px;font-size:24px}}p{{color:#465c74}}
a{{margin-top:auto;display:block;color:#fff;background:#2052a4;padding:12px 18px;text-decoration:none;border-radius:10px;text-align:center}}a:hover{{background:#153d80}}
</style><header><small>Hermes Outbound Kit　·　{timestamp:%Y.%m.%d %H:%M}</small>
<h1>{escape(product)}</h1>국내·해외 영업기회 조사</header><main>{''.join(cards)}</main>
<strong>보고서를 열면 먼저 무엇을 볼까요?</strong>
<p>원문에서 실제 구매자와 공급사를 구분하고 날짜와 참여 조건을 확인하세요.
건수는 마감·종료 항목을 뺀 원문 수입니다. 예산 논의, 연구 참여와 기존 납품 이력도 포함될 수 있습니다. 자동으로 연락하지 않습니다.</p></html>"""


def discover(profile, runtime, folder):
    work = [
        ("국내", "domestic.html", lambda: radar.research(profile, 4, False, runtime), radar_report.render),
        ("해외", "overseas.html", lambda: world.automate(runtime, profile), world_report.render),
    ]
    results = []
    for number, (name, filename, search, render) in enumerate(work, 1):
        print(f"[{number}/2] {name} 공개 자료를 찾고 제품과 대조합니다. 잠시 기다려 주세요.", flush=True)
        try:
            report = search()
            html = render([report])
        except radar.MODEL_FAILURE:
            report = None
        else:
            (folder / filename).write_text(html, encoding="utf-8")
        results.append((name, filename, report))
        print(" · ".join(describe(report)), flush=True)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description="한 제품으로 국내와 해외 공개 원문을 조사하고 보고서를 엽니다.")
    parser.add_argument("--product", help="이번에만 사용할 공개 제품 설명")
    parser.add_argument("--no-open", action="store_true", help="브라우저를 자동으로 열지 않음")
    args = parser.parse_args(argv)
    try:
        profile = profile_from(ROOT / "setup.json", args.product)
    except (OSError, ValueError, EOFError):
        print("키트 폴더의 setup.json과 제품 설명을 확인하세요. wizard.html에서 새 설정을 만들 수 있습니다.", file=sys.stderr)
        return 2
    print("조사 제품 · " + profile["product"], flush=True)
    print("일반 검색어를 외부 공개 사이트에 보냅니다. 자료와 모델에 따라 몇 분 걸릴 수 있습니다.", flush=True)
    now = datetime.now()
    folder = ROOT / "output" / now.strftime("%Y%m%d-%H%M%S-%f")
    try:
        with radar_strategy.local_runtime() as runtime:
            print("로컬 모델 · " + runtime[1], flush=True)
            try:
                folder.mkdir(parents=True, exist_ok=False)
                results = discover(profile, runtime, folder)
                index = folder / "index.html"
                index.write_text(landing(profile["product"], results, now), encoding="utf-8")
            except OSError:
                print("보고서 저장에 실패했습니다. 키트 폴더의 쓰기 권한과 공간을 확인하세요.", file=sys.stderr)
                return 1
    except radar.MODEL_FAILURE:
        print(MODEL_HELP, file=sys.stderr)
        return 2
    print("보고서 · " + str(index))
    if not args.no_open:
        try:
            if not webbrowser.open(index.as_uri()):
                print("위 경로의 index.html을 더블클릭하세요.")
        except (webbrowser.Error, OSError):
            print("위 경로의 index.html을 더블클릭하세요.")
    return 0 if all(r and r["channels"] for _, _, r in results) else 1
