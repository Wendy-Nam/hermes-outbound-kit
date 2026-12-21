"""Verify a related procurement package from its official G2B notice attachment."""
from __future__ import annotations

from datetime import date, datetime
import re
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from src.core.public_documents import _download, _extract_pdf, validate_public_document_url


DOWNLOAD_PATH = "/pn/pnp/pnpe/UntyAtchFile/downloadFile.do"
QUERY_FIELDS = {
    "bidPbancNo": r"(?:R[0-9]{2}BK[0-9]{8}|[0-9]{11})",
    "bidPbancOrd": r"[0-9]{2,3}",
    "fileSeq": r"[0-9]{1,4}",
    "fileType": r"[A-Za-z0-9]{0,12}",
    "prcmBsneSeCd": r"[0-9]{2}",
}
DATE = r"(20[0-9]{2})\s*(?:[.\-/]|년)\s*([0-9]{1,2})\s*(?:[.\-/]|월)\s*([0-9]{1,2})(?:\s*일|\.)?"
TIME = r"[ \t]+([0-9]{1,2}):([0-9]{2})(?![0-9])"
LABEL_PREFIX = r"^[ \t]*(?:[가-힣0-9][.)][ \t]*)?"
TITLE_LINE = re.compile(
    LABEL_PREFIX + r"(?:입\s*찰\s*건\s*명|건\s*명|(?:공\s*사|물\s*품|용\s*역|사\s*업|공\s*고)\s*명)"
    r"\s*[:：][ \t]*(\S[^\n\r]{1,239})$", re.MULTILINE,
)
TITLE_TABLE = re.compile(
    r"^[ \t]*건[ \t]*명[ \t]{2,}(?:구매개요|물품개요|규격및수량|수량)[ \t]{2,}"
    r"납[ \t]*품[ \t]*기[ \t]*한[ \t]{2,}금[ \t]*액[ \t]*\(원\)[ \t]*$"
)
TABLE_AMOUNT = re.compile(r"([0-9]{1,3}(?:,[0-9]{3}){1,4}|[0-9]{1,15})")
PERIOD_DATE = DATE.replace(r"\s", r"[ \t]") + r"(?:[ \t]*\([월화수목금토일]\))?"
PERIOD_SEPARATOR = r"[ \t]*[~∼～][ \t]*"
REGION = (
    r"(?:서울특별시|(?:부산|대구|인천|광주|대전|울산)광역시|경기도|"
    r"(?:강원|전북|제주)특별자치도|(?:강원|충청북|충청남|전라북|전라남|경상북|경상남)도)"
)


def _url(source: str) -> str:
    try:
        parsed = urlsplit(validate_public_document_url(source.strip()))
        parameters = parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        raise ValueError("나라장터 공고 첨부파일 공식 주소를 확인하세요.") from None
    query = dict(parameters)
    if (
        parsed.hostname != "www.g2b.go.kr"
        or parsed.path != DOWNLOAD_PATH
        or len(query) != len(parameters)
        or not {"bidPbancNo", "bidPbancOrd", "fileSeq"} <= query.keys()
        or any(key not in QUERY_FIELDS or not re.fullmatch(QUERY_FIELDS[key], val)
               for key, val in parameters)
    ):
        raise ValueError("나라장터 공고 첨부파일 공식 주소를 확인하세요.")
    return urlunsplit(("https", "www.g2b.go.kr", DOWNLOAD_PATH, urlencode(parameters), ""))


def _compact(text: str) -> str:
    return "".join(unicodedata.normalize("NFKC", text).split())


def _issuer_matches(heading: str, agency: str) -> bool:
    compact = _compact(agency)
    if len(compact) < 2:
        return False
    region = re.match(REGION, compact)
    name = compact[region.end():] if region and len(compact[region.end():]) >= 2 else compact
    if name.endswith(("시청", "군청", "구청")):
        name = name[:-1]
    prefix = re.escape(region[0]) if region and name != compact else REGION
    extension = r"(?:(?:수의계약안내|물품구매|시설공사|공사|용역)?공고제?20[0-9]{2}[-–—][0-9]+호?|재무관|계약관|시장|군수|구청장)"
    return any(re.fullmatch(rf"(?:{prefix})?{re.escape(name)}(?:청)?{extension}", _compact(line))
               for line in heading.splitlines())


def _related_title(title: str, project: str) -> bool:
    core = _compact(project)
    name = _compact(title)
    if len(core) < 4 or not name.startswith(core):
        return False
    suffix = name[len(core):]
    suffix = re.sub(r"^(?:사업|공사|용역)(?=$|\(|관급자재|설계|감리)", "", suffix, count=1)
    suffix = re.sub(r"^\([^()]{1,35}\)", "", suffix, count=1)
    return not suffix or suffix.startswith(("관급자재", "설계용역", "감리용역"))


def _table_headers(text: str, pattern: re.Pattern) -> list[tuple[list[str], int]]:
    # A table never borrows rows from another PDF page.
    pages = [page.splitlines() for page in text.split("\f")]
    return [(lines, index) for lines in pages for index, line in enumerate(lines)
            if pattern.fullmatch(line)]


def _table_title_and_amount(text: str) -> tuple[str, str, tuple[str, int]]:
    """Read only a single procurement table with explicit title and won columns."""
    headers = _table_headers(text, TITLE_TABLE)
    if len(headers) != 1:
        raise ValueError("공고문에서 표의 입찰 건명과 금액 열을 확인하지 못했습니다.")
    lines, index = headers[0]
    title_rows = []
    amounts: dict[str, str] = {}
    for line in lines[index + 1:index + 11]:
        if not line.strip():
            break
        if not line.startswith((" ", "\t")):
            raise ValueError("공고문에서 입찰 건명 표의 끝을 확인하지 못했습니다.")
        cells = re.split(r"[ \t]{2,}", line.strip())
        # pdftotext lays a centered amount cell out on its own line, or beside
        # the title, purchase detail and delivery deadline of this same row.
        if len(cells) in (2, 5) and _compact(cells[-2]) in {"기초금액", "추정금액", "추정가격", "부가세"}:
            label, value = _compact(cells[-2]), cells[-1]
            if label in amounts or not TABLE_AMOUNT.fullmatch(value):
                raise ValueError("공고문 금액 표의 단위 또는 값을 확인하세요.")
            amounts[label] = value
            cells = cells[:-2]
        if len(cells) == 3:
            title_rows.append(cells[0])
        elif cells:
            raise ValueError("공고문에서 입찰 건명과 상세 항목을 구분하지 못했습니다.")
    else:
        raise ValueError("공고문에서 입찰 건명 표의 끝을 확인하지 못했습니다.")
    if not 1 <= len(title_rows) <= 3:
        raise ValueError("공고문에서 입찰 건명을 한 건으로 확인하지 못했습니다.")
    for label in ("기초금액", "추정금액", "추정가격"):
        value = amounts.get(label)
        if value is None:
            continue
        amount = int(value.replace(",", ""))
        if amount > 0:
            return " ".join(title_rows), "\n".join(lines[:index]), (f"{label} {value}원", amount)
        break
    raise ValueError("공고문에서 해당 발주의 금액을 확인하지 못했습니다.")


def _table_dates(text: str) -> tuple[date, datetime]:
    timing_header = re.compile(r"[ \t]*[0-9]{1,2}[.)][ \t]*(?:입찰서|견적서)\s*제출[^\n]*")
    headers = _table_headers(text, timing_header)
    if len(headers) != 1:
        raise ValueError("공고문에서 입찰서 제출 표를 한 건으로 확인하지 못했습니다.")
    lines, index = headers[0]
    rows = []
    for line in lines[index + 1:index + 12]:
        line = line.strip()
        if re.match(r"[0-9]{1,2}[.)]", line) or (rows and not line):
            break
        if line:
            rows.append(line)
    schedule = "\n".join(rows)
    posting = re.findall(
        r"^공[ \t]*고[ \t]*기[ \t]*간[ \t]{2,}" + PERIOD_DATE + PERIOD_SEPARATOR + PERIOD_DATE + r"[ \t]*$",
        schedule, re.MULTILINE,
    )
    bidding = re.findall(
        r"^(?:입찰서|견적서)[ \t]*제출(?:[ \t]*\(투찰기간\)|[ \t]*기간)[ \t]{2,}"
        + PERIOD_DATE + TIME + PERIOD_SEPARATOR + PERIOD_DATE + TIME + r"[ \t]*$",
        schedule, re.MULTILINE,
    )
    if len(posting) != 1 or len(bidding) != 1:
        raise ValueError("공고문에서 공고 기간과 제출 마감 시각을 확인하지 못했습니다.")
    try:
        post_start = date(*map(int, posting[0][:3]))
        post_end = date(*map(int, posting[0][3:]))
        bid_start = datetime(*map(int, bidding[0][:5]))
        bid_end = datetime(*map(int, bidding[0][5:]))
    except ValueError:
        raise ValueError("공고문 날짜가 올바르지 않습니다.") from None
    if not post_start <= bid_start.date() <= bid_end.date() <= post_end or bid_end < bid_start:
        raise ValueError("공고 기간과 입찰서 제출 기간이 맞지 않습니다.")
    return post_start, bid_end


def _posting_date(heading: str) -> date:
    standalone = re.search(r"^[ \t]*" + DATE + r"[ \t]*$", heading, re.MULTILINE)
    if standalone is None:
        raise ValueError("공고문에서 공고일을 확인하지 못했습니다.")
    try:
        return date(*map(int, standalone.groups()))
    except ValueError:
        raise ValueError("공고문 날짜가 올바르지 않습니다.") from None


def _package_amount(first_pages: str) -> tuple[str, int]:
    for label in ("기초금액", "추정금액", "추정가격"):
        spaced = r"\s*".join(label)
        match = re.search(
            LABEL_PREFIX + spaced
            + r"[ \t]*[:：][ \t]*(?:금[ \t]*)?([0-9]{1,3}(?:,[0-9]{3}){1,4}|[0-9]{1,15})[ \t]*원",
            first_pages, re.MULTILINE,
        )
        if match:
            won = int(match[1].replace(",", ""))
            if won > 0:
                return f"{label} {match[1]}원", won
    raise ValueError("공고문에서 해당 발주의 금액을 확인하지 못했습니다.")


def _submission_deadline(first_pages: str) -> datetime:
    deadline_label = r"(?:마\s*감\s*일\s*시|입\s*찰\s*마\s*감)"
    match = re.search(deadline_label + r"[ \t]*[:：]?[ \t]*" + DATE + TIME, first_pages)
    if not match:
        period = r"(?:입찰서|견적서|전자입찰서)\s*제출\s*기간"
        match = re.search(period + r"[ \t]*[:：][ \t]*" + DATE + TIME
                          + r"\s*[~∼～]\s*" + DATE + TIME, first_pages)
        if match:
            groups = match.groups()[5:]
        else:
            raise ValueError("공고문에서 견적서 또는 입찰서 제출 마감 시각을 확인하지 못했습니다.")
    else:
        groups = match.groups()
    try:
        return datetime(*map(int, groups))
    except ValueError:
        raise ValueError("공고문 제출 마감 시각이 올바르지 않습니다.") from None


def related_notice(url: str, agency: str, project: str, year: int, as_of: date) -> dict:
    """Check the issuer, related procurement title, posting year, amount, and deadline."""
    source = _url(url)
    data, _, _ = _download(source)
    if not data.startswith(b"%PDF-"):
        raise ValueError("나라장터 공고 첨부파일이 PDF 형식이 아닙니다.")
    text = unicodedata.normalize("NFKC", _extract_pdf(data))
    first_pages = "\f".join(text.split("\f")[:2])
    plain_pages = first_pages.replace("\f", "\n")
    title_line = TITLE_LINE.search(plain_pages)
    if title_line is None:
        title, heading, (amount_quote, amount) = _table_title_and_amount(first_pages)
    else:
        title = title_line[1]
        heading = plain_pages[:title_line.start()]
    if not _related_title(title, project):
        raise ValueError("공고문 입찰 건명이 해당 사업과 일치하지 않습니다.")
    if not _issuer_matches(heading, agency):
        raise ValueError("공고문 발행 기관이 조사 대상 기관과 일치하지 않습니다.")
    if title_line is None:
        posted, deadline = _table_dates(first_pages)
    else:
        posted = _posting_date(heading)
        amount_quote, amount = _package_amount(plain_pages)
        deadline = _submission_deadline(plain_pages)
    if posted.year != year or posted > as_of:
        raise ValueError("공고일이 조사 대상 연도 또는 검토 기준일과 일치하지 않습니다.")
    if deadline.date() < posted:
        raise ValueError("공고일보다 제출 마감일이 빠릅니다.")
    if deadline.date() < as_of:
        status = "관련 공고 마감"
    elif deadline.date() == as_of:
        status = "관련 공고 마감 당일"
    else:
        status = "관련 공고 제출 예정"
    deadline_text = deadline.strftime("%Y-%m-%d %H:%M")
    return {
        "source": source,
        "status": status,
        "note": f"제출 마감 {deadline_text} (한국 시간). 이 금액은 관련 발주 한 건의 금액입니다. 최신 정정·취소 여부는 나라장터에서 확인하세요.",
        "quotes": ["건명 " + " ".join(title.split()), amount_quote],
        "amount_won": amount,
        "deadline": deadline_text,
    }
