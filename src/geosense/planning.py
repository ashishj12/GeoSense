import re
from datetime import UTC, date, datetime, timedelta
from typing import NamedTuple

from .contracts import require


class AnalysisPlan(NamedTuple):
    kind: str
    indicators: list[str]
    periods: dict
    language: str


def period(interval):
    if isinstance(interval, int) or re.fullmatch(r"\d{4}", str(interval)):
        interval = [f"{interval}-01-01", f"{interval}-12-31"]
    if isinstance(interval, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", interval):
        interval = [interval, interval]
    if isinstance(interval, str):
        interval = re.split(r"\s*(?:/|\.\.| to |,)\s*", interval)
    if isinstance(interval, dict):
        interval = [interval["start"], interval["end"]]
    require(
        all(isinstance(d, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", d) for d in interval),
        "Use an ISO date range or a year",
    )
    require(
        len(interval) == 2
        and date.fromisoformat(interval[0]) <= date.fromisoformat(interval[1]),
        "Invalid date range",
    )
    return {"start": interval[0], "end": interval[1]}


INDICATOR_PATTERNS = {
    "water": r"\b(?:water|waterbodies|waterbody|lakes?|reservoirs?|mndwi|ponds?|shoreline|agua|eau|wasser|lagos?|lacs?)\b",
    "vegetation": "veget|végét|ndvi|forest|green|canopy|cropland|woodland|bosque|forêt|wald",
    "built": r"built|ndbi|bare|urban|bebau|construction|exposed soil|impervious",
    "burn": r"\b(?:burn\w*|(?:wild)?fires?|d?nbr|incendi\w*|brand\w*)\b",
    "turbidity": "turbi|ndti|trübung|muddiness|murky",
    "chlorophyll": "chlorophyll|chlorophylle|ndci|clorofil|algal",
    "flood": "flood|inund|inond|hochwasser|überschwemm",
}


def plan(request: dict, site: dict, today: date | None = None) -> AnalysisPlan:
    today = today or datetime.now(UTC).date()
    text = request["question"].lower()
    river = bool(
        re.search(
            r"\b(?:barriers?|weirs?|dams?|upstream|downstream|presas?|azud(?:es)?|barrages?|river connectivity|channel connectivity|fish passage|sluices?|seuils?|wehr|wehre|staudamm|aguas arriba|aguas abajo|amont|aval|flussaufwärts|flussabwärts|river removal|connected reach(?:es)?)\b",
            text,
        )
    )
    # Quality, depth and temperature questions do not request surface area.
    targets = request.get("indicators") or [
        re.sub(
            r"\bwater (?=quality|temperature|depth|purity|volume|level|pollution|ph\b|turbidity|chlorophyll|salinity)",
            "",
            text,
        )
    ]
    if "indicators" in request:
        require(bool(request["indicators"]), "Specify at least one indicator")
        for item in targets:
            require(
                item.lower() in INDICATOR_PATTERNS
                or any(
                    re.fullmatch(pattern, item.lower())
                    for pattern in INDICATOR_PATTERNS.values()
                ),
                "Unsupported indicator",
            )
    indicators = [
        name
        for name, pattern in INDICATOR_PATTERNS.items()
        if any(re.search(pattern, target.lower()) for target in targets)
    ]
    if not indicators and re.search(r"no (?:meaningful )?change|what (?:has )?changed", text):
        indicators = ["water", "vegetation", "built"]
    if river:
        indicators = list(dict.fromkeys(indicators + ["water", "flood"]))
    structure = re.search(
        r"\b(?:structures?|buildings?|bridges?|towers?|wind turbines?|piers?|puentes?|ponts?|brücke)\b",
        text,
    )
    generic_presence = not indicators and re.search(
        r"\b(?:still present|disappeared|appeared)\b", text
    )
    if river:
        kind = "river_barrier_removal"
    elif structure or generic_presence:
        kind = "presence"
    elif indicators:
        kind = "change"
    else:
        kind = "unsupported"
    inferred = "en"
    if re.search(r"agua|presa|azud|bosque|inund|español|spanish|puente|clorofil", text):
        inferred = "es"
    elif re.search(r"\beau\b|barrage|inond|végét|amont|aval|forêt", text):
        inferred = "fr"
    elif re.search(r"wasser|wehr|staudamm|wald|brücke", text):
        inferred = "de"
    language = request.get("language", inferred).lower()
    require(re.fullmatch("[a-z]{2,8}(-[a-z0-9]{1,8})*", language), "Invalid language tag")
    periods = comparison_periods(request, site, text, today)
    return AnalysisPlan(kind, indicators, periods, language)


def comparison_periods(request: dict, site: dict, text: str, today: date) -> dict:
    """Use explicit dates first, then the requested event or relative interval."""
    last = min(
        today.year - 1,
        int((site.get("available_period") or {}).get("end", str(today.year))[:4]),
    )
    years = [int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b(?!\s*(?:m|km)\b)", text)]
    dates = re.findall(r"\b\d{4}-\d\d-\d\d\b", text)
    event = request.get("event_date") or (dates[0] if len(dates) == 1 else None)
    relative = re.search(
        r"(?:last|past|previous|ultimos|últimos|derniers|letzten) (\d+) (?:years|años|ans|jahre[n]?)",
        text,
    )
    start = last - int(relative[1]) if relative else last - 1
    end = last
    if len(years) >= 2:
        start, end = years[0], years[-1]
    elif years:
        year = years[0]
        if re.search(r"\bbefore and after\b|\bprior to and following\b", text):
            start, end = year - 1, year + 1
        elif re.search(r"\b(?:before|prior to|antes de|avant|vor)\b", text):
            start, end = year - 2, year - 1
        elif re.search(r"\b(?:after|following|apres|après|nach)\b", text):
            start = year
        else:
            start = year - 1
    if not years and not relative and re.search(r"\b(?:last year|previous year)\b", text):
        start, end = last - 1, last
    if len(dates) == 4:
        start, end = dates[:2], dates[2:]
    elif len(dates) == 2:
        start, end = dates
    elif "period_after" in request and "period_before" not in request and not years:
        start = int(period(request["period_after"])["start"][:4]) - 1
    if event:
        year = date.fromisoformat(event[:10]).year
        start, end = year - 1, year + 1
    if (
        re.search(r"\b(latest|today|current|now|hoy|ahora|actuel|heute|jetzt)\b", text)
        and not event
        and not years
    ):
        end = [str(today - timedelta(days=45)), str(today)]
        start = [str(date.fromisoformat(pattern) - timedelta(days=365)) for pattern in end]
    periods = {
        "before": period(request.get("period_before", start)),
        "after": period(request.get("period_after", end)),
    }
    if event:
        periods["event_date"] = event
    return periods
