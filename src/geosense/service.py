import logging
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from . import review, river
from .analysis import measure, observations
from .artifacts import write
from .provider import LS, S1, S2, SOURCE_ERRORS, Missing, Provider


def reason(exc):
    logging.getLogger(__name__).warning(
        "Provider or computation failed (%s)", type(exc).__name__
    )
    return (
        str(exc)
        if isinstance(exc, Missing)
        else "Source unavailable or data could not be processed"
    )


def analyse(site, kind, keys, periods, lang, text, root, provider=Provider):
    p = provider(site)
    values, notes, ev = {}, [], []
    result = {
        "geometry": site["geometry"],
        "analysis_type": kind,
        "periods": periods,
        "values": values,
        "units": {},
        "uncertainty": {},
        "caveats": notes,
    }
    isriver = kind == "river_barrier_removal"
    small = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(?:m|metres?|meters?)\s*(?:wide|long|structure|dam|weir|barrier)",
        text.lower(),
    )
    undersized = bool(small and float(small[1]) < 20)
    state = "Uncertain"
    window = {
        "earliest": None,
        "latest": None,
        "reason": "No independent observations bracketing a transition",
    }
    if isriver or kind == "presence":
        try:
            state, window = review.lookup(site, kind, periods, ev, notes)
        except SOURCE_ERRORS:
            notes.append("Reviewed source unavailable or invalid.")
    if isriver:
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
            "status": state
            if not undersized and window.get("earliest")
            else "Uncertain",
            "window": window,
            "evidence_ids": [e["evidence_id"] for e in ev],
        }
        if not ev:
            notes.append(
                "No independent object observations to confirm presence or timing."
            )
    if kind == "unsupported":
        notes.append(
            "Unsupported analysis. Ask about water, vegetation, flooding, fire, built area or a river barrier."
        )
    if undersized:
        notes.append("Object smaller than the optical analysis grid.")
    if isriver or re.search("caus|due to|impact|effect", text, re.IGNORECASE):
        notes.append("Temporal association cannot establish causation.")
    if lang.split("-")[0] not in ("en", "es"):
        notes.append("Language unavailable. English fallback.")
    now = str(datetime.now(UTC).date())
    bad = (
        periods["before"]["end"] >= periods["after"]["start"]
        or periods["after"]["start"] > now
    )
    if bad:
        notes.append("Periods overlap, are reversed or too little time has elapsed.")
    if periods["before"]["end"] < "1984-03-01":
        notes.append("Baseline predates supported optical sensors.")
        bad = True
    reaches = {}
    if not bad and not undersized:
        with ThreadPoolExecutor(3) as pool:
            if isriver:
                ctx = pool.submit(river.context, p, site, result, notes, ev)
            optical = [k for k in keys if k != "flood"]
            jobs = {}
            if optical:
                src = LS if periods["before"]["end"] < "2015-06-23" else S2
                jobs[src] = pool.submit(observations, p, site, periods, optical, src)
            if "flood" in keys:
                jobs[S1] = pool.submit(observations, p, site, periods, ["flood"], S1)
            if isriver:
                try:
                    reaches = ctx.result()
                except SOURCE_ERRORS as exc:
                    notes.append("River connectivity unresolved. " + reason(exc))
            for source, job in jobs.items():
                try:
                    g, pair = job.result()
                except SOURCE_ERRORS as exc:
                    notes.append(source + " — " + reason(exc))
                    if (
                        source != S2
                        or not isinstance(exc, Missing)
                        or "too few" not in str(exc)
                    ):
                        continue
                    try:
                        source = LS
                        g, pair = observations(p, site, periods, optical, LS)
                    except SOURCE_ERRORS as err:
                        notes.append("Landsat — " + reason(err))
                        continue
                for k in ["flood"] if source == S1 else optical:
                    if k == "chlorophyll" and source == LS:
                        notes.append("NDCI requires red edge.")
                        continue
                    try:
                        row, x, y = measure(k, pair, g)
                        ev.extend(e for rows in pair for _, refs in rows for e in refs)
                        values[k] = row
                        result["units"][k] = row["unit"]
                        result["uncertainty"][k] = row["uncertainty"]
                        if k == "flood":
                            notes.append(
                                "Radar inundation proxy. Terrain, buildings and vegetation may confound detection."
                            )
                            if isriver:
                                result["flood_comparison"] = row
                        if k == "built":
                            notes.append(
                                "Bare or built-up proxy does not confirm construction."
                            )
                        if k == "burn":
                            notes.append(
                                "Burn candidates relative to self-reference. Other disturbances can reduce NBR."
                            )
                        if k in ("turbidity", "chlorophyll"):
                            notes.append(
                                "Water-only index, uncalibrated for concentration."
                            )
                        if site["zones"]:
                            from shapely.geometry import shape

                            from .geometry import project

                            row["zones"] = {}
                            for zone in site["zones"]:
                                mask = g.inside(
                                    project(shape(zone["geometry"]), 4326, g.crs)
                                )
                                try:
                                    row["zones"][zone["name"]] = measure(
                                        k, pair, g, mask
                                    )[0]
                                except Missing:
                                    notes.append(f"Named zone incomplete for {k}.")
                        row["artifacts"] = write(root, g, k, row, x, y)
                        if reaches and k in ("water", "flood"):
                            river.zonal(result, reaches, k, g, pair)
                    except SOURCE_ERRORS as exc:
                        notes.append(f"{k} incomplete. " + reason(exc))
    rows = [v for v in values.values() if "before" in v]
    hydro = True
    for k in ["water", "flood"]:
        if k not in values:
            continue
        row = values[k]
        try:
            rain = [p.rainfall(days[len(days) // 2]) for days in row["dates"]]
            a, b = [item["mm"] for item in rain]
            match = abs(a - b) <= max(5, 0.25 * max(a, b))
            row["rainfall_context"] = {"antecedent": rain, "matched": match}
            if not match:
                hydro = False
                notes.append(k + " antecedent rainfall differs between periods.")
        except SOURCE_ERRORS:
            hydro = False
            notes.append(
                "Antecedent rainfall unavailable. Hydrological comparability unknown."
            )
    sparse = any(min(r["scene_count"]) < 3 for r in rows)
    if sparse:
        notes.append("Fewer than three usable dates in a period.")
    if not rows and keys:
        notes.append("Insufficient comparable observations.")
    if isriver:
        result["barrier_status"] = review.river_decision(
            state, window, result, hydro, sparse
        )
        if result["barrier_status"] == "Uncertain":
            notes.append(
                "Physical removal, connected flow or impact cannot be confirmed."
            )
    low = (
        not rows
        or sparse
        or not hydro
        or (isriver and result["barrier_status"] == "Uncertain")
        or kind == "presence"
        or len(rows) < len(keys)
        or undersized
    )
    high = all(
        r["coverage"] >= 0.9 and abs(r["difference"]) > 2 * r["uncertainty"]
        for r in rows
    )
    result.update(
        confidence="low" if low else "high" if high else "medium",
        needs_review=low or any("incomplete" in n for n in notes),
        evidence=list({e["evidence_id"]: e for e in ev}.values()),
    )
    es = lang.startswith("es")
    lines = []
    if isriver:
        lines.append(
            ("Estado de la barrera" if es else "Barrier status")
            + " "
            + result["barrier_status"]
            + "."
        )
    if kind == "presence":
        lines.append("Object status " + values["presence"]["status"] + ".")
    for k, r in values.items():
        if "before" not in r:
            continue
        label = (
            {
                "water": "Agua",
                "vegetation": "Vegetación",
                "built": "Suelo desnudo o urbano",
                "burn": "Incendio",
                "flood": "Inundación",
                "chlorophyll": "Clorofila",
                "turbidity": "Turbidez",
            }[k]
            if es
            else k.capitalize()
        )
        lines.append(
            f"{label} {r['before']:.4g} → {r['after']:.4g} {r['unit']} (Δ {r['difference']:+.3g} ± {r['uncertainty']:.3g} {r['unit']}, {r['status']}). "
            + " / ".join(", ".join(group) for group in r["dates"])
            + "."
        )
    if isriver:
        for name in ("upstream", "downstream"):
            zone = result["upstream_downstream_measurements"].get(name, {})
            for metric in ("water", "flood"):
                if metric in zone:
                    value = zone[metric]
                    lines.append(
                        f"{name.capitalize()} {metric} {value['before']:.3g} → {value['after']:.3g} ha (± {value['uncertainty']:.3g} ha)."
                    )
    if not rows:
        lines.append(
            "Evidencia insuficiente."
            if es
            else "Insufficient evidence for a measurement."
        )
    lines.append(
        " vs ".join(
            periods[t]["start"] + " – " + periods[t]["end"] for t in ("before", "after")
        )
        + "."
    )
    result["answer"] = " ".join(lines + list(dict.fromkeys(notes)))
    return result
