"""Search council minutes using the agent's public product vocabulary."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import re

from public_discovery import MAX_RESULTS, _header_date, _parse_rows, _search_page
from public_documents import read_document

_TERM = re.compile(r"[가-힣A-Za-z0-9]+(?:[ \-·/][가-힣A-Za-z0-9]+)*")
_END = re.compile(r"(?:(?<!\d)[.!?]|[.!?](?!\d))\s+|(?:^|\s)[○◯]|\(?p\d+\)?", re.I)
_LIST_SEPARATOR = re.compile(r"[,;]\s+")
_CONTACT = re.compile(r"@|(?:0\d{1,2})[-–]\d{3,4}[-–]\d{4}")
_FINISHED = re.compile(r"(?:설치|구입|구매|납품|계약|공사|사업)\s*(?:를\s*|을\s*)?(?:완료했|완료하였|완료됐|완료되었|완료했습니다|완료된)")
_PLAN = re.compile(r"계상하|편성하|편성된|편성할|추진할|도입할|구입할|설치할|추진\s*예정|설치\s*예정|검토\s*중|신규\s*편성")
_NEED = re.compile(r"필요하|필요한|필요성|노후|요청|민원이|문제점|개선해야|사고가")
_FUTURE = re.compile(r"계획|예정|추진|검토|필요|교체|증설|예산안|계상|편성|완료한\s*후")
_NOT_RESOLVED = re.compile(r"질문|문의|여부|습니까|했나요|안\s*됐|안\s*되|완료.*못했|미완료|\?")


_NO_LOCAL_ACTION = re.compile(
    r"(?:편성|계상|반영|설치|추진|구입|구매|도입|지원|검토|확보)\s*(?:을|를)?\s*"
    r"(?:(?:하|되|했|된|할|될|하지|되지|하지는|되지는)\s*)?"
    r"(?:않|안\s*(?:했|했었|하|되)|못\s*(?:했|하|되)|(?:계획|예정|사항)이?\s*없)"
    r"|(?:예산|사업|계획|예정|필요성?)\s*(?:은|는|이|가)?\s*(?:전혀\s*)?(?:없|미편성)"
    r"|(?:전액\s*(?:삭감|감액)|미편성|미반영|불필요)"
)
_OTHER_PLACE = re.compile(
    r"(?:다른|타)\s*(?:지방\s*자치\s*단체|지자체|자치단체|시군구|시[·ㆍ]군[·ㆍ]구"
    r"|도시|(?:시|도|군|구)(?=\s|은|는|가|의|에))"
    r"|(?:타(?:지역|기관)|다른\s*(?:지역|기관))\s*(?:은|는|이|가|의|에|사례)"
)


def _bounds(body: str, hit: re.Match) -> tuple[int, int]:
    start = max(0, hit.start() - 120)
    boundaries = list(_END.finditer(body, start, hit.start()))
    if boundaries:
        last = boundaries[-1]
        start = last.start() if "○" in last[0] or "◯" in last[0] else last.end()
    end = min(len(body), hit.end() + 130)
    boundary = _END.search(body, hit.end(), end)
    if boundary:
        end = boundary.start() + (1 if boundary[0].lstrip().startswith((".", "?", "!")) else 0)
    return start, end


def _evidence(candidate: dict, original: str, terms: list[str]) -> list[tuple[int, dict]]:
    header = " ".join(original.split())[:2000]
    if _header_date(header) != candidate["date"]:
        raise ValueError("회의 날짜 불일치")
    council = candidate["council"].split()[-1]
    if not council.endswith("의회") or not re.search(r"(?<!\w)" + re.escape(council) + r"(?!\w)", header):
        raise ValueError("회의 의회 불일치")
    body = " ".join(original.split())
    results = []
    for term in terms:
        # Korean transcript spacing differs across councils and transcription editors.
        pattern = re.compile(r"\s*".join(map(re.escape, re.sub(r"\s+", "", term))), re.I)
        for hit in pattern.finditer(body):
            start, end = _bounds(body, hit)
            segment = body[start:end].strip()
            # Avoid borrowing a purchase/need verb from another listed project.
            inside = body[hit.start():hit.end()]
            clause_before = _LIST_SEPARATOR.split(body[start:hit.start()])[-1]
            clause_after = _LIST_SEPARATOR.split(body[hit.end():end], maxsplit=1)[0]
            clause = clause_before + inside + clause_after
            # Skip a speaker heading if one precedes the evidence.
            segment = re.sub(r"^[○◯]\s*\S+\s+[가-힣]{2,5}\s+", "", segment)
            if (not segment or _CONTACT.search(segment) or _NO_LOCAL_ACTION.search(clause)
                    or _OTHER_PLACE.search(clause)):
                # An unfunded or third-party example cannot substantiate a local opportunity.
                continue
            if _FINISHED.search(clause) and not (_FUTURE.search(clause) or _NOT_RESOLVED.search(segment)):
                stage, status, weight = "회의록에 완료 발언", "closed", 1
                next_step = "해당 구매 제안은 보류합니다. 신규 사업이나 교체·증설 근거를 별도로 확인하세요."
            elif _PLAN.search(clause) and not _FINISHED.search(clause):
                stage, status, weight = "회의록에 계획·예산 논의", "watch", 3
                next_step = "같은 사업의 확정예산과 최신 발주 공고를 확인한 후 담당 부서와 구매 범위를 좁히세요."
            elif _NEED.search(clause) and not _FINISHED.search(clause):
                stage, status, weight = "회의록에 필요·문제 언급", "review", 2
                next_step = "요청이나 문제 제기가 실제 사업계획에 반영됐는지 확인하세요."
            else:
                continue
            details = "회의록에 실린 발언입니다. 예산 의결이나 발주 여부는 후속 자료로 확인하세요."
            if "임시회의록" in header:
                details = "임시회의록에 실린 발언입니다. 교정본과 의결 결과를 확인하세요."
                status = "review" if status == "watch" else status
            results.append((weight, dict(company=candidate["council"], title=term,
                                        evidence_url=candidate["url"], quote=segment, date=candidate["date"],
                                        stage=stage, status=status, next_step=next_step, details=details)))
    return results


def collect(terms: list[str], limit: int, as_of: date) -> tuple[list[dict], list[str]]:
    queries = []
    for text in terms:
        if not isinstance(text, str):
            continue
        term = " ".join(text.split())
        if 2 <= len(term) <= 48 and _TERM.fullmatch(term) and term not in queries:
            queries.append(term)
        if len(queries) == 4:
            break
    if not queries or limit < 1:
        return [], []

    def candidates(query):
        try:
            return _parse_rows(_search_page(query), MAX_RESULTS), False
        except (OSError, ValueError):
            return [], True

    recent = {}
    errors = 0
    with ThreadPoolExecutor(4) as pool:
        for rows, error in pool.map(candidates, queries):
            errors += error
            for row in rows:
                if as_of - timedelta(days=730) <= date.fromisoformat(row["date"]) <= as_of:
                    recent.setdefault(row["url"], row)
        def verify(row):
            try:
                return _evidence(row, read_document(row["url"]), queries), False
            except (OSError, ValueError):
                return [], True

        readings = sorted(recent.values(), key=lambda row: row["date"], reverse=True)
        scores, failed = [], 0
        for findings, error in pool.map(verify, readings[:20]):
            scores.extend(findings)
            failed += error

    scores.sort(key=lambda pair: (pair[1]["status"] != "closed", pair[0], pair[1]["date"]), reverse=True)
    seen, records = set(), []
    for _, record in scores:
        key = (record["evidence_url"], record["quote"])
        if key not in seen:
            records.append(record)
            seen.add(key)
    warnings = ([f"지방의정포털 검색 {errors}건을 완료하지 못했습니다."] if errors else [])
    if failed:
        warnings.append(f"회의록 원문 {failed}건에서 날짜·의회 또는 열람 상태를 확인하지 못했습니다.")
    return records[:limit], warnings
