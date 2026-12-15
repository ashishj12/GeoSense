import itertools
import os
from datetime import datetime

import networkx as nx
import numpy as np
from scipy.ndimage import label
from shapely.geometry import LineString, Point, mapping
from shapely.ops import linemerge, substring, unary_union

from .analysis import measure
from .contracts import validators
from .geometry import project
from .observations import terrain
from .provider import OSM, SOURCE_ERRORS, Grid, Missing, evidence


def record(element, role):
    return evidence(
        "OpenStreetMap",
        "OSM history" if os.getenv("ENABLE_OVERPASS") == "1" else "Esri OSM Waterways Europe",
        str(element["id"]),
        element["timestamp"],
        ["waterway"],
        role,
        "ODbL-1.0",
        "© OpenStreetMap contributors",
    )


def transition(records, resolved=True):
    # Only positive mapped states and explicit lifecycle tags are observations.
    known = {}
    for time, state, ref in sorted(records):
        if time in known and known[time][0] != state:
            return "Uncertain", {
                "earliest": None,
                "latest": None,
                "reason": "Conflicting sources",
            }
        known[time] = state, ref
    unknown = {"earliest": None, "latest": None, "reason": "No supported transition"}
    if not resolved or not known:
        return "Uncertain", unknown
    times = sorted(known)
    last = known[times[-1]][0]
    for i in range(len(times) - 1, 0, -1):
        t, u = times[i - 1 : i + 1]
        if known[t][0] != last:
            return last, {
                "earliest": t,
                "latest": u,
                "evidence_ids": [known[t][1], known[u][1]],
            }
    return last, unknown


def trace(lines, point, height, limit):
    """Split the nearest unambiguous edge and walk the directed channel both ways."""
    # Split at real intersections and join degree-two seams before measuring
    # relief. A long channel may be mapped as many short, nearly flat ways.
    network = unary_union(lines)
    if network.is_empty:
        raise Missing("No mapped channel inside the analysis area")
    merged = network if network.geom_type == "LineString" else linemerge(network)
    lines = list(getattr(merged, "geoms", [merged]))
    graph = nx.DiGraph()
    unresolved = []
    for line in lines:
        coords = list(line.coords)
        a, b = height(coords[0]), height(coords[-1])
        if not np.isfinite(a + b) or abs(a - b) < 2:
            unresolved.append(line)
            continue
        if a < b:
            coords.reverse()
        for x, y in itertools.pairwise(coords):
            graph.add_edge(x, y)
    edges = sorted((LineString([x, y]).distance(point), x, y) for x, y in graph.edges)
    if not edges or edges[0][0] > 50:
        raise Missing("No terrain-supported channel within 50 m")
    if any(line.distance(point) <= edges[0][0] + 5 for line in unresolved):
        raise Missing("Nearest channel has flat or missing terrain")
    _, a, b = edges[0]
    if any(d < edges[0][0] + 5 and not {a, b}.intersection((x, y)) for d, x, y in edges[1:]):
        raise Missing("Ambiguous barrier snap")
    if not nx.is_directed_acyclic_graph(
        graph.subgraph(nx.node_connected_component(graph.to_undirected(), a))
    ):
        raise Missing("Cyclic river topology")
    seg = LineString([a, b])
    snap = seg.interpolate(seg.project(point)).coords[0]

    def walk(node, up):
        path = [snap, node] if snap != node else [snap]
        distance = Point(snap).distance(Point(node))
        while distance < limit:
            uncertain_branch = any(line.distance(Point(node)) < 0.01 for line in unresolved)
            if uncertain_branch or graph.in_degree(node) > 1 or graph.out_degree(node) > 1:
                # Stop at the first junction. Do not choose a tributary or include its water.
                if distance < 60:
                    raise Missing("Ambiguous confluence")
                break
            neighbours = list(graph.predecessors(node) if up else graph.successors(node))
            if not neighbours:
                break
            distance += Point(node).distance(Point(neighbours[0]))
            node = neighbours[0]
            path.append(node)
        if len(path) < 2 or distance < 60:
            raise Missing("Reach too short")
        return substring(LineString(path), 0, limit)

    return {"upstream": walk(a, True), "downstream": walk(b, False)}


def waterways(provider, query):
    if os.getenv("ENABLE_OVERPASS") == "1":
        return provider.get(OSM, {"data": query})["elements"]
    response = provider.get(
        "https://services-eu1.arcgis.com/zci5bUiJ8olAal7N/arcgis/rest/services/OpenStreetMap_Waterways_for_Europe/FeatureServer/0/query",
        {
            "geometry": ",".join(map(str, provider.bounds)),
            "geometryType": "esriGeometryEnvelope",
            "inSR": 4326,
            "outSR": 4326,
            "outFields": "osm_id,osm_id2,osm_version,osm_timestamp,waterway",
            "f": "geojson",
            "resultRecordCount": 250,
        },
    )
    if response.get("exceededTransferLimit"):
        raise Missing("Waterway result truncated")
    elements = []
    for feature in response["features"]:
        attr = feature["properties"]
        if attr["waterway"] not in ("dam", "weir", "river", "stream"):
            continue
        if not (attr.get("osm_id2") or attr.get("osm_id")):
            continue
        # Some records contain a calendar date and local time with no offset.
        # Preserve only the supplied day. Never assign a guessed timezone.
        timestamp = attr["osm_timestamp"]
        if isinstance(timestamp, str) and not validators["evidence"].format_checker.conforms(
            timestamp, "date-time"
        ):
            try:
                timestamp = datetime.strptime(timestamp, "%b %d %Y %I:%M%p").date().isoformat()
            except ValueError:
                continue
        geom = feature["geometry"]
        for line in (
            [geom["coordinates"]] if geom["type"] == "LineString" else geom["coordinates"]
        ):
            elements.append(
                {
                    "type": "way",
                    "id": int(attr.get("osm_id2") or attr["osm_id"]),
                    "version": attr["osm_version"],
                    "timestamp": timestamp,
                    "tags": {"waterway": attr["waterway"]},
                    "geometry": [{"lon": x, "lat": y} for x, y in line],
                }
            )
    return elements


def inventory(provider, site, result, references):
    from defusedxml.ElementTree import fromstring

    data = provider.get(
        "https://services.sandre.eaufrance.fr/geo/obs",
        {
            "service": "WFS",
            "version": "1.0.0",
            "request": "GetFeature",
            "typeName": "sa:ObstEcoul_all",
            "maxFeatures": 60,
            "srsName": "EPSG:4326",
            "bbox": ",".join(map(str, provider.bounds)) + ",EPSG:4326",
        },
        xml=True,
    )
    root = fromstring(data)
    if not root.tag.endswith("FeatureCollection"):
        raise Missing("Inventory unavailable")
    hits = []
    for feature in root.findall(".//{*}ObstEcoul_all"):
        coords = feature.findtext(".//{*}Point/{*}coordinates")
        point = Point(*map(float, coords.split(",")))
        if project(point, 4326, site["crs"]).distance(
            project(provider.point, 4326, site["crs"])
        ) > min(site["radius_m"], 150):
            continue
        item = feature.findtext("{*}CdObstEcoul")
        state = feature.findtext("{*}LbEtOuvrage")
        ref = evidence(
            "Sandre",
            "ROE",
            item,
            feature.findtext("{*}DateMAJObstEcoul"),
            ["LbEtOuvrage"],
            "inventory update",
            "Licence Ouverte 2.0",
            "OFB / Sandre, Référentiel des obstacles à l’écoulement",
        )
        references.append(ref)
        hits.append((point, {"recorded_state": state, "evidence_ids": [ref["evidence_id"]]}))
    if hits:
        result["removal_window"]["inventory"] = [row for _, row in hits]
    return [point for point, _ in hits]


def dam_candidates(provider, site):
    """GDW dates have year precision. Retain IDs without inventing capture days."""
    layer = "https://services8.arcgis.com/oTalEaSXAuyNT7xf/ArcGIS/rest/services/GDW_v1_epsilon_gdb/FeatureServer/0"
    response = provider.get(
        layer + "/query",
        {
            "geometry": ",".join(map(str, provider.bounds)),
            "geometryType": "esriGeometryEnvelope",
            "inSR": 4326,
            "outSR": 4326,
            "outFields": "GDW_ID,DAM_NAME,YEAR_DAM,REM_YEAR",
            "f": "geojson",
            "resultRecordCount": 60,
        },
    )
    if response.get("exceededTransferLimit") or len(response["features"]) >= 60:
        raise Missing("Dam inventory truncated")
    center = project(provider.point, 4326, site["crs"])
    for feature in response["features"]:
        point = Point(feature["geometry"]["coordinates"][:2])
        if project(point, 4326, site["crs"]).distance(center) <= min(site["radius_m"], 150):
            yield (
                point,
                dict(
                    feature["properties"],
                    source=layer,
                    attribution="Global Dam Watch via ArcGIS africa_admin",
                ),
            )


def context(provider, site, result, notes, references):
    try:
        hits = inventory(provider, site, result, references)
        if hits:
            notes.append("Inventory update dates do not date physical removal.")
    except SOURCE_ERRORS:
        notes.append("National inventory unavailable.")
        hits = []
    try:
        candidates = list(dam_candidates(provider, site))
        if candidates:
            result["removal_window"]["dam_candidates"] = [row for _, row in candidates]
            notes.append("Global Dam Watch inventory years alone cannot confirm removal.")
            hits.extend(point for point, _ in candidates)
    except SOURCE_ERRORS:
        notes.append("Global dam inventory unavailable.")
    x, y = provider.point.coords[0]
    radius = site["radius_m"]
    query = f'[out:json][timeout:12];nwr(around:{radius},{y},{x})[~"^(removed:|demolished:)?waterway$"~"^(river|stream|dam|weir)$"];out meta geom;'
    elements = waterways(provider, query)
    lines = []
    barriers = []
    crs = site["crs"]
    center = project(provider.point, 4326, crs)
    for element in elements:
        if element["type"] == "relation":
            continue
        if not element.get("timestamp") or not any(
            validators["evidence"].format_checker.conforms(element["timestamp"], fmt)
            for fmt in ("date", "date-time")
        ):
            if "Non-ISO waterway timestamps excluded." not in notes:
                notes.append("Non-ISO waterway timestamps excluded.")
            continue
        g = (
            Point(element["lon"], element["lat"])
            if element["type"] == "node"
            else LineString([(n["lon"], n["lat"]) for n in element["geometry"]])
        )
        g = project(g, 4326, crs)
        if element["tags"].get("waterway") in ("river", "stream"):
            if g.geom_type == "LineString":
                lines.append(g)
                references.append(record(element, "hydrography"))
        elif g.distance(center) < min(radius, 150):
            barriers.append((g, element))
    target = center
    anchor = result["removal_window"].get("location")
    if anchor:
        target = project(Point(anchor), 4326, crs)
    if len(hits) > 1:
        result["removal_window"]["ambiguous"] = True
        raise Missing("Multiple inventory matches")
    if hits:
        candidate = project(hits[0], 4326, crs)
        if anchor and target.distance(candidate) > 50:
            raise Missing("Conflicting reviewed and inventory locations")
        if not anchor:
            target = candidate
    if len(barriers) > 1:
        result["removal_window"]["ambiguous"] = True
        raise Missing("Multiple plausible barriers")
    if barriers:
        g, element = barriers[0]
        if (hits or anchor) and target.distance(g) > 50:
            raise Missing("Conflicting map and inventory locations")
        if not anchor:
            target = g.centroid
        mapped = record(element, "barrier candidate")
        references.append(mapped)
        result["removal_window"]["mapped_candidate"] = {
            "type": element["type"],
            "tags": {
                key: val
                for key, val in element["tags"].items()
                if key in ("waterway", "removed:waterway", "demolished:waterway")
            },
            "distance_m": g.distance(center),
            "evidence_ids": [mapped["evidence_id"]],
        }
        if g.length < 40:
            notes.append("Barrier size unknown or below two optical pixels.")
        try:
            if os.getenv("ENABLE_OVERPASS") != "1":
                raise Missing("Historical access disabled")
            history = []
            for period in ("before", "after"):
                day = result["periods"][period]["end"]
                query = f"""[out:json][timeout:10][date:"{day}T00:00:00Z"];{element["type"]}({int(element["id"])});out meta;"""
                history.extend(provider.get(OSM, {"data": query})["elements"])
            records = []
            for version in history:
                tags = version.get("tags", {})
                for tag, state in [
                    ("waterway", "Present"),
                    ("removed:waterway", "Absent"),
                    ("demolished:waterway", "Absent"),
                ]:
                    if tags.get(tag) in ("dam", "weir"):
                        e = record(version, "map history")
                        references.append(e)
                        records.append((version["timestamp"], state, e["evidence_id"]))
            status, window = transition(records)
            result["removal_window"]["map_history"] = {
                "mapped_status": status,
                "latest_ref": max(records)[2] if records else None,
                "edit_window": window,
            }
            notes.append("OSM edit times cannot establish physical removal dates.")
        except SOURCE_ERRORS:
            notes.append("OSM version history unavailable.")
    elif not hits and not anchor:
        notes.append("No unique mapped barrier. Reaches refer to the requested location only.")
    grid = Grid(site, 30)
    if not lines:
        raise Missing("No mapped river or stream returned")
    layers, refs = terrain(provider, grid)
    dem = layers["data"]
    references.extend(refs)

    def height(xy):
        col, row = ~grid.transform * xy
        return (
            float(dem[int(row), int(col)])
            if 0 <= row < dem.shape[0] and 0 <= col < dem.shape[1]
            else np.nan
        )

    # Clip long ways before testing the elevation drop.
    pieces = []
    for line in lines:
        clipped = line.intersection(grid.area.buffer(-35))
        pieces.extend(
            g
            for g in getattr(clipped, "geoms", [clipped])
            if g.geom_type == "LineString" and g.length > 0
        )
    reaches = trace(pieces, target, height, min(radius, 1500))
    corridors = reach_corridors(reaches, grid.area)
    snap = Point(reaches["upstream"].coords[0])
    result["connected_reaches"] = dict(
        direction="OSM topology and DEM endpoint drop",
        snap_distance_m=target.distance(snap),
        reach_lengths_m={name: line.length for name, line in reaches.items()},
        zones={
            name: mapping(project(corridors[name], crs, 4326)) for name, line in reaches.items()
        },
        evidence_ids=[e["evidence_id"] for e in references],
        **{k: mapping(project(v, crs, 4326)) for k, v in reaches.items()},
    )
    return reaches


def reach_corridors(reaches, area):
    """Keep the returned polygons and the pixel support consistent at bends."""
    zones = {
        name: line.buffer(60, cap_style="flat").intersection(area)
        for name, line in reaches.items()
    }
    overlap = zones["upstream"].intersection(zones["downstream"])
    return {name: zone.difference(overlap) for name, zone in zones.items()}


def zonal(result, reaches, indicator, grid, pair):
    zones = {
        name: grid.inside(zone) for name, zone in reach_corridors(reaches, grid.area).items()
    }
    # At bends a pixel can lie in both buffers. Never count it on both sides.
    overlap = zones["upstream"] & zones["downstream"]
    for name, mask in zones.items():
        mask = mask & ~overlap
        entry = result["upstream_downstream_measurements"].setdefault(name, {})
        try:
            value, *_ = measure(indicator, pair, grid, mask)
        except Missing:
            result["caveats"].append(
                f"{name} {indicator} incomplete. Too few common pixels in the reach."
            )
            continue
        value["evidence_ids"] = list(
            dict.fromkeys(
                value["evidence_ids"]
                + result.get("connected_reaches", {}).get("evidence_ids", [])
            )
        )
        entry[indicator] = value
        if indicator == "water":
            entry["inundation_width_m"] = {
                side: value[side] * 10000 / reaches[name].length for side in ["before", "after"]
            }
            entry["inundation_width_m"]["uncertainty_m"] = (
                value["uncertainty"] * 10000 / reaches[name].length
            )
            entry["inundation_width_m"]["method"] = (
                "Wetted area divided by mapped length. Width proxy only, not stage."
            )
            entry["inundation_width_m"]["evidence_ids"] = value["evidence_ids"]
    if indicator == "water":
        row, baseline, follow_up = measure(indicator, pair, grid)

        def connected(water):
            corridor = grid.inside(reaches["upstream"].union(reaches["downstream"]).buffer(60))
            if (
                Point(reaches["upstream"].coords[-1]).distance(
                    Point(reaches["downstream"].coords[-1])
                )
                <= 90
            ):
                return None
            labels, _ = label((water == 1) & corridor & grid.mask)
            ends = [
                set(labels[grid.inside(Point(line.coords[-1]).buffer(45))]) - {0}
                for line in reaches.values()
            ]
            # A dry endpoint is not an observation of a connection.
            if not all(ends):
                return None
            snap = Point(reaches["upstream"].coords[0])
            middle = set(labels[grid.inside(snap.buffer(45))]) - {0}
            if ends[0] & ends[1] & middle:
                return True
            if ends[0] & ends[1]:
                return None  # A bypass does not establish continuity at the barrier.
            return False if np.isfinite(water[corridor & grid.mask]).all() else None

        result["upstream_downstream_measurements"]["water_path"] = {
            "before": connected(baseline),
            "after": connected(follow_up),
            "evidence_ids": row["evidence_ids"]
            + result.get("connected_reaches", {}).get("evidence_ids", []),
        }
