"""Find facilities spending in original KIND public offering filings."""
from __future__ import annotations

from datetime import date
from html import unescape
import re
from urllib.parse import urlsplit

SOURCE = re.compile(
    r"/external/(20\d{2})/(\d{2})/(\d{2})/\d{6}/\d{14}/(?:10001|10601)\.htm", re.I,
)
SECTION = re.compile(r"<h[1-3]\b[^>]*>.*?</h[1-3]>", re.I | re.S)
TABLE = re.compile(r"<table\b[^>]*>(.*?)</table>", re.I | re.S)
ROW = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.I | re.S)
CELL = re.compile(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", re.I | re.S)
UNIT = re.compile(r"단위\s*[:：]\s*(백\s*만|천|억)?\s*원")
UNITS = {"": 1, "천": 1_000, "백만": 1_000_000, "억": 100_000_000}
FACILITIES = re.compile(r"설비|기계장치|설치|장비|생산\s*라인|건축|공장|공사|증설")
EXCLUDED = re.compile(r"운영자금|채무상환|타법인증권|타법인 증권|합\s*계|소\s*계")
MONEY = re.compile(r"(?:[1-9]\d{0,17}|[1-9]\d{0,2}(?:,\d{3}){1,5})")
DOC_DATE = re.compile(r"(20\d{2})\s*(?:년|[./-])\s*(\d{1,2})\s*(?:월|[./-])\s*(\d{1,2})\s*일?")
QUARTER = re.compile(r"(?<!\d)((?:20)?\d{2})\s*(?:년|[.])\s*([1-4])\s*(?:분기|Q)", re.I)
MAIL_OR_PHONE = re.compile(r"[\w.%-]+@[\w.-]+\.[a-z]{2,}|(?:0\d{1,2})[-–]\d{3,4}[-–]\d{4}", re.I)


def filing_url(url: str) -> tuple[str, date] | None:
    """Only direct public original filing HTML with its dated publication path."""
    try:
        parts = urlsplit(url)
        match = SOURCE.fullmatch(parts.path)
        if (parts.scheme, parts.netloc.lower()) != ("https", "kind.krx.co.kr") or not match:
            return None
        return f"https://kind.krx.co.kr{parts.path}", date(*map(int, match.groups()))
    except ValueError:
        return None


def plain(fragment: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def issuer_name(html: str) -> str:
    body = plain(html)
    patterns = [
        r"\(\s*발\s*행\s*회\s*사\s*명\s*\)\s*(.{1,80}?)(?=\s*\()",
        r"금융위원회\s*귀중.{0,60}?회\s*사\s*명\s*[:：]\s*(.{1,80}?)(?=\s*대\s*표\s*이\s*사)",
        r"투\s*자\s*설\s*명\s*서\s*20\d{2}년\s*\d{1,2}월\s*\d{1,2}일\s*(.{1,80}?)(?=\s*기명식|\s*무기명식)",
        r"회사의\s*법적.{0,6}?상업적\s*명칭\s*당사의\s*명칭은\s*[\"“]?((?:주식회사\s+)[\w가-힣·]+|[\w가-힣·]+\s+주식회사)",
    ]
    match = next((hit for pattern in patterns if (hit := re.search(pattern, body))), None)
    if not match:
        return ""
    clean = re.sub(r"^(?:주식회사|\(주\)|㈜)\s*|\s*(?:주식회사|\(주\)|㈜)$", "", match[1]).strip()
    return clean if 2 <= len(clean) <= 40 and re.fullmatch(r"[\w가-힣· .&-]+", clean) else ""


def investment_section(html: str) -> str:
    headings = list(SECTION.finditer(html))
    for idx, heading in enumerate(headings):
        if re.fullmatch(r"[VⅤ5.\s]*자금의\s*사용목적", plain(heading[0]), re.I):
            stop = headings[idx + 1].start() if idx + 1 < len(headings) else len(html)
            return html[heading.end():stop]
    return ""


def period_status(value: str, as_of: date) -> str:
    days = DOC_DATE.findall(value)
    quarters = QUARTER.findall(value)
    if days:
        try:
            return "closed" if date(*map(int, days[-1])) < as_of else "review"
        except ValueError:
            pass
    if quarters:
        year, quarter = map(int, quarters[-1])
        if year < 100:
            year += 2000
        return "closed" if (year, quarter) < (as_of.year, (as_of.month - 1) // 3 + 1) else "review"
    years = re.findall(r"(?<!\d)(20\d{2})년", value)
    if years:
        return "closed" if int(years[-1]) < as_of.year else "review"
    return "watch"


def table_rows(section: str):
    """Use labeled columns and adjacent units, keeping row amounts scoped to their item."""
    for table in TABLE.finditer(section):
        rows = [[plain(cell) for cell in CELL.findall(row)] for row in ROW.findall(table[1])]
        rows = [row for row in rows if row]
        if len(rows) < 2:
            continue
        columns = [re.sub(r"\s+", "", cell) for cell in rows[0]]
        amount_indices = [n for n, cell in enumerate(columns) if cell in {
            "투자금액", "소요금액", "소요자금", "금액", "투자비", "총투자금액", "투자예정금액",
        }]
        time_indices = [n for n, cell in enumerate(columns) if re.search(
            r"설치시기|사용시기|사용예정시기|투자시기|투자기간|일정|집행시기|집행일정|설치기간|구축시기", cell,
        )]
        names = {"공정", "세부내용", "상세내용", "주요설비내역", "사용목적", "자금의사용목적", "사용내역",
                 "투자내용", "투자내역", "설비명", "항목", "구분", "투자항목", "시설명", "투자대상"}
        name_indices = [n for n, cell in enumerate(columns) if cell in names]
        if len(amount_indices) != 1 or not name_indices:
            continue
        # The nearest unit before the table applies to this table only.
        context = section[max(0, table.start() - 2500):table.start()]
        units = UNIT.findall(plain(context))
        if not units:
            continue
        unit = units[-1].replace(" ", "")
        for row in rows[1:]:
            if len(row) != len(columns):
                continue
            amount = row[amount_indices[0]].strip()
            labels = [row[n] for n in name_indices if row[n]]
            label = " · ".join(dict.fromkeys(labels))
            period = " · ".join(row[n] for n in time_indices if row[n] not in {"", "-", "미정"})
            if (not label or not MONEY.fullmatch(amount) or EXCLUDED.search(" ".join(row))
                    or not FACILITIES.search(label) or MAIL_OR_PHONE.search(label + period)):
                continue
            yield label, amount, unit, period, int(amount.replace(",", "")) * UNITS[unit]


def parse_filing(html: str, url: str, terms: list[str], as_of: date) -> list[dict]:
    return _parse_filing(html, url, terms, as_of)[1]


def _parse_filing(html: str, url: str, terms: list[str], as_of: date) -> tuple[str, list[dict]]:
    filing = filing_url(url)
    if not filing:
        return "", []
    source, day = filing
    if day > as_of or (as_of - day).days > 730:
        return "", []
    issuer = issuer_name(html)
    section = investment_section(html)
    if not issuer or not section:
        return "", []
    rows = []
    dedup = set()
    for label, amount, unit, period, amount_won in table_rows(section):
        if label in dedup or not any(t.casefold() in label.casefold() for t in terms):
            continue
        status = period_status(period, as_of)
        if status == "closed":
            continue
        dedup.add(label)
        rows.append({
            "company": issuer,
            "title": label[:220],
            "evidence_url": source,
            "quote": f"{label} · {amount}{unit}원" + (f" · {period}" if period else ""),
            "date": day.isoformat(),
            "stage": "공시된 시설투자 계획",
            "status": status,
            "amount_won": amount_won,
            "details": (f"공시상 예정 시기 {period}." if period else "공시 표에 예정 시기가 없습니다.")
                       + f" {day.isoformat()} 공시 기준이며 실제 사업장과 집행 여부는 별도 확인이 필요합니다.",
            "next_step": "최신 정정공시와 분기보고서에서 집행 여부를 확인한 뒤 미발주 설비와 담당 공정을 확인하세요.",
        })
    return issuer, rows


def collect(terms: list[str], limit: int, as_of: date) -> tuple[list[dict], list[str]]:
    """Discover filings with distinct queries, then keep only amounts in verified original tables."""
    if limit <= 0:
        return [], []
    from radar_web import fetch, search, text

    terms = list(dict.fromkeys(t.strip() for t in terms if len(t.strip()) >= 2))[:8]
    if not terms:
        return [], []
    queries = [
        f'site:kind.krx.co.kr/external "투자설명서" "생산라인" "{terms[0]}"',
        'site:kind.krx.co.kr/external "투자설명서" "생산라인" "장비"',
        'site:kind.krx.co.kr/external "자금의 사용목적" "설비" 투자설명서',
    ]
    candidates = {}
    failures = 0
    for query in dict.fromkeys(queries):
        try:
            for url, _ in search(query, limit=16):
                filing = filing_url(url)
                if filing and 0 <= (as_of - filing[1]).days <= 730:
                    candidates[filing[0]] = filing[1]
        except (ValueError, OSError):
            failures += 1
    records = []
    issuers = set()
    checked = {}
    issuer_checks = 0

    def read(url):
        nonlocal failures
        if url not in checked:
            try:
                checked[url] = _parse_filing(text(fetch(url)), url, terms, as_of)
            except (ValueError, OSError):
                failures += 1
                checked[url] = "", []
        return checked[url]

    for url in sorted(candidates, key=candidates.__getitem__, reverse=True)[:12]:
        issuer, parsed = read(url)
        if not issuer or issuer in issuers:
            continue
        issuers.add(issuer)
        if not parsed:
            continue
        # Equipment keywords often only surface a superseded filing. Search the
        # issuer separately, but a later filing can describe a different project.
        if issuer_checks < 4:
            issuer_checks += 1
            query = f'site:kind.krx.co.kr/external "{issuer}" 투자설명서 정정'
            try:
                filings = dict(filing for link, _ in search(query, limit=20)
                               if (filing := filing_url(link)) and candidates[url] < filing[1] <= as_of)
                for newer in sorted(filings, key=filings.__getitem__, reverse=True)[:4]:
                    newer_issuer, newer_rows = read(newer)
                    if newer_issuer != issuer:
                        continue
                    if {r["title"] for r in parsed} & {r["title"] for r in newer_rows}:
                        parsed = newer_rows
                    else:
                        for row in parsed:
                            row.update(status="review", revision_unverified=True,
                                       next_step="후속 공시와 동일한 사업인지 확인할 때까지 제안을 보류하세요. " + newer)
                    break
            except (ValueError, OSError):
                failures += 1
        records.extend(parsed[:limit - len(records)])
        if len(records) >= limit:
            break
    warnings = [f"KIND 공시 일부를 확인하지 못했습니다({failures}건)."] if failures else []
    return records, warnings
