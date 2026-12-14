import os
import re

import shapely as sh
from fastapi import HTTPException
from pyproj import Transformer
from shapely.geometry import mapping, shape

from .contracts import digest, require, sites, validators


def angle(value, letters):
    match = re.fullmatch(
        r"""([+-]?\d+(?:\.\d+)?)\s*°?\s*(?:(\d{1,2})['′ ]+\s*(\d+(?:\.\d+)?)["″]?)?\s*([NSEW]?)""",
        value.strip(),
    )
    require(match)
    d, minutes, seconds, h = match.groups()
    require(
        h in letters
        and (not h or not d.startswith("-"))
        and float(minutes or 0) < 60
        and float(seconds or 0) < 60
    )
    return (-1 if h in ("W", "S") or d.startswith("-") else 1) * (
        abs(float(d)) + float(minutes or 0) / 60 + float(seconds or 0) / 3600
    )


def geometry(raw):
    if isinstance(raw, str):
        raw = raw.strip().upper()
        if re.match(r"^(POINT|POLYGON|MULTIPOLYGON)\s*\(", raw):
            require(raw.count("(") < 500)
            geometry_value = sh.from_wkt(raw)
        else:
            parts = re.split(r",|(?<=[NS])\s+", raw) if "," not in raw else raw.split(",")
            if len(parts) == 1:
                parts = raw.split()
            require(len(parts) == 2)
            geometry_value = sh.Point(angle(parts[1], "EW"), angle(parts[0], "NS"))
    elif isinstance(raw, list):
        require(len(raw) == 2 and all(type(v) in (int, float) for v in raw))
        geometry_value = sh.Point(*raw[::-1])
    else:
        require(isinstance(raw, dict))
        if raw.get("type") == "Feature":
            raw = raw["geometry"]
        require(isinstance(raw, dict))
        t = raw["type"]
        require(t in ("Polygon", "MultiPolygon", "Point"))
        coords = raw["coordinates"]
        require(isinstance(coords, (list, tuple)) and bool(coords))

        def coord(v):
            return (
                isinstance(v, (tuple, list))
                and len(v) == 2
                and all(type(n) in (int, float) for n in v)
            )

        if t == "Point":
            require(coord(coords))
        for poly in [coords] if t == "Polygon" else coords if t == "MultiPolygon" else []:
            require(isinstance(poly, (list, tuple)) and bool(poly))
            for ring in poly:
                require(isinstance(ring, (list, tuple)))
                require(len(ring) >= 4 and ring[0] == ring[-1] and all(coord(v) for v in ring))
        geometry_value = shape(raw)
    require(
        geometry_value.geom_type in ("Point", "Polygon", "MultiPolygon")
        and not geometry_value.is_empty
        and sh.get_num_coordinates(geometry_value) <= 3000
        and sh.get_coordinate_dimension(geometry_value) == 2
        and geometry_value.is_valid
    )
    west, south, east, north = geometry_value.bounds
    require(
        -180 < west <= east < 180
        and -80 <= south <= north <= 84
        and east - west < 1
        and north - south < 1,
        "Outside supported local UTM extent",
    )
    return geometry_value


def project(geometry_value, source_crs: int, target_crs: int):
    return sh.transform(
        geometry_value,
        Transformer.from_crs(source_crs, target_crs, always_xy=True).transform,
        interleaved=False,
    )


def resolve(request: dict, lookup) -> dict:
    """Resolve a manifest or raw geometry to a validated, projected study area."""
    schema_error = next(validators["question"].iter_errors(request), None)
    require(
        schema_error is None,
        "Check "
        + (".".join(map(str, schema_error.path)) or "request fields and location choice")
        if schema_error
        else "",
    )
    require(len(request["question"].strip()) >= 5, "Question too short")
    site_id = request.get("site_id")
    base = sites.get(site_id) or (lookup(site_id) if site_id else {})
    if base is None:
        raise HTTPException(404, "Unknown site")
    geometry_value = geometry(request.get("location", base.get("location")))
    match = re.search(
        r"\b(?:radius(?: of)?|within|buffer)\s*(\d+(?:\.\d+)?)\s*(km|m)\b",
        request["question"].lower(),
    )
    if not match:
        match = re.search(
            r"\b(\d+(?:\.\d+)?)\s*(km|m)\s+(?:radius|buffer)\b", request["question"].lower()
        )
    radius = request.get("radius_m")
    if radius is None:
        radius = (
            float(match[1]) * (1000 if match[2] == "km" else 1)
            if match
            else base.get("default_radius_m", base.get("radius_m", 500))
        )
    require(
        50 <= radius <= 5000 and radius == int(radius), "Radius must be 50 to 5000 whole metres"
    )
    center = geometry_value.centroid
    crs = (32600 if center.y >= 0 else 32700) + int((center.x + 180) // 6) + 1
    study_area = project(geometry_value, 4326, crs)
    if geometry_value.geom_type == "Point":
        study_area = study_area.buffer(radius)
    require(
        0 < study_area.area <= float(os.getenv("MAX_AREA_KM2", "100")) * 1e6,
        "Invalid area or area exceeds limit",
    )

    def back(polygon):
        return mapping(project(polygon, crs, 4326))

    area = back(study_area) if geometry_value.geom_type == "Point" else mapping(geometry_value)
    west, _, east, _ = shape(back(study_area.buffer(250))).bounds
    require(
        -180 < west <= east < 180 and east - west < 2,
        "Buffered area crosses the antimeridian",
    )
    zones = []
    requested_zones = request.get("zones", base.get("zones", []))
    require(len(requested_zones) <= 16, "Up to sixteen named zones")
    for zone in requested_zones:
        require(isinstance(zone.get("properties", {}), dict), "Invalid zone properties")
        name = zone.get("name", zone.get("properties", {}).get("name"))
        polygon = geometry(zone["geometry"])
        require(
            isinstance(name, str)
            and name.strip()
            and polygon.area
            and study_area.buffer(0.01).covers(project(polygon, 4326, crs)),
            "Use named polygons inside the study area",
        )
        require(name not in [zone["name"] for zone in zones], "Duplicate zone name")
        zones.append({"name": name, "geometry": mapping(polygon)})
    return {
        "site_id": site_id
        or digest([sh.normalize(geometry_value).wkt, int(radius), zones])[:24],
        "location": mapping(geometry_value),
        "radius_m": int(radius),
        "geometry": area,
        "ring": back(study_area.buffer(250).difference(study_area)),
        "zones": zones,
        "crs": crs,
        "available_period": base.get("available_period"),
    }
