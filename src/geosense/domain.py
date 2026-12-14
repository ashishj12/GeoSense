import hashlib
import json
import os
import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import shapely as sh
from fastapi import HTTPException
from jsonschema import Draft202012Validator, FormatChecker
from pyproj import Transformer
from referencing import Registry, Resource
from shapely.geometry import mapping, shape


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


schemas = {
    key: read(f"schemas/{key}.schema.json")
    for key in ("question", "answer", "evidence", "site")
}
registry = Registry().with_resource(
    "evidence.schema.json", Resource.from_contents(schemas["evidence"])
)
validators = {
    k: Draft202012Validator(v, registry=registry, format_checker=FormatChecker())
    for k, v in schemas.items()
}
sites = {s["site_id"]: s for s in read("data/development_sites.json")}
for s in sites.values():
    validators["site"].validate(s)


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def require(ok, message="Invalid coordinates or geometry"):
    if not ok:
        raise HTTPException(422, message)


def angle(value, letters):
    m = re.fullmatch(
        r"""([+-]?\d+(?:\.\d+)?)\s*°?\s*(?:(\d{1,2})['′ ]+\s*(\d+(?:\.\d+)?)["″]?)?\s*([NSEW]?)""",
        value.strip(),
    )
    require(m)
    d, minutes, seconds, h = m.groups()
    require(
        h in letters
        and (not h or not d.startswith("-"))
        and float(minutes or 0) < 60
        and float(seconds or 0) < 60
    )
    return (-1 if h in ("W", "S") or d.startswith("-") else 1) * (
        abs(float(d)) + float(minutes or 0) / 60 + float(seconds or 0) / 3600
    )


def geometry(raw):
    if isinstance(raw, str):
        raw = raw.strip().upper()
        if re.match(r"^(POINT|POLYGON|MULTIPOLYGON)\s*\(", raw):
            require(raw.count("(") < 500)
            g = sh.from_wkt(raw)
        else:
            parts = (
                re.split(r",|(?<=[NS])\s+", raw) if "," not in raw else raw.split(",")
            )
            if len(parts) == 1:
                parts = raw.split()
            require(len(parts) == 2)
            g = sh.Point(angle(parts[1], "EW"), angle(parts[0], "NS"))
    elif isinstance(raw, list):
        require(len(raw) == 2 and all(type(v) in (int, float) for v in raw))
        g = sh.Point(*raw[::-1])
    else:
        require(isinstance(raw, dict))
        if raw.get("type") == "Feature":
            raw = raw["geometry"]
        t = raw["type"]
        require(t in ("Polygon", "MultiPolygon", "Point"))
        coords = raw["coordinates"]

        def coord(v):
            return (
                isinstance(v, (tuple, list))
                and len(v) == 2
                and all(type(n) in (int, float) for n in v)
            )

        if t == "Point":
            require(coord(coords))
        for poly in (
            [coords] if t == "Polygon" else coords if t == "MultiPolygon" else []
        ):
            for ring in poly:
                require(
                    len(ring) >= 4
                    and ring[0] == ring[-1]
                    and all(coord(v) for v in ring)
                )
        g = shape(raw)
    require(
        g.geom_type in ("Point", "Polygon", "MultiPolygon")
        and not g.is_empty
        and sh.get_num_coordinates(g) <= 3000
        and sh.get_coordinate_dimension(g) == 2
        and g.is_valid
    )
    x, y, X, Y = g.bounds
    require(
        -180 < x <= X < 180 and -80 <= y <= Y <= 84 and X - x < 1 and Y - y < 1,
        "Outside supported local UTM extent",
    )
    return g


def project(g, a, b):
    return sh.transform(
        g, Transformer.from_crs(a, b, always_xy=True).transform, interleaved=False
    )


def resolve(q, lookup):
    err = next(validators["question"].iter_errors(q), None)
    require(
        err is None,
        "Check "
        + (".".join(map(str, err.path)) or "request fields and location choice")
        if err
        else "",
    )
    require(len(q["question"].strip()) >= 5, "Question too short")
    sid = q.get("site_id")
    base = sites.get(sid) or (lookup(sid) if sid else {})
    if base is None:
        raise HTTPException(404, "Unknown site")
    g = geometry(q.get("location", base.get("location")))
    m = re.search(
        r"\b(?:radius(?: of)?|within|buffer)\s*(\d+(?:\.\d+)?)\s*(km|m)\b",
        q["question"].lower(),
    )
    if not m:
        m = re.search(
            r"\b(\d+(?:\.\d+)?)\s*(km|m)\s+(?:radius|buffer)\b", q["question"].lower()
        )
    r = q.get(
        "radius_m",
        float(m[1]) * (1000 if m[2] == "km" else 1)
        if m
        else base.get("default_radius_m", base.get("radius_m", 500)),
    )
    require(50 <= r <= 5000 and r == int(r), "Radius must be 50 to 5000 whole metres")
    c = g.centroid
    crs = (32600 if c.y >= 0 else 32700) + int((c.x + 180) // 6) + 1
    a = project(g, 4326, crs)
    if g.geom_type == "Point":
        a = a.buffer(r)
    require(
        0 < a.area <= float(os.getenv("MAX_AREA_KM2", "100")) * 1e6,
        "Invalid area or area exceeds limit",
    )

    def back(p):
        return mapping(project(p, crs, 4326))

    area = back(a) if g.geom_type == "Point" else mapping(g)
    west, _, east, _ = shape(back(a.buffer(250))).bounds
    require(
        -180 < west <= east < 180 and east - west < 2,
        "Buffered area crosses the antimeridian",
    )
    zones = []
    require(
        len(q.get("zones", base.get("zones", []))) <= 16, "Up to sixteen named zones"
    )
    for z in q.get("zones", base.get("zones", [])):
        require(isinstance(z.get("properties", {}), dict), "Invalid zone properties")
        name = z.get("name", z.get("properties", {}).get("name"))
        p = geometry(z["geometry"])
        require(
            isinstance(name, str)
            and name.strip()
            and p.area
            and a.buffer(0.01).covers(project(p, 4326, crs)),
            "Use named polygons inside the study area",
        )
        require(name not in [z["name"] for z in zones], "Duplicate zone name")
        zones.append({"name": name, "geometry": mapping(p)})
    return {
        "site_id": sid or digest([sh.normalize(g).wkt, int(r), zones])[:24],
        "location": mapping(g),
        "radius_m": int(r),
        "geometry": area,
        "ring": back(a.buffer(250).difference(a)),
        "zones": zones,
        "crs": crs,
        "available_period": base.get("available_period"),
    }


def period(x):
    if isinstance(x, int) or re.fullmatch(r"\d{4}", str(x)):
        x = [f"{x}-01-01", f"{x}-12-31"]
    if isinstance(x, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", x):
        x = [x, x]
    if isinstance(x, str):
        x = re.split(r"\s*(?:/|\.\.| to |,)\s*", x)
    if isinstance(x, dict):
        x = [x["start"], x["end"]]
    require(
        all(isinstance(d, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", d) for d in x),
        "Use an ISO date range or a year",
    )
    require(
        len(x) == 2 and date.fromisoformat(x[0]) <= date.fromisoformat(x[1]),
        "Invalid date range",
    )
    return {"start": x[0], "end": x[1]}


patterns = {
    "water": r"water|lake|reservoir|mndwi|agua",
    "vegetation": "veget|ndvi|forest|green",
    "built": r"built|ndbi|bare|urban",
    "burn": "burn|fire|nbr",
    "turbidity": "turbi|ndti",
    "chlorophyll": "chlor|ndci",
    "flood": "flood|inund",
}


def plan(q, site, today=None):
    today = today or datetime.now(UTC).date()
    text = q["question"].lower()
    river = bool(
        re.search(
            r"\b(?:barrier|weir|dam|upstream|downstream|presa|river removal|connected reach)\w*",
            text,
        )
    )
    targets = q.get("indicators") or [text]
    keys = [
        k for k, v in patterns.items() if any(re.search(v, t.lower()) for t in targets)
    ]
    if not keys and re.search(r"no (?:meaningful )?change|what (?:has )?changed", text):
        keys = ["water", "vegetation", "built"]
    if river:
        keys = list(dict.fromkeys(keys + ["water", "flood"]))
    structure = bool(re.search("structure|disappear|still present|appeared", text))
    kind = (
        "river_barrier_removal"
        if river
        else "presence"
        if structure
        else "change"
        if keys
        else "unsupported"
    )
    lang = q.get(
        "language", "es" if re.search("agua|spanish|español", text) else "en"
    ).lower()
    require(re.fullmatch("[a-z]{2,8}(-[a-z0-9]{1,8})*", lang), "Invalid language tag")
    last = min(
        today.year - 1,
        int((site.get("available_period") or {}).get("end", str(today.year))[:4]),
    )
    years = [int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b(?!\s*(?:m|km)\b)", text)]
    dates = re.findall(r"\b\d{4}-\d\d-\d\d\b", text)
    event = q.get("event_date") or (dates[0] if len(dates) == 1 else None)
    rel = re.search(r"last (\d+) years", text)
    start = last - int(rel[1]) if rel else last - 1
    end = last
    if len(years) >= 2:
        start, end = years[0], years[-1]
    elif years:
        start = years[0] if "after" in text else years[0] - 1
    if len(dates) == 4:
        start, end = dates[:2], dates[2:]
    elif len(dates) == 2:
        start, end = dates
    elif "period_after" in q and "period_before" not in q and not years:
        start = int(period(q["period_after"])["start"][:4]) - 1
    if event:
        year = date.fromisoformat(event[:10]).year
        start, end = year - 1, year + 1
    if re.search(r"\b(latest|today|current|now)\b", text) and not event:
        end = [str(today - timedelta(days=45)), str(today)]
        start = [str(date.fromisoformat(v) - timedelta(days=365)) for v in end]
    periods = {
        "before": period(q.get("period_before", start)),
        "after": period(q.get("period_after", end)),
    }
    if event:
        periods["event_date"] = event
    return kind, keys, periods, lang
