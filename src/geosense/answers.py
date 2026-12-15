"""Human-readable summaries of already computed measurements."""

# Canonical enum values remain unchanged in the JSON response.
TERMS = {
    "width": (
        "wetted width proxy",
        "ancho mojado estimado",
        "largeur en eau estimée",
        "geschätzte Wasserbreite",
    ),
    "presence": ("presence", "presencia", "présence", "vorhanden"),
    "absence": ("absence", "ausencia", "absence", "abwesend"),
    "appearance": ("appearance", "aparición", "apparition", "Auftreten"),
    "disappearance": ("disappearance", "desaparición", "disparition", "Verschwinden"),
    "unresolved": ("unresolved", "sin resolver", "indéterminé", "ungeklärt"),
    "water": ("Water", "Agua", "Eau", "Wasser"),
    "vegetation": ("Vegetation", "Vegetación", "Végétation", "Vegetation"),
    "built": (
        "Bare or built land",
        "Suelo desnudo o urbano",
        "Sol nu ou bâti",
        "Offener oder bebauter Boden",
    ),
    "burn": (
        "Burn candidates",
        "Posible incendio",
        "Brûlis possibles",
        "Mögliche Brandfläche",
    ),
    "flood": (
        "Flood proxy",
        "Posible inundación",
        "Inondation possible",
        "Mögliche Überflutung",
    ),
    "chlorophyll": (
        "Chlorophyll proxy",
        "Indicador de clorofila",
        "Indice de chlorophylle",
        "Chlorophyllindex",
    ),
    "turbidity": (
        "Turbidity proxy",
        "Indicador de turbidez",
        "Indice de turbidité",
        "Trübungsindex",
    ),
    "upstream": ("Upstream", "Aguas arriba", "Amont", "Oberstrom"),
    "downstream": ("Downstream", "Aguas abajo", "Aval", "Unterstrom"),
    "increase": ("increase", "aumento", "hausse", "Zunahme"),
    "decrease": ("decrease", "disminución", "baisse", "Abnahme"),
    "within sensitivity": (
        "within sensitivity",
        "cambio no concluyente",
        "variation non concluante",
        "keine eindeutige Änderung",
    ),
    "barrier": (
        "Barrier status",
        "Estado de la barrera",
        "État du barrage",
        "Zustand des Bauwerks",
    ),
    "object": ("Object status", "Estado del objeto", "État de l'objet", "Objektstatus"),
    "Present": ("Present", "Presente", "Présent", "Vorhanden"),
    "Absent": ("Absent", "Ausente", "Absent", "Nicht vorhanden"),
    "Uncertain": ("Uncertain", "Incierto", "Incertain", "Unklar"),
    "insufficient": (
        "Insufficient evidence for a measurement.",
        "Evidencia insuficiente.",
        "Données insuffisantes.",
        "Unzureichende Daten.",
    ),
    "removal": ("removal", "retirada", "suppression", "Rückbau"),
    "dates": ("Evidence dates", "Fechas de evidencia", "Dates des sources", "Belegdaten"),
    "physical": (
        "Physical evidence",
        "Evidencia física",
        "Constat physique",
        "Physischer Befund",
    ),
}


def describe(result: dict, language: str) -> str:
    values = result["values"]
    periods = result["periods"]
    kind = result["analysis_type"]
    is_river = kind == "river_barrier_removal"
    notes = result["caveats"]
    column = {"es": 1, "fr": 2, "de": 3}.get(language.split("-")[0], 0)

    def term(key):
        return TERMS[key][column] if key in TERMS else key

    lines = []
    if is_river:
        lines.append(f"{term('barrier')} {term(result['barrier_status'])}.")
        physical = values.get("physical_barrier")
        if physical:
            lines.append(
                f"{term('physical')} {term(physical['status'])} ({term(physical['event'])})."
            )
        window = result["removal_window"]
        if window.get("reported_years"):
            start, end = window["reported_years"]
            lines.append(f"Reported work period {start} to {end}.")
    elif kind == "presence":
        presence = values["presence"]
        lines.append(
            f"{term('object')} {term(presence['status'])} ({term(presence['event'])})."
        )
        window = presence["window"]
    else:
        window = {}
    if window.get("earliest"):
        lines.append(f"{term('dates')} {window['earliest']} / {window['latest']}.")
    for indicator, row in values.items():
        if "before" not in row:
            continue
        label = term(indicator)
        lines.append(
            f"{label} {row['before']:.4g} → {row['after']:.4g} {row['unit']} (Δ {row['difference']:+.3g} ± {row['uncertainty']:.3g} {row['unit']}, {term(row['status'])}). "
            + " / ".join(", ".join(group) for group in row["dates"])
            + "."
        )
    if is_river:
        for name in ("upstream", "downstream"):
            zone = result["upstream_downstream_measurements"].get(name, {})
            width = zone.get("inundation_width_m")
            if width:
                lines.append(
                    f"{term(name)} {term('width')} {width['before']:.3g} → {width['after']:.3g} m (± {width['uncertainty_m']:.3g} m)."
                )
            for metric in ("water", "flood"):
                if metric in zone:
                    value = zone[metric]
                    lines.append(
                        f"{term(name)} {term(metric)} {value['before']:.3g} → {value['after']:.3g} ha (± {value['uncertainty']:.3g} ha)."
                    )
        path = result["upstream_downstream_measurements"].get("water_path")
        if path:
            states = {True: "connected", False: "disconnected", None: "unresolved"}
            lines.append(
                f"Observed water path {states[path['before']]} before and {states[path['after']]} after."
            )
    if not any("before" in row for row in values.values()):
        lines.append(term("insufficient"))
    lines.append(
        " vs ".join(
            periods[t]["start"] + " – " + periods[t]["end"] for t in ("before", "after")
        )
        + "."
    )
    return " ".join(lines + list(dict.fromkeys(notes)))
