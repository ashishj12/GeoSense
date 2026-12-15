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
    events = {}
    reported = {}
    locations = {}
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
        locations[e["evidence_id"]] = list(shape(f["geometry"]).centroid.coords[0])
        if attrs.get("reported_years") and attrs.get("event") == "removal_completed":
            reported[e["evidence_id"]] = attrs["reported_years"]
        events[e["evidence_id"]] = attrs.get("event")
        ev.append(e)
        ids.add(attrs["object_id"])
        states.append((e["capture_date"][:10], attrs["state"], e["evidence_id"]))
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
        return state, window
    window["observed_on"] = max(day for day, _, _ in states)
    window["object_id"] = next(iter(ids))
    window["location"] = locations[max(states)[2]]
    window["sources"] = [ref for _, _, ref in sorted(states)]
    if window["earliest"]:
        prior, current = window["evidence_ids"]
        completion = events[current] == "removal_completed"
        if current in reported:
            window["reported_years"] = reported[current]
        if events[prior] == "removal_in_progress":
            notes.append(
                "The earlier document describes partial demolition, not an intact barrier."
            )
        if state == "Present":
            window["event"] = "appearance"
        else:
            window["event"] = "removal" if completion else "disappearance"
    else:
        window["event"] = "presence" if state == "Present" else "absence"
        if window["observed_on"] < periods["after"]["start"]:
            notes.append("No follow-up observation of the object.")
            state = "Uncertain"
    return state, window


def resolve_barrier(state: str, window: dict, result: dict, evidence: list) -> str:
    """Reconcile assertions about one object. Edit dates never date works."""
    refs = {item["evidence_id"]: item for item in evidence}
    sources = list(window.get("sources", []))
    inventory = window.get("inventory", [])
    history = window.get("map_history", {})
    period = result["periods"]["after"]
    assertions = []
    if len(inventory) == 1 and not window.get("ambiguous"):
        row = inventory[0]
        label = (row.get("recorded_state") or "").casefold()
        status = {
            "en service": "Present",
            "existant": "Present",
            "détruit entièrement": "Absent",
            "démantelé": "Absent",
        }.get(label)
        if status:
            assertions.append((status, row["evidence_ids"][0]))
    if history.get("mapped_status") in ("Present", "Absent"):
        assertions.append((history["mapped_status"], history["latest_ref"]))
    current = [
        (status, ref)
        for status, ref in assertions
        if max(period["start"], window.get("observed_on", ""))
        <= refs[ref]["capture_date"][:10]
        <= period["end"]
    ]
    if not sources and not current:
        return "Uncertain"
    statuses = {status for status, _ in current}
    if state != "Uncertain":
        statuses.add(state)
    event = window.get("event", "unresolved")
    if len(statuses) > 1 or any(
        text in note
        for note in result["caveats"]
        for text in ("Conflicting", "Multiple", "repeated evidence")
    ):
        result["caveats"].append("Conflicting or ambiguous barrier records require review.")
        state, event = "Uncertain", "unresolved"
    elif not sources and len(current) == 2:
        state = current[0][0]
        event = "presence" if state == "Present" else "absence"
    result["values"]["physical_barrier"] = {
        "status": state,
        "event": event if state != "Uncertain" else "unresolved",
        "basis": "reviewed observations" if sources else "inventory and map comparison",
        "evidence_ids": sources + [ref for _, ref in current],
    }
    return state


def river_decision(state, window, result, hydro, sparse):
    if window.get("event") not in (None, "removal"):
        return "Uncertain"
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
    years = window.get("reported_years")
    if years and not (int(a["end"][:4]) < years[0] <= years[-1] < int(b["start"][:4])):
        return "Uncertain"
    if not (a["end"] < window["earliest"][:10] < window["latest"][:10] < b["start"]):
        return "Uncertain"
    if any(path.get(t) is None for t in ("before", "after")):
        return "Uncertain"
    if not all(k in result["values"] for k in ("water", "flood")):
        return "Uncertain"
    if any("Conflicting" in n or "below" in n or "incomplete" in n for n in result["caveats"]):
        return "Uncertain"
    return state
