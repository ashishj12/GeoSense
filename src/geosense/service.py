import logging
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode

from shapely.geometry import shape

from . import review, river
from .analysis import measure, median
from .answers import describe
from .artifacts import write
from .geometry import project
from .observations import InsufficientScenes, observations
from .planning import AnalysisPlan
from .provider import LS, RAIN, S1, S2, SOURCE_ERRORS, Missing, Provider
from .provider import evidence as make_evidence


def reason(exc):
    logging.getLogger(__name__).warning(
        "Provider or computation failed (%s)", type(exc).__name__
    )
    return (
        str(exc)
        if isinstance(exc, Missing)
        else "Source unavailable or data could not be processed"
    )


def prepare_result(site, plan, question, evidence):
    kind, _, periods, language = plan
    values, notes = {}, []
    result = {
        "geometry": site["geometry"],
        "analysis_type": kind,
        "periods": periods,
        "values": values,
        "units": {},
        "uncertainty": {},
        "caveats": notes,
    }
    is_river = kind == "river_barrier_removal"
    small = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(?:m|metres?|meters?)\s*(?:wide|long|structure|dam|weir|barrier)",
        question.lower(),
    )
    resolution = 30 if periods["before"]["end"] < "2015-06-23" else 20
    undersized = bool(small and float(small[1]) < resolution)
    state = "Uncertain"
    window = {
        "earliest": None,
        "latest": None,
        "reason": "No independent observations bracketing a transition",
    }
    if is_river or kind == "presence":
        try:
            state, window = review.lookup(site, kind, periods, evidence, notes)
        except SOURCE_ERRORS:
            notes.append("Reviewed source unavailable or invalid.")
    if is_river:
        result.update(
            barrier_status="Uncertain",
            removal_window=window,
            connected_reaches={},
            upstream_downstream_measurements={},
            flood_comparison={},
        )
        if not window.get("earliest"):
            notes.append(
                "Removal timing and impact unresolved. Periods are baseline and follow-up only."
            )
    if kind == "presence":
        values["presence"] = {
            "status": state if not undersized else "Uncertain",
            "event": window.get("event", "unresolved")
            if state != "Uncertain" and not undersized
            else "unresolved",
            "window": window,
            "evidence_ids": [e["evidence_id"] for e in evidence],
        }
        if not evidence:
            notes.append("No independent object observations to confirm presence or timing.")
    if kind == "unsupported":
        notes.append(
            "Unsupported analysis. Ask about water, vegetation, flooding, fire, built area or a river barrier."
        )
    if re.search(
        r"\b(?:flood risk|forecast|predict|discharge|water level|water depth)\b",
        question,
        re.IGNORECASE,
    ):
        notes.append(
            "Satellite area or width cannot establish discharge, depth or future risk."
        )
    if undersized:
        notes.append("Object smaller than the optical analysis grid.")
    if is_river or re.search("caus|due to|impact|effect", question, re.IGNORECASE):
        notes.append("Temporal association cannot establish causation.")
    if language.split("-")[0] not in ("en", "es", "fr", "de"):
        notes.append("Language unavailable. English fallback.")
    now = str(datetime.now(UTC).date())
    invalid_periods = (
        periods["before"]["end"] >= periods["after"]["start"] or periods["after"]["start"] > now
    )
    if invalid_periods:
        notes.append("Periods overlap, are reversed or too little time has elapsed.")
    if periods["before"]["end"] < "1984-03-01":
        notes.append("Baseline predates supported optical sensors.")
        invalid_periods = True

    if invalid_periods and is_river:
        window.clear()
        window.update(earliest=None, latest=None, reason="Invalid comparison periods")
    if invalid_periods and kind == "presence":
        values["presence"].update(status="Uncertain", event="unresolved")
    return result, state, window, not invalid_periods and not undersized


def compare_rainfall(provider, result, evidence):
    """Use the middle observation date of each period for antecedent rain."""
    values, notes = result["values"], result["caveats"]
    comparable = True
    for indicator in ["water", "flood"]:
        if indicator not in values:
            continue
        row = values[indicator]
        try:
            rain = [provider.rainfall(days[len(days) // 2]) for days in row["dates"]]
            for summary in rain:
                ref = make_evidence(
                    "Open-Meteo",
                    "ERA5",
                    RAIN + "?" + urlencode(summary["request"]),
                    summary["dates"][-1],
                    ["precipitation_sum"],
                    "antecedent rainfall, last day of seven",
                    "CC BY 4.0",
                    "Open-Meteo / Copernicus Climate Change Service",
                )
                evidence.append(ref)
                summary["evidence_ids"] = [ref["evidence_id"]]
            baseline_mm, follow_up_mm = [item["mm"] for item in rain]
            match = abs(baseline_mm - follow_up_mm) <= max(
                5, 0.25 * max(baseline_mm, follow_up_mm)
            )
            row["rainfall_context"] = {"antecedent": rain, "matched": match}
            if not match:
                comparable = False
                notes.append(indicator + " antecedent rainfall differs between periods.")
        except SOURCE_ERRORS:
            comparable = False
            notes.append("Antecedent rainfall unavailable. Hydrological comparability unknown.")

    return comparable


def assess(result, plan, state, window, evidence, comparable):
    notes, values = result["caveats"], result["values"]
    kind, indicators = plan.kind, plan.indicators
    is_river = kind == "river_barrier_removal"
    rows = [row for row in values.values() if "before" in row]
    zones = [zone for row in rows for zone in row.get("zones", {}).values()]
    for side in ("upstream", "downstream"):
        reach = result.get("upstream_downstream_measurements", {}).get(side, {})
        zones.extend(value for value in reach.values() if "scene_count" in value)
    sparse = any(min(row["scene_count"]) < 3 for row in rows + zones)
    if sparse:
        notes.append("Fewer than three usable dates in a period.")
    if not rows and indicators:
        notes.append("Insufficient comparable observations.")
    limited_support = any(row.get("common_pixels", 9) < 9 for row in rows + zones)
    if limited_support:
        notes.append("Fewer than nine common pixels support at least one measurement.")
    if any(row["coverage"] < 0.01 for row in rows):
        notes.append("Less than 1% of the study area supports this comparison.")
    if is_river:
        result["barrier_status"] = review.river_decision(
            state, window, result, comparable, sparse or limited_support
        )
        if result["barrier_status"] == "Uncertain":
            notes.append(
                "The combined assessment of timing, connectivity and impact is inconclusive."
            )
    low = (
        not rows
        or sparse
        or limited_support
        or not comparable
        or (is_river and result["barrier_status"] == "Uncertain")
        or kind == "presence"
        or len(rows) < len(indicators)
        or any("incomplete" in note.lower() for note in notes)
        or any(row["coverage"] < 0.01 for row in rows)
    )
    high = all(
        r["coverage"] >= 0.9 and abs(r["difference"]) > 2 * r["uncertainty"] for r in rows
    )
    result.update(
        confidence="low" if low else "high" if high else "medium",
        needs_review=low or any("incomplete" in n for n in notes),
        evidence=list({e["evidence_id"]: e for e in evidence}.values()),
    )


def fetch_pair(provider, site, periods, indicators, source):
    try:
        grid, pair = observations(provider, site, periods, indicators, source)
        return source, grid, pair, None
    except InsufficientScenes as exc:
        if source != S2:
            raise
        grid, pair = observations(provider, site, periods, indicators, LS)
        return LS, grid, pair, str(exc)


def zones(site, indicator, pair, grid, notes):
    measurements = {}
    for zone in site["zones"]:
        mask = grid.inside(project(shape(zone["geometry"]), 4326, grid.crs))
        try:
            measurements[zone["name"]] = measure(indicator, pair, grid, mask)[0]
        except Missing:
            notes.append(f"Named zone incomplete for {indicator}.")
    return measurements


CAUTIONS = {
    "flood": "Radar inundation proxy. Terrain, buildings and vegetation may confound detection.",
    "built": "Bare or built-up proxy does not confirm construction.",
    "burn": "Burn candidates relative to self-reference. Other disturbances can reduce NBR.",
    "turbidity": "Water-only index, uncalibrated for concentration.",
    "chlorophyll": "Water-only index, uncalibrated for concentration.",
}


def record_measurement(result, site, indicator, grid, pair, reaches, root):
    notes = result["caveats"]
    row, before, after = measure(indicator, pair, grid)
    if site["zones"]:
        row["zones"] = zones(site, indicator, pair, grid, notes)
    # Use a measured band shared by both periods. No extra imagery requests.
    if indicator == "flood":
        band, label, low, high = "db", "VV backscatter (dB)", -30, 0
    elif indicator in ("vegetation", "burn"):
        band, label, low, high = "nir", "Near-infrared reflectance", 0, 0.6
    else:
        band, label, low, high = "green", "Green reflectance", 0, 0.3
    images = [median([bands[band] for bands, _ in rows]) for rows in pair]
    row["artifacts"] = write(
        root, grid, indicator, row, before, after, signal=(label, low, high, images)
    )
    result["values"][indicator] = row
    result["units"][indicator] = row["unit"]
    result["uncertainty"][indicator] = row["uncertainty"]
    if indicator in CAUTIONS:
        notes.append(CAUTIONS[indicator])
    if indicator == "flood" and "flood_comparison" in result:
        result["flood_comparison"] = row
    if reaches and indicator in ("water", "flood"):
        river.zonal(result, reaches, indicator, grid, pair)


def sensor_groups(plan):
    optical = [name for name in plan.indicators if name != "flood"]
    if optical:
        source = LS if plan.periods["before"]["end"] < "2015-06-23" else S2
        yield source, optical
    if "flood" in plan.indicators:
        yield S1, ["flood"]


def collect(provider, site, plan, result, evidence, root):
    notes = result["caveats"]
    reaches = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {
            source: (
                indicators,
                pool.submit(fetch_pair, provider, site, plan.periods, indicators, source),
            )
            for source, indicators in sensor_groups(plan)
        }
        # Only this thread writes the result. The sensor workers return independent grids.
        if plan.kind == "river_barrier_removal":
            try:
                reaches = river.context(provider, site, result, notes, evidence)
            except SOURCE_ERRORS as exc:
                notes.append("River connectivity unresolved. " + reason(exc))
        for requested, (indicators, job) in jobs.items():
            try:
                source, grid, pair, fallback = job.result()
            except SOURCE_ERRORS as exc:
                notes.append(requested + " - " + reason(exc))
                continue
            if source == LS:
                notes.append(
                    "Landsat instruments and spectral responses may differ across periods."
                )
            if fallback:
                notes.append(fallback + ". Using Landsat.")
            for indicator in indicators:
                if indicator == "chlorophyll" and source == LS:
                    notes.append("NDCI requires red edge.")
                    continue
                try:
                    record_measurement(result, site, indicator, grid, pair, reaches, root)
                except SOURCE_ERRORS as exc:
                    notes.append(f"{indicator} incomplete. " + reason(exc))
            if any(name in result["values"] for name in indicators):
                evidence.extend(ref for rows in pair for _, refs in rows for ref in refs)


def analyse(site: dict, plan: AnalysisPlan, question: str, root: Path) -> dict:
    provider = Provider(site)
    evidence = []
    result, state, window, can_measure = prepare_result(site, plan, question, evidence)
    if can_measure:
        collect(provider, site, plan, result, evidence, root)
        if plan.kind == "river_barrier_removal":
            state = review.resolve_barrier(state, window, result, evidence)
    if result.get("connected_reaches"):
        zones = result["upstream_downstream_measurements"]
        if any(
            not {"water", "flood"}.issubset(zones.get(side, {}))
            for side in ("upstream", "downstream")
        ):
            result["caveats"].append("Reach comparisons incomplete for water or flood.")
        if any(zones.get("water_path", {}).get(side) is None for side in ("before", "after")):
            result["caveats"].append("Water path incomplete at channel endpoints.")
    comparable = compare_rainfall(provider, result, evidence)
    assess(result, plan, state, window, evidence, comparable)
    result["answer"] = describe(result, plan.language)
    return result
