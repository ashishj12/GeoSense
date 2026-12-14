"""Optional live integration checks. Locations are inputs only, without truth labels."""

from time import monotonic

from fastapi.testclient import TestClient
from shapely.geometry import LineString, shape
from shapely.ops import nearest_points

from geosense.geometry import project, resolve
from geosense.main import app
from geosense.provider import Provider
from geosense.river import waterways


def channel(coord):
    s = resolve({"question": "Find river", "location": coord, "radius_m": 1000}, None)
    p = Provider(s)
    ways = waterways(
        p,
        f"[out:json];way(around:1000,{coord[0]},{coord[1]})[waterway=river];out meta geom;",
    )
    lines = [
        LineString([(n["lon"], n["lat"]) for n in el["geometry"]])
        for el in ways
        if el["tags"].get("waterway") == "river"
    ]
    center = project(shape(s["location"]), 4326, s["crs"])
    lines = [project(l, 4326, s["crs"]) for l in lines]
    where = nearest_points(center, min(lines, key=center.distance))[1]
    p = project(where, s["crs"], 4326)
    return [p.y, p.x]


if __name__ == "__main__":
    client = TestClient(app)
    for q in [
        {
            "location": channel([47.3783, 8.5414]),
            "radius_m": 1200,
            "question": "Compare connected reaches and water since 2020.",
        },
        {
            "location": [45.53, 10.6],
            "question": "Vegetation, water, bare land, burned area, turbidity and chlorophyll in 2019 and 2024?",
        },
        {"location": [45.53, 10.6], "question": "Water area in 2005 and 2010?"},
    ]:
        t = monotonic()
        r = client.post("/ask", json=q)
        r.raise_for_status()
        out = r.json()
        print(
            q["location"],
            round(monotonic() - t, 2),
            out["answer"],
            list(out.get("connected_reaches", {})),
            list(out.get("upstream_downstream_measurements", {})),
            flush=True,
        )
