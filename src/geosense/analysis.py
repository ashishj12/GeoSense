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
MIN_DENOMINATOR = 1e-6
INDEX_SHIFT = 0.05
RADAR_SHIFT_DB = 2


def nd(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return np.divide(
        a - b,
        a + b,
        out=np.full_like(a, np.nan, dtype=float),
        where=(a >= 0) & (b >= 0) & np.isfinite(a) & np.isfinite(b) & (a + b > MIN_DENOMINATOR),
    )


def median(seq):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(seq, axis=0)


def classify(indicator: str, bands: dict[str, np.ndarray], shift: int = 0) -> np.ndarray:
    """One period's index or binary mask. Burn uses NBR here and a paired dNBR below."""
    if indicator not in {
        "vegetation",
        "burn",
        "flood",
        "water",
        "built",
        "turbidity",
        "chlorophyll",
    }:
        raise ValueError("Unsupported indicator")
    if indicator == "vegetation":
        return nd(bands["nir"], bands["red"])
    if indicator == "burn":
        return nd(bands["nir"], bands["swir2"])
    if indicator == "flood":
        return np.where(
            np.isfinite(bands["db"]),
            (
                (bands["db"] < VV + shift * RADAR_SHIFT_DB) & ~bands["permanent"].astype(bool)
            ).astype(float),
            np.nan,
        )
    mndwi = nd(bands["green"], bands["swir1"])
    water = mndwi > WATER + shift * INDEX_SHIFT
    if indicator == "water":
        return np.where(np.isfinite(mndwi), water.astype(float), np.nan)
    if indicator == "built":
        ndbi = nd(bands["swir1"], bands["nir"])
        ndvi = nd(bands["nir"], bands["red"])
        return np.where(
            np.isfinite(mndwi + ndbi + ndvi),
            ((ndbi > BUILT + shift * INDEX_SHIFT) & ~water & (ndvi < GREEN)).astype(float),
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
    return {name: median([bands[name] for bands, _ in rows]) for name in rows[0][0]}


def measure(indicator, pair, grid, mask=None):
    """Estimate change and sensitivity on the intersection of valid study pixels."""
    mask = grid.mask if mask is None else mask & grid.mask
    area = indicator in ("water", "flood", "built", "burn")

    def layers(earlier, later, shift):
        baseline, follow_up = (
            classify(indicator, earlier, shift),
            classify(indicator, later, shift),
        )
        if indicator == "burn":
            # Self-reference has dNBR zero by definition, not a prior fire inventory.
            return baseline * 0, np.where(
                np.isfinite(baseline - follow_up),
                (baseline - follow_up > BURN + shift * INDEX_SHIFT).astype(float),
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
            if side:
                layer = layers(base, bands, 0)[1]
            elif indicator == "burn":
                # Vary the pre-fire NBR against the fixed later composite.
                layer = layers(bands, follow, 0)[1]
            else:
                layer = layers(bands, follow, 0)[0]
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
    # A date may cover the site but miss a small named zone entirely.
    supported = [
        [
            sources
            for bands, sources in rows
            if (valid & np.isfinite(next(iter(bands.values())))).any()
        ]
        for rows in pair
    ]
    evidence = [item for period in supported for sources in period for item in sources]
    counts = [len(period) for period in supported]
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
        "common_pixels": int(valid.sum()),
        "pixel_area_ha": grid.ha,
        "support_ha": float(valid.sum() * grid.ha),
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
                    for sources in rows
                    for e in sources
                    if e["role"] in ("before", "after")
                }
            )
            for rows in supported
        ],
    }
    return result, np.where(valid, baseline, np.nan), np.where(valid, follow_up, np.nan)
