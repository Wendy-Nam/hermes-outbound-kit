"""Adapt wizard settings and reviewed domestic reports without rewriting the originals."""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import json

from public_documents import validate_public_document_url
from public_sales import SOURCES, compact
from radar_web import public_url
from search_profile import PROFILE_NAME, _dnc_items, _home, _read_profile
from sources_ats import _norm_company_key
from sources_kr_jobs import KST, job_deadline_passed
from workflow import _build_draft_profile, _load_dnc_keys
import paths


PUBLIC_SOURCE_STATUS = {
    "minutes": {"발언 확인"},
    "plan": {"사업명 확인"},
    "budget": {"검토 행 일치", "예산서 대조"},
}


def draft_home(config, home=None, config_path=None):
    if home is not None:
        return paths.normalize_home(home)
    path = Path(config_path or "setup.json").expanduser().absolute()
    return _home(path, config)


def draft_profile(config, home, *, explicit=True):
    saved = _build_draft_profile(config, home)
    if explicit:
        # A new product must not inherit a previous campaign's promises or question.
        for key in ("value_proposition", "proof_points", "sender_cta"):
            saved[key] = config.get(key, "")
        style = dict(saved.get("writing_style") or {})
        patterns = dict(style.get("patterns") or {})
        patterns.pop("preferred_cta", None)
        if style:
            saved["writing_style"] = dict(style, patterns=patterns)
        sender = _read_profile(home / "sender-profile.json") or {}
        if any(config.get(key) and sender.get(field) and config[key] != sender[field]
               for key, field in (("sender_name", "name"), ("sender_company", "company"))):
            for key in ("sender_name", "sender_company", "sender_contact", "sender_role",
                        "outreach_tone", "outreach_channel"):
                saved[key] = config.get(key, "")
            saved.pop("writing_style", None)
    return saved


def draft_denied(config, home):
    installed = _read_profile(home / PROFILE_NAME) or {}
    merged = [*_dnc_items(config.get("do_not_contact")), *_dnc_items(installed.get("do_not_contact"))]
    return _load_dnc_keys({"do_not_contact": merged}, home)


def setup_profile(config, home):
    saved = draft_profile(config, home)
    if str(saved.get("draft_language") or "ko").lower() != "ko":
        raise ValueError("draft generate는 한국어만 지원합니다. 영어 등 현지어 초안은 outbound.py overseas를 사용하세요.")
    fields = {"product": "제품", "sender_company": "발신 회사", "sender_name": "발신자 이름"}
    missing = [label for key, label in fields.items() if not str(saved.get(key) or "").strip()]
    if missing:
        raise ValueError("setup.json에 " + ", ".join(missing) + "을 입력한 뒤 다시 실행하세요.")
    style = saved.get("writing_style", {}).get("patterns", {})
    closing = style.get("preferred_closing") or "감사합니다."
    question = saved.get("sender_cta") or style.get("preferred_cta") or "지금은 이 업무를 어떻게 처리하고 계신가요?"
    benefit = saved.get("value_proposition") or f"소개드릴 제품은 {saved['product']}입니다."
    return {
        "company": saved["sender_company"], "sender": saved["sender_name"],
        "product": saved["product"], "owner_label": saved["product"],
        "sender_intro": "{company}의 {sender}입니다.",
        "dm_intro": "{company} {sender}입니다.",
        "subject": "[{company}] {lead} 담당자님께 질문",
        "sign": closing + "\n{sender} 드림",
        "triggers": {"hire": "{site}에서 ‘{detail}’ 채용 공고를 봤습니다.",
                     "hire_nodetail": "{site}에서 채용 공고를 봤습니다.",
                     "funding": "투자 유치 소식을 봤습니다.",
                     "public": "{site}에서 ‘{detail}’ 관련 내용을 확인했습니다.",
                     "investment": "{site}에서 ‘{detail}’ 투자 계획을 봤습니다.",
                     "software": "{site}에서 ‘{detail}’ 사업을 봤습니다.",
                     "default": "공개 자료에서 ‘{detail}’ 내용을 봤습니다."},
        "angles": [{"key": "제품 설정", "question": question, "benefit": [benefit],
                    "dm_benefit": benefit, "cta": "편하실 때 답장 주세요.", "dm_cta": "편하게 답장 주세요."}],
    }


def _closed(row, today):
    if row.get("status") == "closed":
        return True
    return job_deadline_passed(row.get("deadline_at") or row.get("dealine_at"), today)


def reviewed_rows(report, today=None):
    if not isinstance(report, dict) or report.get("review_state") != "reviewed":
        raise ValueError("원문을 검토한 뒤 radar --review와 --keep으로 남긴 JSON을 사용하세요.")
    today = today or datetime.now(KST).date()
    rows = []
    for channel in report.get("channels", []):
        signal = {"jobs": "hire", "funding": "funding", "investment": "investment", "software": "software"}.get(channel.get("id"), "default")
        for row in channel["rows"]:
            if _closed(row, today) or row.get("revision_unverified"):
                continue
            url = row.get("evidence_url") or ""
            if not public_url(url) or not row.get("company") or not row.get("title"):
                raise ValueError("후보별 회사명, 원문 제목과 공개 링크를 확인하세요.")
            context = {}
            if signal == "investment":
                context = dict(site="시설투자 공시", detail=row["title"].split(" · ", 1)[0].strip(),
                               subject_topic="설비 사양 검토 문의",
                               default_question="검토 중인 설비가 있다면 어느 부서에 사양서를 보내면 될까요?")
            elif signal == "software":
                context = dict(site=row.get("stage") or "공공SW 수요예보",
                               subject_topic="사업 공고 일정 문의",
                               default_question="사업 일정과 담당 부서를 확인할 수 있는 공고나 안내 페이지가 있을까요?")
            rows.append({"id": str(row["ref"]), "lead": row["company"], "signal": signal,
                         "site": row.get("source_label", ""), "detail": row["title"],
                         "evidence_url": url, "evidence_excerpt": row.get("quote") or row["title"],
                         "evidence_date": row.get("date") or "", **context})
    return rows


def public_report_rows(report, source, today=None):
    """Use one confirmed government document as context for an inquiry."""
    if (not isinstance(report, dict) or report.get("demo") is not False
            or report.get("review_required") is not True or report.get("sent") is not False
            or report.get("eligibility_status") != "not_assessed"):
        raise ValueError("가상 실습 파일을 제외하고 public auto 또는 public check의 조사 JSON을 사용하세요.")
    today = today or datetime.now(KST).date()
    agency, project, year = report["agency"], report["project"], report["year"]
    if (not agency.strip() or not project.strip() or type(year) is not int or not 2000 <= year <= 2100
            or date.fromisoformat(report["as_of"]) > today):
        raise ValueError("공공 조사 보고서의 기관명, 사업명, 회계연도와 검토 기준일을 확인하세요.")
    if report["action"] in {"마감·취소", "신규 구매 제외", "기존 사용 여부 확인", "공고 상태 대조", "발주 상태 확인"}:
        raise ValueError("신규 제안을 보류할 사업입니다. 최신 공고와 사업 상태를 확인하세요.")
    g2b = report["docs"]["g2b"]
    bids = [row for row in g2b.get("records", [])
            if row["stage"] == "bid_notice"]
    if bids and all(row["status"] in {"closed", "cancelled"}
                    or job_deadline_passed(row.get("expected_period"), today) for row in bids):
        raise ValueError("조사에 포함된 입찰공고가 마감됐습니다. 최신 공고를 확인하세요.")
    document = report["docs"][source]
    if document["status"] not in PUBLIC_SOURCE_STATUS[source]:
        raise ValueError("선택한 문서에서 사업을 확인하지 못했습니다. 원문을 대조한 자료를 골라 주세요.")
    url = validate_public_document_url(document["source"])
    quotes = document.get("quotes", [])
    if source == "budget" and document.get("history"):
        latest = document["history"][-1]
        if validate_public_document_url(latest["source"]) != url:
            raise ValueError("최신 예산 근거의 원문 주소가 보고서와 다릅니다.")
        quotes = [latest["quote"]]
    project_quotes = [q for q in quotes if compact(project) in compact(q)]
    if not project_quotes:
        raise ValueError("선택한 원문의 인용문과 사업명이 일치하는지 확인하세요.")
    package = g2b.get("package") or {}
    question = "이 사업에서 관련 장비나 서비스를 어느 부서에서 맡는지, 별도 발주 계획이 있는지 알려 주실 수 있을까요?"
    if (
        report["action"] == "입찰 요건 검토"
        or (package.get("status") in {"관련 공고 제출 예정", "관련 공고 마감 당일"}
            and not job_deadline_passed(package.get("deadline"), today))
    ):
        question = "공고에 나온 규격과 납품 조건에 대해 더 확인할 사항이 있으면 어느 부서에 문의하면 될까요?"
    return [{
        "id": "public-1", "lead": agency, "signal": "public", "site": SOURCES[source][0],
        "detail": project, "evidence_url": url, "evidence_excerpt": " ".join(project_quotes[0].split()),
        "evidence_date": document.get("date") or "",
        "question": question,
    }]


def prepare(config, leads_path, csv_rows, home=None, *, config_path=None, public_source=None):
    root = draft_home(config, home, config_path)
    wizard = "angles" not in config
    profile = setup_profile(config, root) if wizard else config
    if not profile.get("angles"):
        raise ValueError("작성 양식의 angles 목록이 비어 있습니다.")
    if public_source and (csv_rows is not None or not wizard):
        raise ValueError("공공 보고서에는 setup.json과 public auto 또는 public check에서 만든 JSON을 사용하세요.")
    rows = csv_rows
    if rows is None:
        report = json.loads(Path(leads_path).read_text(encoding="utf-8-sig"))
        if public_source:
            rows = public_report_rows(report, public_source)
        else:
            if isinstance(report, dict) and "docs" in report and "agency" in report:
                raise ValueError("공공 보고서의 원문을 확인한 뒤 --public-source minutes, plan, budget 중 하나를 지정하세요.")
            if wizard and isinstance(report, dict) and report.get("product") != profile["product"]:
                raise ValueError("제품 설정과 검토 보고서의 제품이 다릅니다. 같은 제품으로 다시 조사하세요.")
            rows = reviewed_rows(report)
            if wizard:
                for row in rows:
                    if "default_question" in row:
                        row["question"] = config.get("sender_cta") or row["default_question"]
    denied = draft_denied(config, root)
    allowed = []
    today = datetime.now(KST).date()
    for row in rows:
        name = row.get("lead") or row.get("company") or ""
        if not name.strip() or _norm_company_key(name) in denied or _closed(row, today):
            continue
        if wizard and not public_url(row.get("evidence_url") or row.get("url") or ""):
            continue
        allowed.append(dict(row, lead=name))
    if not allowed:
        if not public_source and csv_rows is None and any(
            r.get("revision_unverified") for c in report.get("channels", []) for r in c["rows"]
        ):
            raise ValueError("후속 공시와 같은 사업인지 확인되지 않아 초안 작성을 보류했습니다.")
        raise ValueError("작성할 후보가 없습니다. 회사명, 원문 링크, 마감일, 검토 결과와 연락 금지 목록을 확인하세요.")
    return profile, allowed
