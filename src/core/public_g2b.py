"""Match normalized 나라장터 records to a specific public-sector sales project."""
from __future__ import annotations

from datetime import date, datetime
import re
import unicodedata
from urllib.parse import parse_qsl, urlsplit

G2B_STAGE_ENDPOINTS: dict[str, dict[str, str]] = {
    "order_plan": {
        "label": "발주계획",
        "servc": "https://apis.data.go.kr/1230000/ao/OrderPlanSttusService/getOrderPlanSttusListServcPPSSrch",
        "thng": "https://apis.data.go.kr/1230000/ao/OrderPlanSttusService/getOrderPlanSttusListThngPPSSrch",
        "cnstwk": "https://apis.data.go.kr/1230000/ao/OrderPlanSttusService/getOrderPlanSttusListCnstwkPPSSrch",
        "frgcpt": "https://apis.data.go.kr/1230000/ao/OrderPlanSttusService/getOrderPlanSttusListFrgcptPPSSrch",
    },
    "prespec": {
        "label": "사전규격",
        "servc": "https://apis.data.go.kr/1230000/ao/HrcspSsstndrdInfoService/getPublicPrcureThngInfoServcPPSSrch",
        "thng": "https://apis.data.go.kr/1230000/ao/HrcspSsstndrdInfoService/getPublicPrcureThngInfoThngPPSSrch",
        "cnstwk": "https://apis.data.go.kr/1230000/ao/HrcspSsstndrdInfoService/getPublicPrcureThngInfoCnstwkPPSSrch",
        "frgcpt": "https://apis.data.go.kr/1230000/ao/HrcspSsstndrdInfoService/getPublicPrcureThngInfoFrgcptPPSSrch",
    },
    "bid_notice": {
        "label": "입찰공고",
        "servc": "https://apis.data.go.kr/1230000/ad/BidPublicInfoService02/getBidPblancListInfoServcPPSSrch02",
        "thng": "https://apis.data.go.kr/1230000/ad/BidPublicInfoService02/getBidPblancListInfoThngPPSSrch02",
        "cnstwk": "https://apis.data.go.kr/1230000/ad/BidPublicInfoService02/getBidPblancListInfoCnstwkPPSSrch02",
        "frgcpt": "https://apis.data.go.kr/1230000/ad/BidPublicInfoService02/getBidPblancListInfoFrgcptPPSSrch02",
    },
}

STAGES = {"order_plan": 0, "prespec": 1, "bid_notice": 2}
FIELDS = ("stage", "title", "url", "notice_no", "posted_at", "expected_period",
          "budget", "agency", "conditions", "notice_seq")


def _text(value: object) -> str:
    return str(value).strip() if isinstance(value, (str, int)) and not isinstance(value, bool) else ""


def _name(value: object) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", _text(value))).casefold()


def _date(value: object) -> date | None:
    value = _text(value)
    match = re.fullmatch(r"(\d{4})-?(\d{2})-?(\d{2})(?:[ T]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?|\d{4})?", value)
    if match is None:
        return None
    try:
        result = date(*map(int, match.groups()))
        # Parse the clock too, so malformed times do not make a bid actionable.
        if len(value) not in (8, 10):
            if value[8:].isdigit():
                datetime.strptime(value, "%Y%m%d%H%M")
            else:
                datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result
    except ValueError:
        return None


def safe_g2b_url(value: str) -> str:
    if not value or re.search(r"[\s\\<>]", value):
        return ""
    try:
        parsed = urlsplit(value)
        if (parsed.scheme != "https" or parsed.username or parsed.password
                or parsed.port is not None):
            return ""
        if parsed.hostname not in {"g2b.go.kr", "www.g2b.go.kr"}:
            return ""
        # Reject embedded secrets as well as unsafe origins.
        if any(re.sub(r"[^a-z]", "", key.lower()) in {
            "servicekey", "token", "apikey", "accesstoken", "password",
        } for key, _ in parse_qsl(parsed.query)):
            return ""
    except ValueError:
        return ""
    return value


def _records(data: dict):
    items = data.get("items")
    if isinstance(items, dict):
        yield from (item for item in items.values() if isinstance(item, dict))
    for key in ("new_actionable", "changed_actionable", "records"):
        rows = data.get(key)
        if isinstance(rows, list):
            yield from (row for row in rows if isinstance(row, dict))


def _year(raw: dict, row: dict) -> str:
    explicit = _text(raw.get("fiscal_year"))
    if explicit:
        return explicit
    title_years = set(re.findall(r"(?<!\d)((?:19|20)\d{2})(?=\s*년)", row["title"]))
    if title_years:
        return title_years.pop() if len(title_years) == 1 else ""
    posted = _date(row["posted_at"])
    expected = _date(row["expected_period"])
    if row["stage"] == "order_plan" and expected is None:
        # Order plans commonly report only the projected month.
        month = re.fullmatch(r"((?:19|20)\d{2})-?(0[1-9]|1[0-2])", row["expected_period"])
        if month:
            expected = date(int(month[1]), int(month[2]), 1)
    if posted and expected and posted.year == expected.year:
        return str(posted.year)
    return ""


def _status(raw: dict, row: dict, as_of: date) -> str:
    reported = _text(raw.get("status")).lower()
    if reported == "cancelled" or _text(raw.get("notice_kind")) in {"취소", "취소공고"}:
        return "cancelled"
    if not row["url"] or reported == "unknown" or not row["notice_no"]:
        return "unknown"
    if row["stage"] == "order_plan":
        return "planned"
    if row["stage"] == "prespec":
        return "prespec"
    deadline = _date(row["expected_period"])
    if reported == "closed" or (deadline and deadline < as_of):
        return "closed"
    # A date-only check cannot verify that a deadline later today remains open.
    if deadline is None or deadline <= as_of or not _date(row["posted_at"]):
        return "unknown"
    return "open"


def match_g2b(data: dict, agency: str, project: str, year: int, as_of: date) -> list[dict]:
    """Return latest matches on normalized institution, exact title and known year.

    Revisions are resolved before title matching because a correction can rename
    a notice. Dates in monitor rows without an explicit fiscal year provide a
    same-year inference only. Missing dates and cross-year records need evidence.
    """
    target_agency, target_project = _name(agency), _name(project)
    newest: dict[tuple, tuple] = {}
    if not target_agency or not target_project:
        return []

    for raw in _records(data):
        row = {field: _text(raw.get(field)) for field in FIELDS}
        stage = row["stage"]
        if stage not in STAGES or _name(row["agency"]) != target_agency or not row["title"]:
            continue
        posted = _date(row["posted_at"])
        if posted and posted > as_of:
            continue
        row["url"] = safe_g2b_url(row["url"])
        row["status"] = _status(raw, row, as_of)
        row["fiscal_year"] = _year(raw, row)
        row["year_inferred"] = not _text(raw.get("fiscal_year")) and not re.search(r"(?<!\d)(?:19|20)\d{2}\s*년", row["title"])
        key = (stage, row["notice_no"] or (_name(row["title"]), row["fiscal_year"]))
        revision = _date(raw.get("revised_at")) or posted or date.min
        if revision > as_of:
            continue
        seq = row["notice_seq"]
        rank = (int(seq) if len(seq) <= 5 and seq.isascii() and seq.isdecimal() else -1,
                revision, row["status"] == "cancelled", row["status"] == "closed",
                bool(row["url"]), bool(row["expected_period"]))
        if key not in newest or rank >= newest[key][0]:
            newest[key] = (rank, row)

    return sorted(
        (row for _, row in newest.values()
         if row["fiscal_year"] == str(year) and _name(row["title"]) == target_project),
        key=lambda row: (STAGES[row["stage"]], _date(row["posted_at"]) or date.min, row["notice_no"]),
        reverse=True,
    )
