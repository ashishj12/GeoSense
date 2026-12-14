"""Calculate change only on pixels supported in both periods."""

import warnings

import numpy as np
from scipy import ndimage

from .provider import Missing

COVER = 0.70
WATER = 0
BUILT = 0
GREEN = 0.3
BURN = 0.1
VV = -17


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


def classify(indicator, bands, shift=0):
    if indicator == "vegetation":
        return nd(bands["nir"], bands["red"])
    if indicator == "burn":
        return nd(bands["nir"], bands["swir2"])
    if indicator == "flood":
        return np.where(
            np.isfinite(bands["db"]),
            ((bands["db"] < VV + shift * 2) & ~bands["permanent"].astype(bool)).astype(float),
            np.nan,
        )
    mndwi = nd(bands["green"], bands["swir1"])
    water = mndwi > WATER + shift * 0.05
    if indicator == "water":
        return np.where(np.isfinite(mndwi), water.astype(float), np.nan)
    if indicator == "built":
        ndbi = nd(bands["swir1"], bands["nir"])
        ndvi = nd(bands["nir"], bands["red"])
        return np.where(
            np.isfinite(mndwi + ndbi + ndvi),
            ((ndbi > BUILT + shift * 0.05) & ~water & (ndvi < GREEN)).astype(float),
            np.nan,
        )
    return np.where(
        water,
        nd(bands["red"], bands["green"])
        if indicator == "turbidity"
        else nd(bands["red_edge"], bands["red"]),
        np.nan,
    )


def composite(rows):
    return {n: median([b[n] for b, _ in rows]) for n in rows[0][0]}


def measure(indicator, pair, grid, mask=None):
    mask = grid.mask if mask is None else mask & grid.mask
    area = indicator in ("water", "flood", "built", "burn")

    def layers(b, a, shift):
        baseline, follow_up = classify(indicator, b, shift), classify(indicator, a, shift)
        if indicator == "burn":
            # Self-reference has dNBR zero by definition, not a prior fire inventory.
            return baseline * 0, np.where(
                np.isfinite(baseline - follow_up),
                (baseline - follow_up > BURN + shift * 0.05).astype(float),
                np.nan,
            )
        return baseline, follow_up

    base, follow = map(composite, pair)
    baseline, follow_up = layers(base, follow, 0)
    valid = mask & np.isfinite(baseline + follow_up)
    if not valid.any() or (
        indicator not in ("chlorophyll", "turbidity") and valid.sum() < mask.sum() * COVER
    ):
        raise Missing(f"{indicator} lacks common valid pixels")

    def value(a):
        pixels = a[valid]
        return float(np.sum(pixels) * grid.ha if area else np.mean(pixels))

    before, after = value(baseline), value(follow_up)
    difference = after - before
    sensitivity = []
    for shift in [-1, 1]:
        a, b = layers(base, follow, shift)
        if np.isfinite((a + b)[valid]).all():
            sensitivity.append(abs(value(b) - value(a) - difference))
    spread = []
    for side, rows in enumerate(pair):
        samples = []
        for bands, _ in rows:
            layer = layers(base, bands, 0)[1] if side else layers(bands, follow, 0)[0]
            pixels = layer[valid]
            if np.isfinite(pixels).mean() >= COVER:
                samples.append(
                    float(np.nanmean(pixels)) * (len(pixels) * grid.ha if area else 1)
                )
        if len(samples) > 1:
            spread.append(float(np.ptp(np.percentile(samples, [25, 75]))))
    edge = (
        sum(
            np.count_nonzero(ndimage.binary_dilation((a == 1) & valid) & valid & (a == 0))
            for a in (baseline, follow_up)
        )
        * 0.5
        * grid.ha
        if area
        else 0
    )
    error = max(
        [
            edge,
            sum(spread),
            *sensitivity,
            grid.ha if area else float(np.std((follow_up - baseline)[valid])),
        ]
    )
    evidence = [e for rows in pair for _, sources in rows for e in sources]
    counts = [len(rows) for rows in pair]
    result = {
        "before": before,
        "after": after,
        "difference": difference,
        "percent_change": 100 * difference / abs(before) if abs(before) > 1e-9 else None,
        "unit": "ha" if area else "index",
        "uncertainty": error,
        "method": "max of IQR sum, sensitivity and spatial variation",
        "scene_count": counts,
        "coverage": float(valid.sum() / mask.sum()),
        "status": "within sensitivity"
        if abs(difference) <= error
        else "increase"
        if difference > 0
        else "decrease",
        "evidence_ids": list(dict.fromkeys(e["evidence_id"] for e in evidence)),
        "dates": [
            sorted(
                {
                    e["capture_date"][:10]
                    for _, sources in rows
                    for e in sources
                    if e["role"] in ("before", "after")
                }
            )
            for rows in pair
        ],
    }
    return result, np.where(valid, baseline, np.nan), np.where(valid, follow_up, np.nan)
