"""Closed analytical vocabulary for scope checks, independent of provider output."""

import calendar
import re
from datetime import date, timedelta

from .config import END, LAUNCH, START

CITIES = ("Bengaluru", "Gurugram", "Hyderabad", "Mumbai")
MONTHS = {
    name.lower(): i
    for names in (calendar.month_name, calendar.month_abbr)
    for i, name in enumerate(names)
    if i
}
MONTH = r"\b(?:" + "|".join(MONTHS) + r")\b"
VIEWS = ("overview", "comparison", "ranking", "weekly")
FIXED = "This published result has a fixed scope. Remove those filters or use Overview for exploratory counts and margins."


class RoutingError(ValueError):
    behavior = "clarify"


class Unsupported(RoutingError):
    behavior = "unsupported"


def dates(s):
    """Parse whole, bounded IST dates. Never infer a year outside the supplied calendar."""
    s = s.replace("since launch", "post-launch")
    before = (START, LAUNCH - timedelta(days=1))
    iso = re.findall(r"\b\d{4}-\d\d-\d\d\b", s)
    if re.search(
        r"\b(since|until|before|after|prior to|starting|ending|during the first|early|late|first half|second half)\b",
        s.replace("before launch", "").replace("after launch", ""),
    ) or re.search(r"\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b", s):
        raise RoutingError("Specify one complete date range in ISO format.")
    if iso:
        if len(iso) > 2 or re.search(MONTH, s):
            raise RoutingError("Give a single date range.")
        a, b = date.fromisoformat(iso[0]), date.fromisoformat(iso[-1])
    elif re.search(MONTH, s):
        if any(year != "2026" for year in re.findall(r"\b\d{4}\b", s)):
            raise Unsupported("Only the 2026 observation window is available.")
        s = re.sub(r"\b2026\b", "", s)
        s = re.sub(r"(\d+)(?:st|nd|rd|th)\b", r"\1", s)
        s = re.sub(r"(\d+)\s*(?:to|through|[-–])\s*(\d+)\s+(" + MONTH + r")", r"\1 \3 to \2 \3", s)
        matches = re.findall(r"(?:(\d{1,2})\s+)?(" + MONTH + r")(?:\s+(\d{1,2}))?", s)
        if len(matches) > 2:
            raise RoutingError("Give one complete date range.")
        days = []
        for left, month, right in matches:
            m = MONTHS[month]
            if left and right:
                raise RoutingError("Use ISO dates to disambiguate this range.")
            days.append((m, int(left or right or 0)))
        m, d = days[0]
        a = date(2026, m, d or 1)
        m, d = days[-1]
        b = date(2026, m, d or calendar.monthrange(2026, m)[1])
        if len(matches) == 1 and re.search(r"\d+\s*[-–]\s*\d+|\d+\s+to\s+\d+", s):
            raise RoutingError("Use ISO dates for this range.")
    elif m := re.search(r"\b(pre|post)[ -]?launch\s+w(?:eek)?\s*(\d+)\b", s):
        if not 1 <= int(m[2]) <= 8:
            raise Unsupported("There are eight weeks in each period.")
        a = (START if m[1] == "pre" else LAUNCH) + timedelta(weeks=int(m[2]) - 1)
        b = a + timedelta(days=6)
    elif re.search(r"\b(pre[ -]?launch|before launch)\b", s):
        return before
    elif "16 weeks" in s:
        return START, END
    elif re.search(
        r"\b(today|yesterday|tomorrow|last|next|past|quarter|week\s*\d|20\d\d|recent|weekends?|weekdays?|fortnight|month|ytd|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b|\d+/\d+",
        s,
    ):
        raise RoutingError("Specify exact start and end dates in YYYY-MM-DD.")
    else:
        return None
    if not START <= a <= b <= END:
        raise Unsupported("Observed purchases cover 3 August through 22 November 2026 only.")
    return a, b


def normalize(req):
    op = req["intent"]
    defaults = {}
    if op in VIEWS:
        defaults = dict(start=str(LAUNCH), end=str(END), group="All")
        if op != "ranking":
            defaults["city"] = "All cities"
        if op != "comparison":
            defaults["band"] = "All"
        if op == "ranking":
            defaults.update(direction="desc", k=len(CITIES))
    if op == "forecast":
        defaults["city"] = "All cities"
    return {**defaults, **req}


def conserve(request, text):
    req = dict(request)
    s = " ".join(text.casefold().split())
    op = req["intent"]

    def search(pattern):
        return re.search(pattern, s)

    if search(r"^(and|what about|how about|same|instead|that one)\b") or search(
        r"\bother (group|arm|city)\b"
    ):
        raise RoutingError("Questions are independent. Please restate the metric and filters.")
    if search(r"\b(store|shop)\s+\w+|\bs[a-z]{3}\d{2}\b"):
        raise Unsupported("Use Overview to inspect a particular store.")
    mentioned = [c for c in CITIES if c.lower() in s]
    # A place phrase outside the public vocabulary must never default to all cities.
    for place in re.findall(r"\b(?:in|for|at|from|within|across|near)\s+(?:the\s+)?([a-z]+)\b", s):
        known = (
            {c.lower() for c in CITIES}
            | set(MONTHS)
            | set(
                "all both any each every this night nights day daytime free control treatment users delivery orders week post pre question q official launch gross net aov contribution average on repeat city cities".split()
            )
        )
        if place not in known:
            raise Unsupported(
                "Use Bengaluru, Gurugram, Hyderabad or Mumbai and an observed period."
            )
    if search(r"\b(?:delhi|kolkata|pune|chennai|jaipur|london|boston)\b"):
        raise Unsupported("That location is outside the four supplied cities.")
    explicit = re.findall(r"\bq(?:uestion)?\s*#?(\d+)\b", s)
    if explicit and (op != "official" or explicit != [str(req.get("question"))]):
        raise RoutingError("Ask for one official question with its original population.")
    if op == "official" and not explicit:
        raise RoutingError("Give an explicit Q number to use a published result.")
    if op == "forecast" and search(r"\b(?:daily|weekly|next week|next month|tomorrow|week \d+)\b"):
        raise RoutingError(
            "The assistant shows the 28-night total. Use Forecast for the daily or weekly detail."
        )
    if op == "forecast" and search(r"\bday(?:time)?\b"):
        raise Unsupported("Only night deliveries were forecast.")
    if search(r"\b(forecast|predict\w*|projected|expected)\b") and op != "forecast":
        raise RoutingError("Specify the published night forecast and city.")
    if (
        search(r"\b(?:treatment|control)\b|\bfree[ _-]delivery (?:only|users|arm|group)\b")
        and op not in VIEWS
    ):
        raise RoutingError(FIXED)
    if op not in VIEWS:
        if search(
            r"\b(?:only|since|between|during|from|weekends?|weekdays?|month|last|past|quarter|tomorrow|previous)\b|\d+/\d+"
        ):
            raise RoutingError(FIXED)
        if (mentioned and op != "forecast") or search(
            MONTH
            + r"|\b(?:pre[ -]?launch|week\s*\d|20\d\d|last week|yesterday|today|before launch)\b"
        ):
            raise RoutingError(FIXED)
        if op == "official" and search(
            r"\b(?:night|day|daytime) (?:only|purchases only|orders only)\b"
        ):
            raise RoutingError(FIXED)
    if (
        len(mentioned) > 1
        or (mentioned and req.get("city") != mentioned[0])
        or (not mentioned and req.get("city", "All cities") != "All cities")
    ):
        raise RoutingError(
            "I could not preserve the city. Specify exactly one supported city or all cities."
        )
    if op not in VIEWS:
        return req
    try:
        period = dates(s)
    except RoutingError:
        raise
    except ValueError as exc:
        raise RoutingError("Invalid calendar date. Use two ISO dates.") from exc
    if period:
        for field, value in zip(("start", "end"), period, strict=True):
            if req.setdefault(field, str(value)) != str(value):
                raise RoutingError("The dates disagree. Specify both ISO dates.")
    elif ("start" in req or "end" in req) and (req.get("start"), req.get("end")) != (
        str(LAUNCH),
        str(END),
    ):
        raise RoutingError("Specify an explicit date range to use those dates.")
    if search(r"\b(gmv)\b") and not search(r"\b(gross|net)\b"):
        raise RoutingError("Gross GMV or net GMV after refunds?")
    if op == "weekly" and search(r"\b(gmv|aov|margin|contribution|rate|average)\b"):
        raise Unsupported("Weekly trends cover order counts only.")
    if op == "weekly" and not search(r"\b(weekly|per week|by week|week by week|each week)\b"):
        raise RoutingError("Specify a weekly order count for the weekly view.")
    if op != "weekly":
        measures = [
            (r"\bnet gmv\b", "net_gmv"),
            (r"\bgross gmv\b", "gross_gmv"),
            (r"average order value|\baov\b", "aov"),
            (r"on[ -]time", "on_time_pct"),
            (r"\brepeat\b", "repeat_pct"),
            (
                r"\b(contribution|margin)\b",
                "contribution_per_order" if "per order" in s else "contribution",
            ),
        ]
        requested = {v for pattern, v in measures if search(pattern)}
        if not requested and search(r"\b(orders|purchases|deliveries|volume|order count)\b"):
            requested = {"orders"}
        if requested != {req.get("metric")}:
            raise RoutingError(
                "Name one measure, such as orders, gross GMV or contribution per order."
            )
    groups = [
        g
        for pattern, g in [
            (r"\bcontrol\b", "control"),
            (r"\b(?:free[ _-]delivery|treatment)\b", "free_delivery"),
        ]
        if search(pattern)
    ]
    if groups != ([req["group"]] if req.get("group", "All") != "All" else []):
        raise RoutingError("Please specify one assignment group or all groups.")
    bands = [
        v
        for pattern, v in [(r"\bnight(?:time)?\b", "Night"), (r"\bday(?:time)?\b", "Day")]
        if search(pattern)
    ]
    if op == "comparison":
        if len(bands) == 1:
            raise RoutingError("Comparison requires both time bands.")
    elif bands != ([req["band"]] if req.get("band", "All") != "All" else []):
        raise RoutingError("Please clarify the time band or ask for a comparison.")
    rank = search(r"\b(worst|lowest|least|bottom|best|highest|most|top)\b")
    if rank and op != "ranking":
        raise RoutingError("Ask for a city ranking and a metric.")
    if op == "ranking":
        direction = "asc" if rank and rank[1] in ("worst", "lowest", "least", "bottom") else "desc"
        k = search(r"\b(?:top|bottom|best|worst)\s+(\d+)\b")
        limit = int(k[1]) if k else 1 if rank and rank[1] not in ("bottom", "top") else len(CITIES)
        for field, v in [("direction", direction), ("k", limit)]:
            if req.setdefault(field, v) != v:
                raise RoutingError("The requested ranking order or limit disagrees.")
    return req
