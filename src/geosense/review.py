"""Optional independently reviewed feature observations, keyed spatially."""

from pathlib import Path

from shapely.geometry import shape

from .contracts import read, validators
from .geometry import project
from .river import transition

INVENTORY = Path("data/reviewed_observations.geojson")


def lookup(site, kind, periods, ev, notes):
    unknown = {
        "earliest": None,
        "latest": None,
        "reason": "No independent observations bracketing a transition",
    }
    if not INVENTORY.exists():
        return "Uncertain", unknown
    ids = set()
    states = []
    center = project(shape(site["location"]).centroid, 4326, site["crs"])
    for f in read(INVENTORY)["features"]:
        attrs = f["properties"]
        if attrs["category"] != kind:
            continue
        if project(shape(f["geometry"]), 4326, site["crs"]).distance(center) > min(
            50, site["radius_m"]
        ):
            continue
        e = attrs["evidence"]
        validators["evidence"].validate(e)
        if not periods["before"]["start"] <= e["capture_date"][:10] <= periods["after"]["end"]:
            continue
        if attrs["state"] not in ("Present", "Absent") or attrs.get("reviewed") is not True:
            continue
        ev.append(e)
        ids.add(attrs["object_id"])
        states.append((e["capture_date"], attrs["state"], e["evidence_id"]))
    if len(ids) > 1:
        notes.append("Multiple reviewed objects match the location.")
        return "Uncertain", unknown
    if not states:
        return "Uncertain", unknown
    if len({item[2] for item in states}) != len(states):
        notes.append("Conflicting or repeated evidence identifiers.")
        return "Uncertain", unknown
    state, window = transition(states)
    if state == "Uncertain":
        notes.append("Conflicting sources for object state.")
    if not window["earliest"]:
        notes.append("No bracketed change in reviewed observations.")
    return state, window


def river_decision(state, window, result, hydro, sparse):
    reaches = result["upstream_downstream_measurements"]
    path = reaches.get("water_path", {})
    if not all(
        result.get("connected_reaches", {}).get(side)
        and all(reaches.get(side, {}).get(metric) for metric in ("water", "flood"))
        for side in ("upstream", "downstream")
    ):
        return "Uncertain"
    a, b = result["periods"]["before"], result["periods"]["after"]
    if not window.get("earliest") or state not in ("Present", "Absent") or sparse or not hydro:
        return "Uncertain"
    if not (a["end"] <= window["earliest"][:10] < window["latest"][:10] <= b["start"]):
        return "Uncertain"
    if any(path.get(t) is None for t in ("before", "after")):
        return "Uncertain"
    if not all(k in result["values"] for k in ("water", "flood")):
        return "Uncertain"
    if any("Conflicting" in n or "below" in n or "incomplete" in n for n in result["caveats"]):
        return "Uncertain"
    return state
