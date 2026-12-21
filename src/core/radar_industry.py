"""Find public industrial planning hearings with a named tenant demand table."""
from __future__ import annotations

from datetime import date, timedelta
from html.parser import HTMLParser
import re
from urllib.parse import urlencode, urljoin, urlsplit, unquote

from public_documents import _download, _extract_pdf, validate_public_document_url

NOTICE_INDEX = "https://vster.kr/programs?" + urlencode(
    {"cat1": "절차·결과 공지", "cat2": "기타", "scope": "field", "sort": "recent"}
)
NOTICE_TOPIC = re.compile(r"산업\s*단지.*(?:의견\s*청취|공람|열람|설명회)", re.S)
ATTACHMENT = re.compile(r"(?:개발\s*계획|계획\s*설명|입주\s*수요)")
JS_DOWNLOAD = re.compile(r"javascript:\s*goDownLoad\('([^']+)',\s*'([^']+)',\s*'([^']+)'\)\s*;?", re.I)
DOCUMENT_NAME = re.compile(r"[^/\\\x00-\x1f]+\.pdf", re.I)
NTIS_PATH = re.compile(r"/ntishome/file/upload/ofr/ofr/[0-9]{8}")
TABLE = re.compile(r"입주\s*수요\s*조사")
HEADER = re.compile(r"(?:회사|업체|기업)\s*명.*(?:산업\s*분류|업종).*희망\s*면적")
ROW = re.compile(r"^\s*([1-9][0-9]{0,2})\s{2,}(\S.*?\S|\S)\s{2,}([A-Z][0-9]{2}(?:\s*,\s*[A-Z][0-9]{2})*)\s{2,}(.*)$")
AREA = re.compile(r"[1-9][0-9]{0,2}(?:,[0-9]{3})+|[1-9][0-9]{0,8}")
PUBLIC_DATE = re.compile(r"20[0-9]{2}[-.][0-9]{2}[-.][0-9]{2}")


class Page(HTMLParser):
    """Extract displayed text and labeled anchors without evaluating scripts."""

    def __init__(self, html: str):
        super().__init__(convert_charrefs=True)
        self.anchors: list[tuple[str, str]] = []
        self.visible: list[str] = []
        self.anchor: str | None = None
        self.label: list[str] = []
        self.hidden = 0
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template"}:
            self.hidden += 1
        elif tag == "a" and not self.hidden:
            self.anchor = dict(attrs).get("href")
            self.label = []

    def handle_endtag(self, tag):
        if tag in {"script", "style", "template"}:
            self.hidden = max(0, self.hidden - 1)
        elif tag == "a" and self.anchor is not None:
            self.anchors.append((self.anchor, " ".join(self.label)))
            self.anchor = None

    def handle_data(self, data):
        if not self.hidden and data.strip():
            value = " ".join(data.split())
            self.visible.append(value)
            if self.anchor is not None:
                self.label.append(value)


def _official(url: str) -> str:
    try:
        return validate_public_document_url(url)
    except ValueError:
        return ""


def _links(page: Page, source: str) -> list[str]:
    """Read official attachments announced as development plans or demand surveys."""
    result = []
    for raw, label in page.anchors:
        if not ATTACHMENT.search(unquote(raw) + " " + label):
            continue
        matched = JS_DOWNLOAD.fullmatch(raw)
        if matched:
            user, stored, folder = matched.groups()
            if not all(DOCUMENT_NAME.fullmatch(name) for name in (user, stored)) or not NTIS_PATH.fullmatch(folder):
                continue
            raw = "/emwp/jsp/ofr/FileDown.jsp?" + urlencode(
                {"user_file_nm": user, "sys_file_nm": stored, "file_path": folder}
            )
        elif not re.search(r"\.pdf(?:\b|%|$)|download|filedown", raw + " " + label, re.I):
            continue
        href = _official(urljoin(source, raw))
        if href and href != source and href not in result:
            result.append(href)
    return result


def parse_demand(layout: str) -> list[dict]:
    """Read names and lots from an explicitly labeled PDF layout table."""
    rows = []
    for page_number, page_text in enumerate(layout.split("\f"), start=1):
        if not TABLE.search(page_text):
            continue
        lines = page_text.splitlines()
        start = next((index + 1 for index, line in enumerate(lines) if HEADER.search(line)), None)
        if start is None:
            continue
        expected = 1
        column = next(
            (match.start(4) for line in lines[start:] if (match := ROW.match(line)) and AREA.match(match[4])),
            None,
        )
        # Derive the area column from an ordinary numbered row, allowing a wrapped area
        # only when the line immediately above a numbered row aligns with this column.
        for idx in range(start, len(lines)):
            line = lines[idx]
            matched = ROW.match(line)
            if not matched:
                if expected > 1 and re.match(r"^\s*[0-9]{1,2}[.)]\s+", line):
                    break
                continue
            seq, company, codes, area_label = matched.groups()
            if int(seq) != expected:
                break
            expected += 1
            value = AREA.match(area_label)
            area = value.group() if value else ""
            if not value and area_label.strip() in {"", "-"} and column is not None and idx > start:
                prev = lines[idx - 1]
                if AREA.fullmatch(prev.strip()):
                    prior = AREA.search(prev)
                    if prior and abs(prior.start() - column) <= 3:
                        area = prior.group()
            # Printed table cells are company names and public industry classifications.
            if len(company) > 65 or not re.fullmatch(r"[0-9A-Za-z가-힣㈜().&· ＆-]+", company) or not area:
                continue
            area_sqm = int(area.replace(",", ""))
            rows.append({
                "company": company.strip(),
                "page": page_number,
                "area_sqm": area_sqm,
                "area_label": "확장부지 희망 면적" if idx + 1 < len(lines) and re.search(
                    r"확장\s*부지\s*희망\s*면적", lines[idx+1]) else "희망 면적",
                "industry_codes": ", ".join(re.split(r"\s*,\s*", codes)),
                "project": next(
                    (" ".join(re.split(r" {3,}", title.strip())[-1].split())
                     for title in lines[:14] if re.search(r"산업\s*단지.*조성", title)), ""
                ),
            })
    return rows


def _index_candidates(fetch, text) -> list[str]:
    """Discovery only. The index does not establish dates, buyers, or demand."""
    found = []
    relevant = {}
    # The public index is paginated. A national page plus regional filters
    # retrieves filings that a single latest-first feed would omit.
    for suffix in ("&region=%EC%B6%A9%EB%B6%81", "", "&region=%EA%B2%BD%EA%B8%B0"):
        page = Page(text(fetch(NOTICE_INDEX + suffix, max_bytes=3_000_000)))
        relevant.update(dict.fromkeys(
            href for href, label in page.anchors
            if re.fullmatch(r"/programs/[0-9]+", href) and NOTICE_TOPIC.search(label)
        ))
    for raw in list(relevant)[:5]:
        mirror = Page(text(fetch(urljoin(NOTICE_INDEX, raw), max_bytes=2_000_000)))
        found.extend(
            official for href, _ in mirror.anchors
            if (official := _official(href)) and not re.search(r"download|\.pdf(?:\b|%)", unquote(official), re.I)
        )
        if len(set(found)) >= 4:
            break
    return list(dict.fromkeys(found))


def collect(terms: list[str], limit: int, as_of: date) -> tuple[list[dict], list[str]]:
    """Discover candidate public notices and confirm each company against its original PDF."""
    from radar_web import fetch, search, text

    if limit <= 0:
        return [], []
    warnings: list[str] = []
    candidates: list[str] = []
    try:
        candidates.extend(_index_candidates(fetch, text))
    except (OSError, ValueError):
        warnings.append("산업단지 공고 색인을 읽지 못했습니다.")
    queries = [f"산업단지계획 승인 신청 주민 의견청취 합동설명회 {as_of.year} site:go.kr"]
    specific = next((item for item in terms if item in {"반도체", "자동차", "화학", "배터리", "철강", "물류"}), "")
    if specific:
        queries.append(f"{specific} 산업단지계획 개발계획 설명서 주민 공람 {as_of.year} site:go.kr")
    for query in queries:
        try:
            candidates.extend(
                official for href, label in search(query, limit=8)
                if (official := _official(href)) and NOTICE_TOPIC.search(label)
            )
        except (OSError, ValueError):
            warnings.append("산업단지 공고의 공개 검색에 실패했습니다.")

    records: list[dict] = []
    seen: set[tuple[str, str]] = set()
    error_count = 0
    for source in list(dict.fromkeys(candidates))[:10]:
        try:
            document, _, _ = _download(source)
            notice = Page(text(document))
        except (OSError, ValueError):
            error_count += 1
            continue
        candidates_title = [value for value in notice.visible if len(value) <= 160 and NOTICE_TOPIC.search(value)]
        if not candidates_title:
            continue
        title = candidates_title[-1]
        stamped = ""
        for index, line in enumerate(notice.visible[:-1]):
            if line in {"등록일", "공고일", "게시일", "게재일자", "고시공고일"}:
                match = PUBLIC_DATE.search(notice.visible[index + 1])
                if match:
                    stamped = match.group().replace(".", "-")
                    break
        if stamped:
            try:
                posted = date.fromisoformat(stamped)
            except ValueError:
                continue
            if not as_of - timedelta(days=540) <= posted <= as_of:
                continue
        for pdf in _links(notice, source)[:3]:
            try:
                content, _, _ = _download(pdf)
                if not content.startswith(b"%PDF-"):
                    continue
                rows = parse_demand(_extract_pdf(content))
            except (OSError, ValueError):
                error_count += 1
                continue
            for row in rows:
                company = row["company"]
                key = (company, row["project"] or title)
                if key in seen:
                    continue
                seen.add(key)
                evidence = f"{pdf.split('#', 1)[0]}#page={row['page']}"
                records.append({
                    "company": company,
                    "title": row["project"] or title,
                    "evidence_url": evidence,
                    "quote": f"입주수요조사 표 · {company} · {row['industry_codes']} · {row['area_label']} {row['area_sqm']:,}㎡",
                    "date": stamped,
                    "stage": "산업단지계획 공람 · 입주 수요조사",
                    "next_step": "산업단지계획 승인과 분양·입주계약 진행 여부를 확인하고 대상 기업의 공장 설비·물류 투자 범위를 조사하세요.",
                    "status": "watch",
                    "page": row["page"],
                    "details": {
                        "area_sqm": row["area_sqm"], "industry_codes": row["industry_codes"], "notice_url": source,
                        "evidence_scope": "공람 첨부의 입주 희망 응답",
                    },
                })
                if len(records) >= limit:
                    return records, warnings
    if error_count:
        warnings.append(f"공람 페이지 또는 첨부 {error_count}건을 열지 못했습니다.")
    if not records:
        warnings.append("열람 범위에서 사업체명과 희망 면적이 있는 입주수요조사 PDF를 확인하지 못했습니다.")
    return records, warnings
