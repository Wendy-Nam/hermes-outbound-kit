"""Extract an exact project total from an official PDF's laid-out budget table.

Callers establish the publisher, fiscal year, and adopted-budget provenance.
A readable PDF alone does not establish any of those facts.
"""
from __future__ import annotations

import re
from unicodedata import normalize


_UNIT_MULTIPLIERS = {"원": 1, "천원": 1_000, "백만원": 1_000_000, "억원": 100_000_000}
_UNIT = re.compile(r"단위\s*[:：]\s*((?:천|백\s*만|억)?\s*원)")
_GROUPED_INTEGER = r"(?:[0-9]{1,3}(?:,[0-9]{3}){1,5}|[0-9]{1,18})"
_SIGNED_INTEGER = rf"[-−△▲]?\s*{_GROUPED_INTEGER}"
_AMOUNTS = re.compile(
    rf"(?P<first>{_GROUPED_INTEGER})\s+(?P<second>{_GROUPED_INTEGER})\s+(?P<delta>{_SIGNED_INTEGER})"
)
_FUNDING_LINE = re.compile(
    rf"(?:국|기|균|특|도|시|군|구|자|지|부|교|채|조|광|분|시도)\s+{_GROUPED_INTEGER}"
    rf"(?:\s+{_GROUPED_INTEGER}\s+{_SIGNED_INTEGER})?"
)
_FISCAL_TITLE = re.compile(
    r"((?:19|20)[0-9]{2})(?:년도?)?(?:제[0-9]+회)?(?:본예산|당초예산|추가경정예산|추경)"
)
_DATED_COLUMNS = re.compile(r"(?<![0-9])((?:19|20)[0-9]{2})(?:년도?)?((?:19|20)[0-9]{2})(?:년도?)?증감")
_BASE_COLUMNS = re.compile(r"(?<![가-힣])예산액전년도(?:예산액|당초예산액)(?:비교)?증감")
_AMENDED_COLUMNS = re.compile(r"(?<![가-힣])(?:경정예산액|예산액|경정액|경정)(?:기정예산액|기정액|기정)(?:비교)?증감")


def _space_free(text: str) -> str:
    return re.sub(r"\s+", "", normalize("NFKC", text)).casefold()


def _number(text: str) -> int:
    value = re.sub(r"[\s,]", "", text)
    if value.startswith(("-", "−", "△", "▲")):
        return -int(value[1:])
    return int(value)


def _columns(lines: list[str], index: int, year: int, amendment: bool) -> tuple[int, str] | None:
    # Keep the raw column boundary because some headers have no punctuation
    # before "예산액" and merging the entire line would lose the separator.
    line = lines[index]
    compact = _space_free(line)
    if not all(label in compact for label in ("부서", "정책", "단위", "세부", "증감")):
        return None
    if amendment:
        words = re.search(r"(?:경정\s*예산액|예산액|경정액|경정)\s{2,}.+", line)
        if words and _AMENDED_COLUMNS.match(_space_free(words.group())):
            return 0, "추경의 예산액(경정)과 기정예산액"
        return None
    dated = _DATED_COLUMNS.search(compact)
    if dated:
        if [int(n) for n in dated.groups()] == [year - 1, year]:
            return 1, f"{year - 1}년 예산과 {year}년 예산"
        if [int(n) for n in dated.groups()] == [year, year - 1]:
            return 0, f"{year}년 예산과 {year - 1}년 예산"
        return None
    words = re.search(r"예산액\s{2,}.+", line)
    if words:
        heading = _space_free(words.group())
        prior_split = (index > 0 and index + 1 < len(lines)
                       and lines[index - 1].strip() == "전년도"
                       and lines[index + 1].strip() == "예산액")
        if _BASE_COLUMNS.match(heading) or (heading == "예산액비교증감" and prior_split):
            return 0, "본예산의 예산액과 전년도 예산액"
    return None


def _units(lines: list[str]) -> set[str]:
    return {_space_free(match[1]) for line in lines for match in _UNIT.finditer(line)}


def _project_row(lines: list[str], index: int, target: str) -> tuple[re.Match[str], str] | None:
    line = lines[index].strip()
    if _space_free(line) == target:
        # In some layouts the three summary columns start on the next line.
        # An intervening label, empty line, or page boundary breaks the row.
        if index + 1 < len(lines):
            following = lines[index + 1]
            if following[:1].isspace():
                match = _AMOUNTS.fullmatch(following.strip())
                if match:
                    return match, line + "\n" + following.rstrip()
        return None
    cells = re.split(r" {2,}|\t+", line, maxsplit=1)
    if len(cells) != 2 or _space_free(cells[0]) != target:
        return None
    match = _AMOUNTS.fullmatch(cells[1])
    return (match, line) if match else None


def extract_budget(
    text: str, project: str, year: int, *, amendment: bool = False
) -> dict | None:
    """Read a project subtotal backed by a recognized header and exact arithmetic."""
    target = _space_free(project)
    if not target or target.startswith(("정책:", "단위:", "부서:", "ㅇ", "○", "합계", "총계")):
        return None
    pages = text.split("\f")
    fiscal_title = _FISCAL_TITLE.search(_space_free(pages[0][:300]))
    if fiscal_title and int(fiscal_title[1]) != year:
        return None
    result = None
    previous = None
    for page, page_text in enumerate(pages, start=1):
        lines = page_text.splitlines()
        units = _units(lines)
        if len(units) != 1:
            continue
        unit = next(iter(units))
        multiplier = _UNIT_MULTIPLIERS[unit]
        header = None
        for index, line in enumerate(lines):
            columns = _columns(lines, index, year, amendment)
            if columns:
                header = columns
                continue
            if not header:
                continue
            item = _project_row(lines, index, target)
            if not item:
                continue
            values, quote = item
            numbers = [_number(values[group]) for group in ("first", "second", "delta")]
            current, basis = header
            if numbers[current] - numbers[1 - current] != numbers[2]:
                continue
            if previous:
                previous_page, previous_index, previous_indent, previous_numbers = previous
                current_indent = len(line) - len(line.lstrip())
                # Conventional budget tables repeat a unit total as its sole
                # child. Merge only a directly nested row with all three
                # amounts equal and only funding-source rows in between.
                intervening = lines[previous_index + 1:index]
                repeated_child = (
                    page == previous_page and current_indent == previous_indent + 1
                    and numbers == previous_numbers
                    and all(not row.strip() or _FUNDING_LINE.fullmatch(row.strip()) for row in intervening)
                )
                if repeated_child:
                    continue
                return None
            previous = (page, index, len(line) - len(line.lstrip()), numbers)
            result = {
                "amount_won": numbers[current] * multiplier,
                "page": page,
                "quote": quote,
                "unit": unit,
                "basis": basis,
                "prior_won": numbers[1 - current] * multiplier if amendment else None,
            }
    return result


_WATER_DETAIL = re.compile(
    rf"^\s*[○ㅇ]\s*(?P<label>.+?)\s{{2,}}(?P<rate>{_GROUPED_INTEGER})원"
    rf"(?:\s*[×x]\s*(?P<count>{_GROUPED_INTEGER})식)?\s*=\s*(?P<amount>{_GROUPED_INTEGER})\s*$"
)


def extract_water_expense(text: str, project: str) -> dict | None:
    """Read one verified expense row in the adopted water utility budget layout."""
    target = _space_free(project)
    shorter = re.sub(r"^(?:상수도관|상수관)(?=스마트누수탐사)", "", target)
    results = []
    for page, page_text in enumerate(text.split("\f"), start=1):
        lines = page_text.splitlines()
        if _units(lines) != {"천원"}:
            continue
        header = _space_free("\n".join(lines[:14]))
        if not all(label in header for label in (
            "사업예산", "상하수도", "정책사업", "단위사업", "세부사업", "전년도", "예산액", "증감",
        )):
            continue
        for line in lines:
            row = _WATER_DETAIL.fullmatch(line)
            if not row or _space_free(row["label"]) not in {target, shorter}:
                continue
            amount_won = _number(row["amount"]) * 1000
            if _number(row["rate"]) * _number(row["count"] or "1") != amount_won:
                continue
            basis = "상수도사업특별회계의 지출예산서 상세 항목"
            if _space_free(row["label"]) != target:
                basis += " · 회의록의 ‘상수도관’ 또는 ‘상수관’ 표기가 예산 항목에서 생략됨"
            results.append({
                "amount_won": amount_won, "page": page, "quote": line.strip(),
                "unit": "천원", "basis": basis, "prior_won": None,
            })
    return results[0] if len(results) == 1 else None
