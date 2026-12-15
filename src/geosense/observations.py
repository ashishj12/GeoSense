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
MAX_SLOPE = 0.15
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


def mosaic(provider, items, role, grid, names, *, earth_search=False):
    def fetch(item):
        try:
            if earth_search:
                return provider.terrain_tile(item, grid)
            return provider.scene(item, role, grid, names)
        except SOURCE_ERRORS as exc:
            logging.getLogger(__name__).warning(
                "%s raster unavailable (%s)", item["collection"], type(exc).__name__
            )
            return None

    # An area at a tile corner can require all four DEM windows. Bound their
    # combined latency to one batch, while keeping the catalogue's ranking.
    if role == "terrain" and len(items) > 1:
        with ThreadPoolExecutor(4) as pool:
            tiles = list(pool.map(fetch, items[:4]))
    else:
        tiles = map(fetch, items[:4])
    bands, evidence = {}, []
    for tile in tiles:
        if tile is None:
            continue
        scene, source = tile
        common = np.logical_and.reduce([np.isfinite(values) for values in scene.values()])
        if bands:
            common &= ~np.isfinite(bands[names[0]])
        if not (common & grid.mask).any():
            continue
        for name, values in scene.items():
            bands[name] = np.where(common, values, bands.get(name, np.nan))
        evidence.append(source)
        if np.isfinite(bands[names[0]][grid.mask]).mean() > 0.99:
            break
    if not evidence or np.isfinite(bands[names[0]][grid.mask]).mean() < COVER:
        return None
    return bands, evidence


def terrain(provider, grid):
    """Share the 30 m DEM between channel tracing and radar for this request only."""
    key = (grid.crs, grid.transform, grid.shape)
    with provider.terrain_lock:
        if key not in provider.terrain_cache:
            # One last primary-catalogue attempt after both mirrors fail.
            for attempt, alternate in enumerate((False, True, False)):
                if attempt == 2 and provider.remaining() < 35:
                    raise Missing("Missing terrain coverage")
                try:
                    items = provider.search(DEM, earth_search=alternate)
                    result = mosaic(
                        provider, items, "terrain", grid, ["data"], earth_search=alternate
                    )
                    if result:
                        provider.terrain_cache[key] = result
                        break
                except SOURCE_ERRORS as exc:
                    logging.getLogger(__name__).warning(
                        "Terrain unavailable (%s)", type(exc).__name__
                    )
            else:
                raise Missing("Missing terrain coverage")
        return provider.terrain_cache[key]


def radar(v, permanent, dem, res):
    db = 10 * np.log10(np.where(v > 0, v, np.nan))
    smoothed = ndimage.median_filter(np.nan_to_num(db, nan=100), size=3)
    slope = np.hypot(*np.gradient(dem, res))
    valid = (
        np.isfinite(db + permanent + slope)
        & (slope < MAX_SLOPE)
        & (smoothed < 100)
        & (permanent >= 0)
        & (permanent <= 100)
        & np.isfinite(dem)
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
        if source == DEM:
            layers, refs = terrain(provider, grid)
            return layers["data"], refs
        name = "occurrence"
        out = mosaic(provider, provider.search(source), "context", grid, [name])
        if not out:
            raise Missing("Missing " + source)
        return out[0][name], out[1]

    choices = windows(periods)
    if len(choices) >= 10:
        choices.sort(
            key=lambda w: abs(int(w[0]["start"][5:7]) - (7 if provider.point.y >= 0 else 1))
        )
    # Keep a small reserve for rainfall and response assembly on retries.
    best_pair = None
    best_count = 0
    extra_searches = 0
    for attempt, (first, last) in enumerate(choices):
        try:
            remaining = provider.remaining()
        except Missing:
            if best_pair:
                return grid, best_pair
            raise
        if best_pair:
            if extra_searches or (remaining is not None and remaining < 65):
                break
            extra_searches += 1
        if attempt and remaining is not None and remaining < 8:
            break
        try:
            with ThreadPoolExecutor(6) as pool:
                groups = list(pool.map(lambda w: provider.search(collection, w), [first, last]))
                if not all(groups):
                    continue
                if collection == S1:
                    # Rank tracks by shared date support, not the first item in a catalogue.
                    dates = []
                    for items in groups:
                        tracks = defaultdict(set)
                        for item in items:
                            track = orbit(item)
                            if None not in track:
                                tracks[track].add(item["properties"]["datetime"][:10])
                        dates.append(tracks)
                    candidates = dates[0].keys() & dates[1].keys()
                    if not candidates:
                        continue
                    common = max(
                        candidates,
                        key=lambda track: (min(len(side[track]) for side in dates), str(track)),
                    )
                    groups = [
                        [item for item in items if orbit(item) == common] for items in groups
                    ]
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
                count = min(map(len, pair))
                if count >= min(3, LIMIT):
                    return grid, pair
                if count > best_count:
                    best_count, best_pair = count, pair
        except SOURCE_ERRORS:
            if best_pair:
                return grid, best_pair
            raise
    if best_pair:
        return grid, best_pair
    raise InsufficientScenes(collection + " has too few usable matched scenes")
