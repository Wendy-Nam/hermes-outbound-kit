"""Find evidence for buyers' public professional roles and official contact routes."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import re
from urllib.parse import urldefrag, urljoin, urlsplit

import radar_web as web


_CONTACT = re.compile(r"\b(?:contacts?|contactez|kontakt|contatti|contacto|inquiry|enquiry|nous joindre|impressum|legal notice)\b", re.I)
_VENDORS = re.compile(r"\b(?:partnerships?[-/ ]suppliers?|vendor[- ]registration|supplier[- ](?:registration|portal|inquiry)|become[- ]a[- ]supplier)\b", re.I)
_TEAM = re.compile(r"\b(?:team|people|leadership|management|staff|our story|about|über uns|unternehmen|equipe|équipe|a propos)\b", re.I)
_PROCUREMENT = re.compile(
    r"(?:"
    r"(?=.*\b(?:procurement|purchasing|sourcing|buying|buyer|einkauf|beschaffung|acheteur|achats|compras|acquisti)\w*\b)"
    r"(?=.*\b(?:head|chief|officer|specialist|manager|director|president|lead|coordinator|buyer|"
    r"leiter|leitung|einkäufer|acheteur|responsable|directeur|gerente|responsabile)\w*\b)"
    r"|\b(?:einkaufsleiter|einkaufsleitung|einkäufer)\b)", re.I
)
_MANAGEMENT = re.compile(
    r"\b(?:managing director|chief executive officer|ceo|president|founder|"
    r"gesch[aä]ftsführ(?:ung|er|erin)|directeur général|directrice générale)\b", re.I
)
_OTHER = re.compile(
    r"(?=.*\b(?:supply chain|category|product development|operations|imports?|logistics)\b)"
    r"(?=.*\b(?:head|manager|director|president|lead|specialist)\b)", re.I
)
_NONCURRENT = re.compile(r"\b(?:former|previous|previously|retired|ex[- ]|ehemalig\w*|früher|ancien\w*|previous experience)\b", re.I)
_WORD = r"[^\W\d_]+(?:[’'\-][^\W\d_]+)*\.?"
_NAME = re.compile(rf"{_WORD}(?:\s+{_WORD}){{1,4}}", re.UNICODE)
_NAME_DENY = re.compile(
    r"\b(?:our|the|team|company|group|office|email|contact|sales|manager|director|leadership|lead|product|"
    r"global|principal|specialist|sourcing|procurement|purchasing|portfolio|logistics|operations|"
    r"press|search|about|information|career|resources|department|manufacturing|software|solution|rights|"
    r"north|south|ltd|inc|gmbh|llc|llp|bv|privacy|country|national|customers?|hiring|vacancy|apply|seeking|"
    r"meet|staff|executive|regional|senior|commercial|strategic|category|supply|distribution|welcome)\b", re.I)
_PHONE = re.compile(r"(?<!\w)(?:\+1[ .-])?(?:\([2-9]\d{2}\)|[2-9]\d{2})[ .-]\d{3}[ .-]\d{4}(?!\w)")
_RELEVANT = re.compile(r"\b(?:contact|einkauf|procurement|purchasing|buying|sourcing|buyer|"
                       r"leadership|team|people|management|about|legal|impressum|kontakt)\b", re.I)
_BLOCK = {"address", "article", "aside", "br", "dd", "div", "dt", "footer", "h1", "h2", "h3", "h4",
          "h5", "h6", "header", "li", "main", "p", "section", "td", "th", "tr", "ul"}
_HIDDEN = {"script", "style", "noscript", "template", "svg"}
_MAX_PAGES = 9
_INTERVIEW = re.compile(
    rf"(?:['’]s |^)((?:Senior |Group |Chief )?(?:Buying|Procurement|Purchasing|Sourcing) (?:Manager|Director|Officer)), "
    rf"({_WORD}(?: {_WORD}){{1,3}}), (?:tells us|told us|says|said|explains)\b", re.I)
_ATTRIBUTION = re.compile(r"\(([^()]{2,170}\s+[-–—]\s+[^()]{2,100})\)")


def _site(url: str) -> str:
    return (urlsplit(url).hostname or "").removeprefix("www.")


def _same_page(base: str, href: str) -> str:
    if not href or href.startswith("#"):
        return ""
    url = urldefrag(urljoin(base, href))[0]
    if web.public_url(url) and _site(url) == _site(base) and not urlsplit(url).query and "@" not in url:
        return url
    return ""


class _CompanyPage(HTMLParser):
    def __init__(self, html: str):
        super().__init__()
        self.hidden: list[str] = []
        self.blocks: list[str] = []
        self.parts: list[str] = []
        self.phones: list[str] = []
        self.form = False
        self.form_depth = 0
        self.feed(html)
        self._break()

    def _break(self):
        line = " ".join("".join(self.parts).split())
        if line:
            self.blocks.append(line)
        self.parts.clear()

    def handle_starttag(self, tag, attrs):
        if tag in _HIDDEN:
            self.hidden.append(tag)
        if self.hidden:
            return
        if tag in _BLOCK:
            self._break()
        attrs = dict(attrs)
        href = attrs.get("href") or ""
        if tag == "a" and href.lower().startswith("tel:"):
            self.phones.append(href[4:])
        if tag == "form":
            self.form_depth += 1
        if tag == "textarea" and self.form_depth:
            self.form = True
        if "nf-form-cont" in (attrs.get("class") or "").split():
            self.form = True

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
            return
        if tag == "form":
            self.form_depth = max(0, self.form_depth - 1)
        if tag in _BLOCK:
            self._break()

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def _kind_code(role: str) -> str:
    if re.search(r"\b(?:media|advertising|ads?|digital marketing|programmatic|traffic)\b", role, re.I):
        return ""
    if _PROCUREMENT.search(role) or re.fullmatch(r"(?:senior |junior )?buyer", role, re.I):
        return "procurement"
    if _MANAGEMENT.search(role):
        return "management"
    if _OTHER.search(role):
        return "other"
    return ""


def _kind(role: str) -> str:
    if not role or len(role) > 100 or _NONCURRENT.search(role) or "@" in role:
        return ""
    return _kind_code(role)


def _name(value: str) -> str:
    value = re.sub(r"^(?:Mr|Mrs|Ms|Dr)\.?\s+", "", value, flags=re.I)
    if len(value) > 64 or not _NAME.fullmatch(value) or _NAME_DENY.search(value):
        return ""
    words = value.split()
    if not (value.isupper() or (words[0][0].isupper() and words[-1][0].isupper())):
        return ""
    return value.title() if value.isupper() else value


def _named_role(line: str):
    parts = re.split(r"\s+[-–—|·]\s+|,\s+", line, maxsplit=1)
    if len(parts) == 2 and (name := _name(parts[0])) and (kind := _kind(parts[1])):
        return name, parts[1], kind
    return None


def _people(page: _CompanyPage, url: str):
    for index, line in enumerate(page.blocks):
        if interview := _INTERVIEW.search(line):
            if (name := _name(interview[2])) and not _NONCURRENT.search(line[:interview.end()]):
                yield {"name": name, "role": interview[1], "kind": "procurement", "url": url,
                       "quote": interview[0].removeprefix("'s ").removeprefix("’s "), "role_context": "publication"}
        for citation in _ATTRIBUTION.finditer(line):
            if found := _named_role(citation[1]):
                name, role, kind = found
                yield {"name": name, "role": role, "kind": kind, "url": url,
                       "quote": citation[0], "role_context": "publication"}
        kind = _kind(line)
        if kind and index:
            previous = page.blocks[index - 1]
            name = _name(previous)
            if name and not (index >= 2 and _NONCURRENT.search(page.blocks[index - 2])
                             and not _kind_code(page.blocks[index - 2])):
                yield {"name": name, "role": line, "kind": kind, "url": url,
                       "quote": previous + " · " + line}
        if kind == "management" and index + 1 < len(page.blocks):
            following = page.blocks[index + 1]
            if line.casefold() in {"geschäftsführung", "geschäftsführer", "managing director", "chief executive officer"}:
                for part in re.split(r"\s+[-–|&]\s+", following):
                    if name := _name(part):
                        yield {"name": name, "role": line, "kind": kind, "url": url,
                               "quote": line + " · " + following}
        if len(line) <= 170 and (found := _named_role(line)):
            name, role, kind = found
            yield {"name": name, "role": role, "kind": kind, "url": url, "quote": line}


def _phone(values):
    for written in values:
        # Exclude country-code extensions and tracking parameters.
        if not re.fullmatch(r"[+\d .()\-]{8,30}", written):
            continue
        digits = re.sub(r"\D", "", written)
        if 8 <= len(digits) <= 15:
            return ("+" if written.startswith("+") else "") + digits
    return ""


def _read(url: str):
    try:
        markup = web.text(web.fetch(url, max_bytes=4_000_000, same_host=True))
        return url, markup, _CompanyPage(markup)
    except (ValueError, OSError):
        return url, "", None


def _linked_pages(markup: str, url: str):
    parser = web.Links()
    parser.feed(markup)
    for href, labels in parser.links.items():
        target = _same_page(url, href)
        if not target or len(target) > 256:
            continue
        path = urlsplit(target).path
        if re.search(r"\.(?:pdf|xml|jpe?g|png|zip|docx?)$", path, re.I):
            continue
        label = (" ".join(labels) + " " + path).replace("-", " ").replace("_", " ")
        if re.search(r"\b(?:privacy|faq|terms|events|careers|job|vacancy|newsletter)\b", label, re.I):
            continue
        if _CONTACT.search(label) or _VENDORS.search(label):
            yield 0, target
        elif _TEAM.search(label) or _RELEVANT.search(label):
            yield 1, target


def inspect_company(website: str, urls=()) -> tuple[dict, list[str]]:
    """Inspect only a company's own public pages. Never harvest email addresses."""
    people, contacts = {}, {}
    warnings: list[str] = []
    if not isinstance(website, str) or not web.public_url(website) or not _same_page(website, website):
        return {"people": [], "contacts": []}, ["공식 홈페이지의 공개 HTTPS 주소를 확인하세요."]

    pending = {urldefrag(website)[0]: -2}
    for url in urls:
        if isinstance(url, str) and (same := _same_page(website, url)):
            pending.setdefault(same, -1)
    visited = set()
    with ThreadPoolExecutor(max_workers=4) as pool:
        while pending and len(visited) < _MAX_PAGES:
            first = len(visited) == 0
            count = min(1 if first else 4, _MAX_PAGES - len(visited))
            batch = sorted(pending, key=pending.get)[:count]
            for url in batch:
                visited.add(url)
                del pending[url]
            for url, markup, page in pool.map(_read, batch):
                if page is None:
                    warnings.append(f"공식 페이지 열람 실패 · {url}")
                    continue
                if re.search(r"/(?:p|products?|collections|cart|search|login|account|jobs?|investor-relations)/", urlsplit(url).path, re.I):
                    continue
                for item in _people(page, url):
                    key = item["name"].casefold(), item["kind"]
                    if key not in people or (people[key].get("role_context") == "publication"
                                             and item.get("role_context") != "publication"):
                        people[key] = item
                path = urlsplit(url).path.replace("-", " ").replace("_", " ")
                vendor = bool(_VENDORS.search(path)) and any(
                    re.search(r"\b(?:suppliers?|vendors?|new brands?)\b", text, re.I) for text in page.blocks)
                is_contact = vendor or bool(_CONTACT.search(path))
                if url == urldefrag(website)[0] or is_contact:
                    labeled_phones = [
                        match.group() for block in page.blocks if len(block) < 80
                        and re.match(r"(?:tel(?:ephone)?|phone|call|telefon)\b", block, re.I)
                        and not re.search(r"fax|팩스", block, re.I) for match in _PHONE.finditer(block)
                    ] if is_contact else []
                    phone = _phone(page.phones or labeled_phones)
                    if phone or (is_contact and (page.form or vendor or any(
                        re.search(r"\b(?:get in touch|contact (?:us|form)|enquiries|inquiries|kontaktformular)\b", text, re.I)
                        for text in page.blocks))):
                        contacts[url] = {"url": url, "phone": phone, "form": page.form and is_contact}
                        if vendor:
                            contacts[url]["supplier"] = True
                            if any(re.search(r"\b(?:not (?:currently )?(?:accepting|onboarding|taking on) (?:any )?new (?:vendors|suppliers|brands)|(?:domestic|local|UK|US|EU)[- ](?:suppliers|vendors|manufacturers) only|must (?:be based|manufacture|produce) in (?:the )?(?:UK|US|EU|Europe))\b", text, re.I)
                                   for text in page.blocks):
                                contacts[url]["restricted"] = True
                for priority, target in _linked_pages(markup, url):
                    if target not in visited:
                        pending.setdefault(target, priority)
    order = {"procurement": 0, "management": 1, "other": 2}
    return {"people": sorted(people.values(), key=lambda item: order[item["kind"]])[:12],
            "contacts": sorted(contacts.values(), key=lambda item: (not item.get("supplier"), not item["form"]))[:6]}, warnings
