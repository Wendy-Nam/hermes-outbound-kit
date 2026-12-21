"""Present public hiring and investment records in the same review flow as other sources."""
from __future__ import annotations

from datetime import date

import sources
from sources_ats import _matches_job_terms


def _day(raw):
    try:
        return date.fromisoformat(str(raw)[:10])
    except ValueError:
        return None


def _rows(result, terms, today, *, hiring):
    warnings = [f"{entry['source']} 조회 제한 ({entry['status']})"
                for entry in result.metadata.get("partial_failures", [])]
    if result.status not in ("ok", "empty") and not warnings:
        warnings.append(f"{result.source} 조회 제한 ({result.status})")
    rows = []
    for item in result.records:
        title = item.get("title") or ""
        company = item.get("company")
        description = (item.get("description") or item.get("excerpt") or "").strip()
        if not company or not title or not any(
            _matches_job_terms(dict(title=title, description=description),
                               [[word.casefold()] for word in query.split()]) for query in terms
        ):
            continue
        posted = _day(item.get("published_at"))
        end = _day(item.get("deadline_at"))
        if posted and (posted > today or (end and end < posted)):
            posted = None
        closed = bool(hiring and end and end < today)
        detail = ("마감일 " + end.isoformat() if end else "마감일 미확인") if hiring else ""
        if not posted:
            detail = (detail + " · " if detail else "") + "게시일 미확인"
        source = item.get("source", "").split("-")[0]
        label = {"jobkorea": "잡코리아", "saramin": "사람인", "wanted": "원티드", "jumpit": "점핏"}.get(source, "")
        rows.append(dict(company=company, title=title, quote=(description or title)[:300],
                         source_label=label, deadline_at=end.isoformat() if end else "",
                         detail_verified=bool(item.get("detail_evidence_url")),
                         details=detail, status="closed" if closed else "review",
                         evidence_url=item.get("date_evidence_url") or item.get("url"),
                         date=posted.isoformat() if posted else "",
                         stage="직원 채용" if hiring else "투자 유치",
                         next_step=("마감된 채용입니다. 새 공고를 확인하세요." if closed else
                                    "공고의 담당 업무와 실제 사용하는 도구를 확인하세요." if hiring else
                                    "투자금의 실제 사용 계획과 담당 부서를 확인하세요.")))
    rows.sort(key=lambda row: (row["status"] != "closed", bool(row["date"]),
                               row["detail_verified"], row["date"]), reverse=True)
    return rows, warnings


def jobs(terms, limit, today):
    result = sources.collect_jobs_multi(
        ["saramin", "jobkorea", "wanted", "jumpit"], terms, sources.utc_now(),
        pages=1, limit=min(20, limit), fetch_details=True, partial_ok=True)
    return _rows(result, terms, today, hiring=True)


def funding(terms, limit, today):
    result = sources.collect_funding(1, min(30, limit), None, sources.utc_now(), include_venturesquare=True)
    return _rows(result, terms, today, hiring=False)
