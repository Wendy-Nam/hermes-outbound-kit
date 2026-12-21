"""Identify business tools in first-party privacy notices. No individual contact data."""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urlsplit

import radar_web as web

VENDORS = r"채널코퍼레이션|채널톡|Intercom|Zendesk|젠데스크|Salesforce|세일즈포스|HubSpot"
SUPPORT = r"상담|CS 서비스|문의 응대|채팅|문의 접수|고객 센터"
MARKETING = r"마케팅|CRM|개인화|고객 관리|캠페인|세일즈포스|Salesforce"
UNSAFE = re.compile(r"@|\d{2,4}[-. ]\d{3,4}[-. ]\d{4}|담당자|책임자|연락처|protected\]", re.I)
DAY = r"(20\d\d)\s*[년./-]\s*(\d{1,2})\s*[월./-]\s*(\d{1,2})"


class Notice(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "svg", "noscript", "footer", "nav"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg", "noscript", "footer", "nav") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def parse(url, doc, terms, as_of):
    html = Notice()
    html.feed(doc)
    content = " ".join(" ".join(html.parts).split())
    if not re.search(r"개인정보\s*처리\s*방침", content[:1800]) or not re.search("위탁|수탁",content):
        return
    host = urlsplit(url).hostname
    if not host or re.search(r"tistory|blogspot|wordpress\.com|namu\.wiki|brunch\.co", host):
        return
    day = re.search(r"(?:시행일(?:자)?|적용일|시행 일자)\s*[:：]?\s*" + DAY, content[:2500])
    day = day or re.search(DAY + r"일?\s*(?:자로|부터)\s*효력", content)
    label = "시행·적용일" if day else "문서 표기일"
    day = day or re.search(DAY, content[:160])
    if not day:
        return
    try:
        when = date(*map(int, day.groups()))
    except ValueError:
        return
    if (as_of - when).days > 540 or (when - as_of).days > 90:
        return
    marketing = "마케팅" in terms
    for explicit in (True, False):
        if not explicit and re.search(r"(?:변경|개정)\s*전|종전|이전\s*정책|현행.{0,12}개정안", content):
            # Flattening side-by-side columns would risk attributing a retired provider to the present.
            return
        for m in re.finditer(VENDORS, content, re.I):
            after = content[m.end():m.end()+52]
            before = content[max(0, m.start()-43):m.start()]
            change = re.match(r"\s*(?:신규\s*)?(추가|삭제|제외|종료)", after)
            if explicit != bool(change):
                continue
            snippet = (before + m.group() + (change.group() if change else after)).strip()
            if not re.search(MARKETING if marketing else SUPPORT, snippet, re.I):
                continue
            if UNSAFE.search(snippet) or "Copyright" in snippet:
                continue
            if not change and re.search("삭제|제외|종료|해지|변경 전|개정 전", snippet):
                continue
            removed = change and change[1] != "추가"
            if removed and re.search(r"(?:" + VENDORS + r")\s*(신규\s*)?추가", content, re.I):
                continue
            stage = "수탁업체 명시" if not change else "수탁업체 " + change[1]
            # Trim adjacent table columns. Keep only the relevant service or change.
            if change:
                snippet = re.sub(r"^.*?(?=실시간 채팅 상담|채팅 상담|고객 상담|고객 문의)", "", snippet)
            else:
                right = re.split(r"회사는|②|개인정보 이용|소비자|계약이|위탁계약|보유 및|목적 달성|개인정보의", after)[0]
                if re.search(MARKETING if marketing else SUPPORT, right, re.I):
                    snippet = m.group() + right.rstrip()
            name = host.removeprefix("www.")
            brand = re.search(r"(?:^|[|·–—]\s*)([가-힣a-zA-Z][가-힣a-zA-Z0-9]{1,24})\s+"
                              r"(?:사용 가이드|고객센터|개인정보처리방침|Help Center)", content[:100], re.I)
            if brand and brand[1] not in {"개정", "안내", "공지", "서비스", "공지사항"} and not brand[1].isdigit():
                name = f"{brand[1]} ({name})"
            elif content.split()[0].casefold() in host.split("."):
                name = f"{content.split()[0]} ({name})"
            return dict(company=name, title=f"개인정보 처리방침 · {m.group()}",
                        quote=snippet, evidence_url=url, date=when.isoformat(), stage=f"{stage} · {label}",
                        status="closed" if removed else "review",
                        next_step="해당 업체 사용을 전제로 한 제안에서 제외합니다." if removed else
                        "공식 서비스명과 최신 방침에서 위탁 범위를 재확인하고, 기존 도구와 연동할 업무가 있는지 확인합니다.")


def collect(terms: list[str], limit: int, as_of: date):
    queries = (['"개인정보 처리방침" "Salesforce" 개정 안내 추가',
                '"개인정보처리방침" "Hubspot" 마케팅 수탁업체 변경'] if "마케팅" in terms else
               ['"개인정보처리방침" "채널코퍼레이션" 변경 추가 상담',
                '"개인정보처리방침" "Zendesk" 개정'])
    urls, warnings = {}, []
    for query in queries:
        try:
            links = web.search(query, 26)
        except (OSError, ValueError):
            warnings.append("개인정보 처리방침 검색 일부 실패")
            continue
        count = 0
        for url, label in links:
            if (not re.search("개인정보", label) or
                    re.search(r"session|token|=.{100}|@|email|utm_|password", url, re.I)):
                continue
            urls[url] = None
            count += 1
            if count == 7:
                break

    def read(url):
        try:
            return parse(url, web.text(web.fetch(url, max_bytes=4194304)), terms, as_of)
        except (OSError, ValueError):
            return False

    with ThreadPoolExecutor(5) as pool:
        results = list(pool.map(read, urls))
    failed = results.count(False)
    if failed:
        warnings.append(f"처리방침 원문 {failed}건 확인 실패")
    if not urls:
        warnings.append("처리방침 원문 링크를 찾지 못했습니다.")
    rows = sorted(filter(None, results), key=lambda r: r["date"], reverse=True)
    seen, chosen = set(), []
    signatures = set()
    for row in rows:
        signature = (row["date"], row["quote"])
        if row["company"] not in seen and signature not in signatures:
            signatures.add(signature)
            seen.add(row["company"])
            chosen.append(row)
    chosen.sort(key=lambda r: (r["status"] == "closed", not r["stage"].startswith("수탁업체 추가")))
    return chosen[:limit], warnings
