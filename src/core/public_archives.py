"""Find annual government publications. Search listings are never financial evidence."""
from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser
import re
from urllib.parse import urljoin, urlsplit, urlencode
import urllib.request

from public_documents import _decode, _download, _extract_pdf, validate_public_document_url
from sources_common import _NoRedirect

SEOUL = "https://news.seoul.go.kr"
ULSAN_BUDGET = "https://www.ulsan.go.kr/u/tax/contents.ulsan"
CHUNCHEON = "https://www.chuncheon.go.kr/cityhall/administrative-info/"
# Only catalogue roots. The publication and attachment addresses change every year.
INDEX = {
    "울산광역시": {"budget": (ULSAN_BUDGET + "?mId=001003001001000000",)},
    "서울특별시": {
        "plan": (SEOUL + "/gov/archives/category/admin-news_c1/intro_admin_c1/seoul_report-n1",
                 SEOUL + "/welfare/archives/category/welfare-policy_c1/major-policy-plan-n1",
                 SEOUL + "/traffic/archives/category/traffic-policy_c1/major-policy-plan-n1"),
        "budget": (SEOUL + "/gov/archives/category/tax-news_c1/info_budget_c1/data_document_budget-n2",),
    },
    "춘천시": {
        "plan": (CHUNCHEON + "municipal-info/chuncheon-major-administration/major-plan/",),
        "budget": (CHUNCHEON + "housekeeping/budget-statement/{year}/",),
    },
    "군산시": {
        "plan": ("https://www.gunsan.go.kr/main/m379",),
        "budget": ("https://www.gunsan.go.kr/main/m379",),
    },
}
INTERESTS = (
    ("육아|아이|엄마|아빠|여성|가족|양육|아동|보육|출생", "여성가족|아동|보육|복지|welfare/"),
    ("상수|수도관|누수|관망", "상수도사업|시설관리|수도"),
    ("교통|버스|자전거|지하철|철도|주차|택시|동행카드", "교통|도로|traffic/"),
    ("체육|스포츠|태권도|수영|경기장|관광", "체육|관광|문화"),
    ("건강|의료|방역", "건강|보건"),
    ("청소|환경|녹지|공원|수질", "환경|녹지|공원"),
    ("전산|디지털|시스템|데이터", "정보|디지털|스마트"),
    ("기업|경제|창업", "경제|산업"),
)
SKIP = re.compile(r"예산(?:서)?[（(]?안(?!내)|요구서|심의자료|보도자료|설명자료|편성지침|주간업무|월간업무|회의록|결산서")
ATTACHMENT = re.compile(r"\.pdf(?:$|[?#])|(?:filedown|download|downfile|filedownload)", re.I)


def flat(text):
    return re.sub(r"\s+", "", text).casefold()


def priority(project, label):
    if "기획행정국" in label and re.search("체육|태권도|스포츠", project):
        return 2
    for pattern, department in INTERESTS:
        if re.search(pattern, project):
            return int(bool(re.search(department, label)))
    return 0


@dataclass(frozen=True)
class Link:
    url: str
    label: str
    before: str = ""
    section: str = ""


@dataclass(frozen=True)
class File:
    url: str
    index: str
    label: str
    round: int = 0


class Page(HTMLParser):
    def __init__(self, url, raw):
        super().__init__()
        self.url, self.title, self.section = url, "", ""
        self.links, self.recent, self.years = [], [], {}
        self.year_menu, self.year_value = False, ""
        self.in_title, self.hidden, self.href = False, 0, ""
        self.feed(raw)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "template"):
            self.hidden += 1
        if self.hidden:
            return
        if tag == "title":
            self.in_title = True
        if self.url.startswith(ULSAN_BUDGET + "?"):
            attributes = dict(attrs)
            if tag == "select":
                self.year_menu = attributes.get("name") == "mId"
            if tag == "option" and self.year_menu:
                value = attributes.get("value") or ""
                self.year_value = value if re.fullmatch(r"[0-9]{18}", value) else ""
        if tag == "a":
            self.href = dict(attrs).get("href") or ""
            self.before = " ".join(self.recent[-4:])[-165:]
            self.anchor = []
            self.link_title = (dict(attrs).get("title") or "")[:300]
        if tag == "img" and self.href:
            self.anchor.append(dict(attrs).get("alt") or "")

    def handle_data(self, data):
        if self.hidden or not data.strip():
            return
        text = " ".join(data.split())
        if self.year_value and re.fullmatch(r"20[0-9]{2}", text):
            self.years[int(text)] = self.year_value
        if self.in_title:
            self.title += text
        if self.href:
            self.anchor.append(text)
        else:
            self.recent.append(text)
            if len(text) < 52 and re.search(r"당초|제\s*\d+\s*[차회]\s*추|세[입출]예산사업명세서", flat(text)):
                self.section = (self.section + "|" + text)[-160:]

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template"):
            self.hidden = max(0, self.hidden-1)
        if tag == "option":
            self.year_value = ""
        if tag == "select":
            self.year_menu = False
        if tag == "title":
            self.in_title = False
        if tag != "a" or not self.href:
            return
        href, self.href = self.href, ""
        if href.startswith(("#", "javascript:")):
            return
        try:
            url = validate_public_document_url(urljoin(self.url, href))
            if self.url.startswith("https://search.naver.com/") or urlsplit(url).hostname == urlsplit(self.url).hostname:
                label = " ".join(self.anchor)[:300]
                if label == "첨부파일" and _ulsan_attachment(url):
                    label = self.link_title
                self.links.append(Link(url, label, self.before, self.section))
        except ValueError:
            pass


def _ulsan_attachment(url):
    parsed = urlsplit(url)
    return (parsed.netloc == "www.ulsan.go.kr" and parsed.path == "/u/media/data.do"
            and re.fullmatch(r"mediaId=MEDIA_[0-9]+", parsed.query) is not None)


def read_page(url):
    data, _, charset = _download(url)
    if data.startswith(b"%PDF-"):
        raise ValueError("원문을 공개한 목록이 필요합니다.")
    return Page(url, _decode(data, charset))


def read_pdf(url):
    data, _, _ = _download(url)
    if not data.startswith(b"%PDF-"):
        raise ValueError("텍스트 PDF가 아닙니다.")
    return _extract_pdf(data)


def search_public(agency, year, kind):
    # Public search only receives institution, year and generic document type.
    term = "주요업무계획" if kind == "plan" else "본예산 예산서"
    url = "https://search.naver.com/search.naver?" + urlencode({"query": f"{agency} {year} {term} site:go.kr"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    req = urllib.request.Request(url, headers={"User-Agent": "Hermes-Outbound-Kit/Public-Documents"})
    try:
        with opener.open(req, timeout=10) as response:
            raw = response.read(2500000)
        page = Page(url, raw.decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("공개 검색 연결 실패") from exc
    pattern = "업무계획|시정계획" if kind == "plan" else "예산서|본예산"
    urls = []
    for link in page.links:
        label = flat(re.sub("<[^>]+>", "", link.label))
        if (re.search(pattern, label) and not SKIP.search(label) and not ATTACHMENT.search(link.url)
                and link.url not in urls):
            urls.append(link.url)
    return urls[:4]


def has_agency(title, agency):
    name = r"\s*".join(map(re.escape, flat(agency)))
    return bool(re.search(r"(?<!\w)" + name + r"(?:청|대표|홈페이지)?(?!\w)", title))


def portals(agency, year, kind, project, problems):
    """Follow the year in an annual list, or a public search result with a verified publisher."""
    urls = INDEX.get(agency, {}).get(kind, ())
    has_catalogue = bool(urls)
    if not has_catalogue:
        try:
            urls = search_public(agency, year, kind)
        except ValueError as exc:
            problems.append(str(exc))
            return
    topic = r"업무계획|시정계획|업무보고" if kind == "plan" else r"본예산|당초예산|예산서"
    seen = set()
    has_annual_files = False
    for seed in sorted(urls, key=lambda u: -priority(project, u)):
        seed = seed.format(year=year)
        seen.add(seed)
        try:
            page = read_page(seed)
        except ValueError as exc:
            problems.append(str(exc))
            continue
        trusted = has_catalogue
        if agency == "울산광역시" and kind == "budget" and page.years.get(year):
            annual_url = ULSAN_BUDGET + "?" + urlencode({"mId": page.years[year]})
            if page.url != annual_url:
                try:
                    page = read_page(annual_url)
                except ValueError as exc:
                    problems.append(str(exc))
                    continue
        if not trusted and not has_agency(page.title, agency):
            continue
        if re.search(topic, flat(page.title)) and not SKIP.search(flat(page.title)):
            has_annual_files |= bool(files(page, agency, year, kind, project))
            yield page
        matching = []
        for link in page.links:
            label = flat(link.label[:60])
            if (str(year) in label and re.search(topic, label) and not SKIP.search(label)
                    and not ATTACHMENT.search(link.url) and "추경" not in label
                    and not re.search(r"/(?:tag|category)/", link.url)):
                matching.append(link)
        for link in sorted(matching, key=lambda x: -priority(project, x.label))[:4]:
            if link.url in seen or link.url == seed:
                continue
            seen.add(link.url)
            try:
                child = read_page(link.url)
            except ValueError as exc:
                problems.append(str(exc))
                continue
            title = flat(child.title)
            if (str(year) in title and re.search(topic, title) and not SKIP.search(title)
                    and (trusted or has_agency(child.title, agency))):
                has_annual_files |= bool(files(child, agency, year, kind, project))
                yield child
    if not has_catalogue or has_annual_files:
        return
    # A preconfigured catalogue may be stale or omit a newly published fiscal year.
    try:
        alternatives = search_public(agency, year, kind)
    except ValueError as exc:
        problems.append(str(exc))
        return
    for url in alternatives:
        if url in seen:
            continue
        seen.add(url)
        try:
            page = read_page(url)
        except ValueError as exc:
            problems.append(str(exc))
            continue
        title = flat(page.title)
        if (has_agency(page.title, agency) and re.search(topic, title)
                and not SKIP.search(title) and files(page, agency, year, kind, project)):
            yield page


def files(page, agency, year, kind, project):
    """Turn labels on the official page into document roles. Never infer roles from search snippets."""
    title = flat(page.title)
    annual = str(year) in title
    if SKIP.search(title) or (not annual and re.search(r"20\d{2}년", title)):
        return []
    results, seen = [], set()
    for link in page.links:
        ulsan = agency == "울산광역시" and kind == "budget" and _ulsan_attachment(link.url)
        if link.url in seen or (not ulsan and not ATTACHMENT.search(link.url)):
            continue
        label = flat(link.label)
        nearby = flat(link.before)
        context = flat(link.section)
        if SKIP.search(label) or re.search(r"20\d\d년", label) and str(year) not in label:
            continue
        if not annual and not (str(year) in label or str(year) in nearby[-30:]):
            continue
        if kind == "plan":
            if not annual and str(year) not in label and not re.search(str(year)+r"년(?:주요)?업무계획$", nearby):
                continue
            if not annual and re.search(r"20\d{2}", label) and str(year) not in label:
                continue
            if SKIP.search(label) or "예산" in label or ("업무" not in title and "업무" not in label):
                continue
            results.append(File(link.url, page.url, link.label))
        else:
            if not annual or "추경" in title or "추가경정" in title:
                continue
            number = 0
            if ulsan:
                # Attachment titles mark the fiscal year and adopted expenditure file.
                allowed = rf"^\[새창\]{year}년예산서_당초_.*(?:지출예산서|세출예산사업명세서)다운로드$"
                if not re.fullmatch(allowed, label):
                    continue
            elif agency == "춘천시":
                section = re.findall(r"(?:당초|제(\d+)[회차]추)", context)
                if not section:
                    continue
                number = int(section[-1] or 0)
                if number:
                    if "세출예산사업명세서" not in re.split(r"제\d+[회차]추", context)[-1]:
                        continue
                    label = link.before.split()[-1] if link.before else ""
                    if not re.search(r"국$|기관$|교육원$|센터$|보건소$|읍면동", label):
                        continue
                elif not nearby.endswith("일반회계"):
                    continue
            else:
                match = re.search(r"제(\d+)[회차](추경|추가경정)", label)
                if match:
                    number = int(match[1])
                elif re.search("세입|총괄|총칙|기금|간주|성인지|명시이월|특별회계|추경|추가경정|채무|총계|전체파일", label):
                    continue
                elif agency == "서울특별시":
                    if not re.search(r"실$|국$|단$|본부$|관$|위원회$|센터$|사업소$|원$", label):
                        continue
                elif "세출예산사업명세서" not in nearby+label and not re.search("예산서|본예산|일반회계", label):
                    continue
            display = link.label
            if agency == "춘천시":
                display = label if number else "당초 일반회계"
            elif not ulsan and "세출예산사업명세서" in nearby:
                display = link.before.split("세출예산사업명세서")[-1][-32:] or link.label
            results.append(File(link.url, page.url, display, number))
        seen.add(link.url)
    return sorted(results, key=lambda x: (x.round, -priority(project, x.label)))


def plan_excerpt(text, project, year):
    """Prefer a project heading over a table of contents. Keep the same column on spreads."""
    cover = flat(text[:900])
    heading_year = re.search(r"(20[0-9]{2})(?:년도?)?(?:주요)?(?:업무계획|업무보고|시정계획)", cover)
    if (heading_year and heading_year[1] != str(year)) or str(year) not in cover or not re.search("업무계획|업무보고|시정계획", cover):
        return None
    pattern = re.compile(r"\s*".join(map(re.escape, flat(project))), re.I)
    matches = []
    for page, block in enumerate(text.split("\f"), 1):
        lines = block.splitlines()
        for pos, line in enumerate(lines):
            hit = pattern.search(line)
            if not hit:
                continue
            cleaned = re.sub(r"^\s*[\d.()Ⅰ-Ⅹ·\-□○ㅇ]+\s*", "", line).strip()
            tail = line[hit.end():]
            if (hit.start() and line[hit.start()-1].isalnum()) or re.match(r"(?:유지보수|해체|철거|보수|증설|해지)", flat(tail)):
                continue
            if tail and tail[0].isalnum() and not re.match(r"사업(?:\s|$)", tail):
                continue
            heading = int(flat(cleaned) == flat(project))
            left = hit.start() if hit.start() >= 34 else 0
            # Some plans use two-page spreads: preserve only the column containing the title.
            split = re.search(r" {18,}\S", line[hit.end():])
            right = hit.end()+split.end()-1 if split else None
            parts = []
            for candidate in lines[pos:pos+13]:
                segment = candidate[left:right].strip()
                if not segment or segment.isdecimal() or re.search(r"☎|@|\d{2,4}-\d{3,4}-\d{4}", segment):
                    continue
                if parts and re.match(r"(?:\d{1,2}\.\s+|□\s*(?:'|’)?\d{2}년)", segment):
                    break
                parts.append(" ".join(segment.split()))
            excerpt = " ".join(parts)[:320]
            substantive = bool(re.search("기간|년|억|백만|추진|준공|대상|지원금|개소|운영|추진|조성", excerpt[len(project):]))
            if excerpt and substantive:
                matches.append((heading, min(160, len(excerpt)), -page, excerpt))
    if matches:
        _, _, page, quote = max(matches)
        return {"page": -page, "quote": quote}


def amounts(text, project, year, amendment):
    from public_budget import extract_budget
    row = extract_budget(text, project, year, amendment=amendment)
    if row:
        return row
    # Only a terminal generic suffix is interchangeable. Do not drop "유지보수" or "운영".
    alternate = project[:-2].rstrip() if project.endswith("사업") else project + "사업"
    if len(flat(alternate)) >= 5 and flat(project) not in {flat(line) for line in text.splitlines()}:
        row = extract_budget(text, alternate, year, amendment=amendment)
        if row:
            row["basis"] += " · 사업명 끝의 ‘사업’ 표기 차이"
            return row


def _empty(kind, problems, count):
    title = "업무계획서" if kind == "plan" else "예산서"
    note = f"공식 {title}에서 사업을 확인하지 못했습니다. 확인한 PDF {count}건."
    if problems:
        note += f" 열람 오류 {len(problems)}건. {problems[0]}"
    return {"source": "", "status": "열람 실패" if problems and not count else "미확인",
            "quotes": [], "note": note, "checked": count}


def review_water_expense(source, agency, year, project):
    """Verify a selected attachment against its issuer's adopted budget listing."""
    if agency != "울산광역시" or not _ulsan_attachment(source):
        return None
    for page in portals(agency, year, "budget", project, []):
        candidates = files(page, agency, year, "budget", project)
        for doc in candidates:
            if doc.url != source or "상수도사업특별회계" not in doc.label:
                continue
            from public_budget import extract_water_expense
            item = extract_water_expense(read_pdf(source), project)
            if item:
                return reconcile(doc, item, [doc], project, year, 1)
    return None


def research(agency, year, project, kind):
    """Bounded online search. Never use a plan figure as a budget."""
    problems, seen = [], set()
    count = 0
    limit = 6 if kind == "plan" else 9
    for page in portals(agency, year, kind, project, problems):
        matches = []
        limited = False
        candidates = files(page, agency, year, kind, project)
        for doc in candidates:
            if doc.url in seen or doc.round:
                continue
            if matches and len(seen) >= 3:
                limited = True
                break
            if len(seen) >= limit:
                return _empty(kind, problems + ["조사 문서 수 한도에 도달했습니다."], count)
            seen.add(doc.url)
            try:
                text = read_pdf(doc.url)
                count += 1
            except ValueError as exc:
                problems.append(str(exc))
                continue
            if kind == "plan":
                result = plan_excerpt(text, project, year)
                if result:
                    return {"status": "사업명 확인", "source": doc.url, "index": doc.index, "checked": count,
                            "page": result["page"], "quotes": [result["quote"]],
                            "note": f"{year}년 업무계획 PDF {result['page']}쪽. 계획서의 총사업비와 해당 연도 예산은 구분합니다."}
            else:
                original = amounts(text, project, year, False)
                if original is None and _ulsan_attachment(doc.url) and "상수도사업특별회계" in doc.label:
                    from public_budget import extract_water_expense
                    original = extract_water_expense(text, project)
                if original:
                    matches.append((doc, original))
        if len(matches) > 1:
            return ambiguous(matches, count, "본예산")
        if matches:
            report = reconcile(*matches[0], candidates, project, year, count)
            if limited or problems:
                report["note"] += " 일부 부서만 대조했습니다. 동명 사업은 소관 부서를 확인하세요."
            return report
    return _empty(kind, problems, count)


def ambiguous(matches, count, stage):
    return {"source": "", "index": matches[0][0].index, "quotes": [],
            "status": "복수 후보", "checked": count,
            "note": f"{stage}에서 같은 이름의 사업이 여러 파일에 있습니다. 담당 부서를 대조하기 전에는 금액을 채택하지 않습니다.",
            "candidates": [{"source": doc.url, "file": doc.label, "page": row["page"]} for doc, row in matches]}


def reconcile(doc, original, candidates, project, year, count):
    history = [dict(original, label="본예산", file=doc.label, source=doc.url)]
    notes = []
    incomplete = False
    partial_departments = False
    rounds = sorted({x.round for x in candidates if x.round})
    if len(rounds) > 5:
        notes.append("추경 5회까지만 확인했습니다.")
        incomplete = True
    if not rounds:
        notes.append("추경 자료를 대조하지 못했습니다.")
    for number in rounds[:5]:
        batch = [x for x in candidates if x.round == number]
        prior = history[-1]["amount_won"]
        hits, errors = [], 0
        for index, file in enumerate(batch[:12]):
            if hits and index >= 3:
                break
            try:
                text = read_pdf(file.url)
                count += 1
            except ValueError:
                errors += 1
                continue
            item = amounts(text, project, year, True)
            if item:
                hits.append((file, item))
        if len(hits) > 1:
            return ambiguous(hits, count, f"{number}차 추경")
        if not hits:
            notes.append(f"{number}차 추경에서 같은 사업의 변경액을 확인하지 못했습니다." +
                         (" 일부 파일 미확인." if errors or len(batch)>12 else ""))
            continue
        file, item = hits[0]
        found = dict(item, source=file.url, label=f"{number}차 추경", file=file.label)
        if len(batch) > 3 or errors:
            partial_departments = True
        if found["prior_won"] != prior:
            notes.append(f"{number}차 추경의 기정액이 앞선 예산과 다릅니다. 중간 변경 내역을 확인하세요.")
            incomplete = True
            break
        history.append(found)
    latest = history[-1]
    if partial_departments:
        notes.append("다른 부서의 동명 사업 여부는 추가 확인이 필요합니다.")
    notes.append("확인한 예산서 기준이며 집행액이나 남은 발주액은 아닙니다.")
    return {"status": "예산 변동 재검토" if incomplete else "예산서 대조",
            "source": latest["source"], "index": doc.index, "page": latest["page"],
            "amount_won": latest["amount_won"], "history": history, "quotes": [],
            "note": " ".join(notes), "checked": count}
