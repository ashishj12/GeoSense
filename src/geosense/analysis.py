import logging
import os
import warnings
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import numpy as np
from scipy import ndimage

from .provider import DEM, GSW, S1, S2, SOURCE_ERRORS, Grid, Missing

COVER = 0.70
WATER = 0
BUILT = 0
GREEN = 0.3
BURN = 0.1
VV = -17
PERMANENT = 90
LIMIT = min(6, max(1, int(os.getenv("MAX_SCENES_PER_PERIOD", "3"))))
BANDS = {
    "water": "gs",
    "vegetation": "nr",
    "built": "gsnr",
    "burn": "nb",
    "turbidity": "gsr",
    "chlorophyll": "gser",
}


def nd(a, b):
    return np.divide(
        a - b,
        a + b,
        out=np.full_like(a, np.nan, dtype=float),
        where=np.abs(a + b) > 1e-6,
    )


def median(seq):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(seq, axis=0)


def classify(k, b, shift=0):
    if k == "vegetation":
        return nd(b["n"], b["r"])
    if k == "burn":
        return nd(b["n"], b["b"])
    if k == "flood":
        return np.where(
            np.isfinite(b["db"]),
            ((b["db"] < VV + shift * 2) & ~b["permanent"].astype(bool)).astype(float),
            np.nan,
        )
    m = nd(b["g"], b["s"])
    w = m > WATER + shift * 0.05
    if k == "water":
        return np.where(np.isfinite(m), w.astype(float), np.nan)
    if k == "built":
        n = nd(b["s"], b["n"])
        v = nd(b["n"], b["r"])
        return np.where(
            np.isfinite(m + n + v),
            ((n > BUILT + shift * 0.05) & ~w & (v < GREEN)).astype(float),
            np.nan,
        )
    return np.where(
        w, nd(b["r"], b["g"]) if k == "turbidity" else nd(b["e"], b["r"]), np.nan
    )


def composite(rows):
    return {n: median([b[n] for b, _ in rows]) for n in rows[0][0]}


def measure(k, pair, g, mask=None):
    mask = g.mask if mask is None else mask & g.mask
    area = k in ("water", "flood", "built", "burn")

    def layers(b, a, s):
        x, y = classify(k, b, s), classify(k, a, s)
        if k == "burn":
            # Self-reference has dNBR zero by definition, not a prior fire inventory.
            return x * 0, np.where(
                np.isfinite(x - y), (x - y > BURN + s * 0.05).astype(float), np.nan
            )
        return x, y

    base, follow = map(composite, pair)
    x, y = layers(base, follow, 0)
    valid = mask & np.isfinite(x + y)
    if not valid.any() or (
        k not in ("chlorophyll", "turbidity") and valid.sum() < mask.sum() * COVER
    ):
        raise Missing(f"{k} lacks common valid pixels")

    def value(a):
        z = a[valid]
        return float(np.sum(z) * g.ha if area else np.mean(z))

    before, after = value(x), value(y)
    diff = after - before
    sensitivity = []
    for s in [-1, 1]:
        a, b = layers(base, follow, s)
        if np.isfinite((a + b)[valid]).all():
            sensitivity.append(abs(value(b) - value(a) - diff))
    spread = []
    for side, rows in enumerate(pair):
        samples = []
        for bands, _ in rows:
            layer = layers(base, bands, 0)[1] if side else layers(bands, follow, 0)[0]
            z = layer[valid]
            if np.isfinite(z).mean() >= COVER:
                samples.append(float(np.nanmean(z)) * (len(z) * g.ha if area else 1))
        if len(samples) > 1:
            spread.append(float(np.ptp(np.percentile(samples, [25, 75]))))
    edge = (
        sum(
            np.count_nonzero(
                ndimage.binary_dilation((a == 1) & valid) & valid & (a == 0)
            )
            for a in (x, y)
        )
        * 0.5
        * g.ha
        if area
        else 0
    )
    error = max(
        [
            edge,
            sum(spread),
            *sensitivity,
            g.ha if area else float(np.std((y - x)[valid])),
        ]
    )
    evidence = [e for rows in pair for _, ev in rows for e in ev]
    counts = [len(rows) for rows in pair]
    result = {
        "before": before,
        "after": after,
        "difference": diff,
        "percent_change": 100 * diff / abs(before) if abs(before) > 1e-9 else None,
        "unit": "ha" if area else "index",
        "uncertainty": error,
        "method": "max of IQR sum, sensitivity and spatial variation",
        "scene_count": counts,
        "coverage": float(valid.sum() / mask.sum()),
        "status": "within sensitivity"
        if abs(diff) <= error
        else "increase"
        if diff > 0
        else "decrease",
        "evidence_ids": list(dict.fromkeys(e["evidence_id"] for e in evidence)),
        "dates": [
            sorted(
                {
                    e["capture_date"][:10]
                    for _, ev in rows
                    for e in ev
                    if e["role"] in ("before", "after")
                }
            )
            for rows in pair
        ],
    }
    return result, np.where(valid, x, np.nan), np.where(valid, y, np.nan)


def windows(periods):
    # Find a common calendar month, preferring the latest complete overlap.
    def months(p):
        d = date.fromisoformat(p["end"])
        start = date.fromisoformat(p["start"])
        out = {}
        for _ in range(13):
            if d < start:
                break
            first = d.replace(day=1)
            out.setdefault(d.month, {"start": str(max(first, start)), "end": str(d)})
            d = first - timedelta(days=1)
        return out

    a, b = map(months, [periods["before"], periods["after"]])
    common = [m for m in b if m in a]
    if not common:
        raise Missing("Periods have no matching calendar month")
    return [(a[m], b[m]) for m in common]


def mosaic(p, fs, role, g, names):
    bands, ev = {}, []
    for f in fs[:4]:
        try:
            scene, e = p.scene(f, role, g, names)
            common = np.logical_and.reduce([np.isfinite(v) for v in scene.values()])
            if not (common & g.mask).any():
                continue
            for n, v in scene.items():
                bands[n] = np.where(common, v, bands.get(n, np.nan))
            ev.append(e)
            if np.isfinite(bands[names[0]][g.mask]).mean() > 0.99:
                break
        except SOURCE_ERRORS as exc:
            logging.getLogger(__name__).warning(
                "%s raster unavailable (%s)", f["collection"], type(exc).__name__
            )
    if not ev or np.isfinite(bands[names[0]][g.mask]).mean() < COVER:
        return None
    return bands, ev


def radar(v, permanent, dem, res):
    db = 10 * np.log10(np.where(v > 0, v, np.nan))
    smoothed = ndimage.median_filter(np.nan_to_num(db, nan=100), size=3)
    slope = np.hypot(*np.gradient(dem, res))
    valid = (
        np.isfinite(db + permanent + slope)
        & (slope < 0.15)
        & (smoothed < 100)
        & (permanent <= 100)
    )
    return {
        "db": np.where(valid, smoothed, np.nan),
        "permanent": (permanent >= PERMANENT).astype(float),
    }


def observations(p, site, periods, keys, c):
    g = Grid(site, 20 if c == S2 else 30)
    names = (
        ["vv"]
        if c == S1
        else sorted(
            set("".join(BANDS[k] for k in keys if k != "chlorophyll" or c == S2))
        )
    )
    if not names:
        raise Missing("Red edge unavailable")

    def orbit(f):
        props = f["properties"]
        return (
            props.get("sat:relative_orbit"),
            props.get("sat:orbit_state"),
            props.get("sar:instrument_mode"),
        )

    def load(src):
        name = "occurrence" if src == GSW else "data"
        out = mosaic(p, p.search(src), "context", g, [name])
        if not out:
            raise Missing("Missing " + src)
        return out[0][name], out[1]

    choices = windows(periods)
    if len(choices) >= 10:
        choices.sort(
            key=lambda w: abs(int(w[0]["start"][5:7]) - (7 if p.point.y >= 0 else 1))
        )
    for first, last in choices[:3]:
        p.remaining()
        with ThreadPoolExecutor(6) as pool:
            groups = list(pool.map(lambda w: p.search(c, w), [first, last]))
            if not all(groups):
                continue
            if c == S1:
                matches = {orbit(f) for f in groups[1]}
                common = next(
                    (
                        orbit(f)
                        for f in groups[0]
                        if None not in orbit(f) and orbit(f) in matches
                    ),
                    None,
                )
                if not common:
                    continue
                groups = [[f for f in fs if orbit(f) == common] for fs in groups]
                (perm, pe), (dem, de) = pool.map(load, [GSW, DEM])
            jobs = []
            for fs, role in zip(groups, ["before", "after"]):
                days = defaultdict(list)
                for f in fs:
                    days[f["properties"]["datetime"][:10]].append(f)
                jobs.append(
                    [
                        pool.submit(mosaic, p, items, role, g, names)
                        for items in list(days.values())[: LIMIT + 1]
                    ]
                )
            pair = []
            for batch in jobs:
                rows = []
                for job in batch:
                    out = job.result()
                    if out:
                        bands, ev = out
                        if c == S1:
                            bands = radar(bands["vv"], perm, dem, 30)
                            if np.isfinite(bands["db"][g.mask]).mean() < COVER:
                                continue
                            ev = ev + pe + de
                        rows.append((bands, ev))
                    if len(rows) >= LIMIT:
                        break
                pair.append(rows)
            if all(pair):
                return g, pair
    raise Missing(c + " has too few usable matched scenes")
