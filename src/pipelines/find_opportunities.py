"""Run both product-led searches from a single, public-facing product description."""
from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from datetime import datetime
from html import escape
from pathlib import Path

import connected_ai
from search_profile import load_search_profile
import radar
import radar_report
import radar_strategy
import world
import world_report

ROOT = Path(__file__).resolve().parents[2]
MODEL_HELP = """로컬 모델을 사용할 수 없습니다. 설치해 둔 모델은 ollama list 로 확인하세요.
이미 쓰는 AI 대화가 있다면 README의 '에이전트에서 조사하기'를 따라 하세요."""


def profile_from(path, product=None):
    data = load_search_profile(path, ROOT)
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
    if report.get("review_state") == "pending":
        return "관련성 검토 미완료", f"원문 {count}건을 직접 확인하거나 AI 연결을 확인한 뒤 다시 실행하세요."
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
        except radar.MODEL_FAILURE as exc:
            if isinstance(exc, connected_ai.ConnectionFailure):
                if not results:
                    raise
                print(str(exc), file=sys.stderr)
            report = None
        else:
            (folder / filename).write_text(html, encoding="utf-8")
        results.append((name, filename, report))
        print(" · ".join(describe(report)), flush=True)
    return results


def checked_reports(paths):
    reports = []
    for path, name, filename, renderer, ids in (
        (paths[0], "국내", "domestic.html", radar_report, radar_strategy.CHANNELS),
        (paths[1], "해외", "overseas.html", world_report, world.strategy.LABELS),
    ):
        report = json.loads(path.read_text(encoding="utf-8-sig"))
        if (report["review_state"] != "reviewed" or not report["channels"]
                or not isinstance(report["product"], str) or not report["product"].strip()):
            raise ValueError
        for channel in report["channels"]:
            if channel["id"] not in ids or not isinstance(channel["rows"], list):
                raise ValueError
            if any(not world_report.valid_source(r["evidence_url"]) for r in channel["rows"]):
                raise ValueError
        describe(report)
        reports.append((name, filename, report, renderer.render([report])))
    first, second = (item[2] for item in reports)
    if (first.get("customer", "") != second.get("customer", "")
            or any(first[key] != second[key] for key in ("product", "as_of"))):
        raise ValueError
    return reports


def chat_prompt(product, config):
    print("키트 폴더를 열 수 있는 Hermes, Claude Code, Codex 대화에 아래 요청을 붙여 넣으세요.")
    print(f'“{ROOT / "AGENT-QUICKSTART.md"}”를 읽고 '
          + (f'설정 “{config.absolute()}”에서 ' if config else "")
          + (f'“{product}” 제품으로' if product else "저장된 제품으로")
          + " 국내·해외 영업기회를 찾아 원문을 검토하고 두 보고서를 열어 줘.")


def choose():
    print("1. 열린 AI 대화에 붙여 넣기 (Hermes · Claude Code · Codex)")
    print("2. Codex CLI로 실행   3. Claude Code CLI로 실행")
    print("CLI는 선택한 계정으로 제품 설명·고객 조건·원문 일부를 처리합니다. 이용량이 차감될 수 있습니다.")
    return {"1": "chat", "2": "codex", "3": "claude"}.get(input("번호를 입력하세요 [1] > ").strip() or "1")


def main(argv=None):
    parser = argparse.ArgumentParser(description="한 제품으로 국내와 해외 공개 원문을 조사하고 보고서를 엽니다.")
    parser.add_argument("--product", help="이번에만 사용할 공개 제품 설명")
    parser.add_argument("--config", type=Path, help="기존 setup.json 또는 outbound-profile.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ai", choices=["codex", "claude", "local"], help="로그인한 CLI 또는 기존 로컬 모델 사용")
    mode.add_argument("--reports", type=Path, nargs=2, metavar=("국내JSON", "해외JSON"),
                      help="대화에서 검토한 결과를 추가 호출 없이 한 화면에 모으기")
    parser.add_argument("--no-open", action="store_true", help="브라우저를 자동으로 열지 않음")
    args = parser.parse_args(argv)
    if args.reports:
        if args.product is not None or args.config:
            parser.error("--reports에는 검토한 JSON 파일 두 개만 지정하세요.")
        try:
            checked = checked_reports(args.reports)
        except (*radar.MODEL_FAILURE, RecursionError, IndexError):
            print("같은 날짜·제품·고객 조건으로 --review를 마친 국내, 해외 JSON과 공개 원문 주소를 확인하세요.", file=sys.stderr)
            return 2
        product = checked[0][2]["product"]
    else:
        if not args.ai and not sys.stdin.isatty():
            chat_prompt(args.product, args.config)
            print("터미널 자동 실행은 --ai codex 또는 --ai claude를 지정하세요.", file=sys.stderr)
            return 2
        try:
            args.ai = args.ai or choose()
            if not args.ai:
                print("1, 2, 3 중 하나를 선택하세요.", file=sys.stderr)
                return 2
            profile = profile_from(args.config, args.product)
        except (OSError, ValueError, EOFError):
            print("제품 설명과 기존 설정 파일을 확인하세요. --product로 제품을 지정할 수 있습니다.", file=sys.stderr)
            return 2
        product = profile["product"]
        if args.ai == "chat":
            chat_prompt(None if "customer" in profile else product, args.config)
            input("요청을 복사한 후 Enter를 누르면 종료합니다. ")
            return 0
        print("조사 제품 · " + product, flush=True)
        print("검색어는 공개 사이트에, 제품·고객 조건·원문 일부는 선택한 AI에 전달합니다.", flush=True)
    now = datetime.now()
    folder = ROOT / "output" / now.strftime("%Y%m%d-%H%M%S-%f")
    index = folder / "index.html"
    try:
        if args.reports:
            folder.mkdir(parents=True, exist_ok=False)
            results = []
            for name, filename, report, html in checked:
                (folder / filename).write_text(html, encoding="utf-8")
                results.append((name, filename, report))
        else:
            context = radar_strategy.local_runtime() if args.ai == "local" else connected_ai.runtime(args.ai, ROOT)
            with context as runtime:
                print("조사 방식 · " + radar_strategy.runtime_label(runtime), flush=True)
                folder.mkdir(parents=True, exist_ok=False)
                results = discover(profile, runtime, folder)
        index.write_text(landing(product, results, now), encoding="utf-8")
    except connected_ai.ConnectionFailure as exc:
        print(str(exc), file=sys.stderr)
        chat_prompt(None if "customer" in profile else product, args.config)
        return 2
    except radar.MODEL_FAILURE:
        if args.ai == "local" and not folder.exists():
            print(MODEL_HELP, file=sys.stderr)
            return 2
        print("보고서 저장에 실패했습니다. 키트 폴더의 쓰기 권한과 공간을 확인하세요.", file=sys.stderr)
        return 1
    print("보고서 · " + str(index))
    if not args.no_open:
        try:
            if not webbrowser.open(index.as_uri()):
                print("위 경로의 index.html을 더블클릭하세요.")
        except (webbrowser.Error, OSError):
            print("위 경로의 index.html을 더블클릭하세요.")
    complete = all(r and r["channels"] and r.get("review_state") != "pending" for _, _, r in results)
    return 0 if complete else 1
