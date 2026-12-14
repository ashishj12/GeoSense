"""Match season and orbit, then combine adjacent tiles for each acquisition day."""

import logging
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import numpy as np
from scipy import ndimage

from .analysis import COVER
from .provider import DEM, GSW, S1, S2, SOURCE_ERRORS, Grid, Missing


class InsufficientScenes(Missing):
    """No usable pair after trying the matching seasonal windows."""


PERMANENT = 90
LIMIT = min(6, max(1, int(os.getenv("MAX_SCENES_PER_PERIOD", "3"))))
BANDS = {
    "water": ("green", "swir1"),
    "vegetation": ("nir", "red"),
    "built": ("green", "swir1", "nir", "red"),
    "burn": ("nir", "swir2"),
    "turbidity": ("green", "swir1", "red"),
    "chlorophyll": ("green", "swir1", "red_edge", "red"),
}


def windows(periods):
    # Find a common calendar month, preferring the latest complete overlap.
    def months(period):
        day = date.fromisoformat(period["end"])
        start = date.fromisoformat(period["start"])
        out = {}
        for _ in range(13):
            if day < start:
                break
            first = day.replace(day=1)
            out.setdefault(day.month, {"start": str(max(first, start)), "end": str(day)})
            day = first - timedelta(days=1)
        return out

    a, b = map(months, [periods["before"], periods["after"]])
    common = [m for m in b if m in a]
    if not common:
        raise Missing("Periods have no matching calendar month")
    return [(a[m], b[m]) for m in common]


def mosaic(provider, items, role, grid, names):
    bands, evidence = {}, []
    for item in items[:4]:
        try:
            scene, e = provider.scene(item, role, grid, names)
            common = np.logical_and.reduce([np.isfinite(v) for v in scene.values()])
            if not (common & grid.mask).any():
                continue
            for n, v in scene.items():
                bands[n] = np.where(common, v, bands.get(n, np.nan))
            evidence.append(e)
            if np.isfinite(bands[names[0]][grid.mask]).mean() > 0.99:
                break
        except SOURCE_ERRORS as exc:
            logging.getLogger(__name__).warning(
                "%s raster unavailable (%s)", item["collection"], type(exc).__name__
            )
    if not evidence or np.isfinite(bands[names[0]][grid.mask]).mean() < COVER:
        return None
    return bands, evidence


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


def observations(provider, site, periods, indicators, collection):
    grid = Grid(site, 20 if collection == S2 else 30)
    names = (
        ["vv"]
        if collection == S1
        else sorted(
            {
                band
                for indicator in indicators
                if indicator != "chlorophyll" or collection == S2
                for band in BANDS[indicator]
            }
        )
    )
    if not names:
        raise Missing("Red edge unavailable")

    def orbit(item):
        props = item["properties"]
        return (
            props.get("sat:relative_orbit"),
            props.get("sat:orbit_state"),
            props.get("sar:instrument_mode"),
        )

    def load(source):
        name = "occurrence" if source == GSW else "data"
        out = mosaic(provider, provider.search(source), "context", grid, [name])
        if not out:
            raise Missing("Missing " + source)
        return out[0][name], out[1]

    choices = windows(periods)
    if len(choices) >= 10:
        choices.sort(
            key=lambda w: abs(int(w[0]["start"][5:7]) - (7 if provider.point.y >= 0 else 1))
        )
    for first, last in choices[:3]:
        provider.remaining()
        with ThreadPoolExecutor(6) as pool:
            groups = list(pool.map(lambda w: provider.search(collection, w), [first, last]))
            if not all(groups):
                continue
            if collection == S1:
                matches = {orbit(item) for item in groups[1]}
                common = next(
                    (
                        orbit(item)
                        for item in groups[0]
                        if None not in orbit(item) and orbit(item) in matches
                    ),
                    None,
                )
                if not common:
                    continue
                groups = [[item for item in items if orbit(item) == common] for items in groups]
                (occurrence, occurrence_sources), (dem, terrain_sources) = pool.map(
                    load, [GSW, DEM]
                )
            jobs = []
            for items, role in zip(groups, ["before", "after"]):
                days = defaultdict(list)
                for item in items:
                    days[item["properties"]["datetime"][:10]].append(item)
                jobs.append(
                    [
                        pool.submit(mosaic, provider, items, role, grid, names)
                        for items in list(days.values())[: LIMIT + 1]
                    ]
                )
            pair = []
            for batch in jobs:
                rows = []
                for job in batch:
                    out = job.result()
                    if out:
                        bands, evidence = out
                        if collection == S1:
                            bands = radar(bands["vv"], occurrence, dem, 30)
                            if np.isfinite(bands["db"][grid.mask]).mean() < COVER:
                                continue
                            evidence = evidence + occurrence_sources + terrain_sources
                        rows.append((bands, evidence))
                    if len(rows) >= LIMIT:
                        break
                pair.append(rows)
            if all(pair):
                return grid, pair
    raise InsufficientScenes(collection + " has too few usable matched scenes")
