"""Present measurements without rounding the underlying machine-readable result."""


def describe(result: dict, language: str) -> str:
    values = result["values"]
    periods = result["periods"]
    kind = result["analysis_type"]
    is_river = kind == "river_barrier_removal"
    notes = result["caveats"]
    spanish = language.startswith("es")
    lines = []
    if is_river:
        lines.append(
            ("Estado de la barrera" if spanish else "Barrier status")
            + " "
            + result["barrier_status"]
            + "."
        )
    if kind == "presence":
        lines.append("Object status " + values["presence"]["status"] + ".")
    for indicator, row in values.items():
        if "before" not in row:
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
            }[indicator]
            if spanish
            else indicator.capitalize()
        )
        lines.append(
            f"{label} {row['before']:.4g} → {row['after']:.4g} {row['unit']} (Δ {row['difference']:+.3g} ± {row['uncertainty']:.3g} {row['unit']}, {row['status']}). "
            + " / ".join(", ".join(group) for group in row["dates"])
            + "."
        )
    if is_river:
        for name in ("upstream", "downstream"):
            zone = result["upstream_downstream_measurements"].get(name, {})
            for metric in ("water", "flood"):
                if metric in zone:
                    value = zone[metric]
                    lines.append(
                        f"{name.capitalize()} {metric} {value['before']:.3g} → {value['after']:.3g} ha (± {value['uncertainty']:.3g} ha)."
                    )
    if not any("before" in row for row in values.values()):
        lines.append(
            "Evidencia insuficiente." if spanish else "Insufficient evidence for a measurement."
        )
    lines.append(
        " vs ".join(
            periods[t]["start"] + " – " + periods[t]["end"] for t in ("before", "after")
        )
        + "."
    )
    return " ".join(lines + list(dict.fromkeys(notes)))
