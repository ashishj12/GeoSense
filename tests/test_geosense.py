import json
from datetime import date

import numpy as np
import pytest
import rasterio
from fastapi.testclient import TestClient
from jsonschema import ValidationError
from shapely.geometry import LineString, Point, shape

from geosense import main
from geosense.analysis import Missing, classify, measure, nd
from geosense.artifacts import write
from geosense.contracts import validators
from geosense.geometry import geometry, project, resolve
from geosense.observations import radar, windows
from geosense.planning import plan
from geosense.provider import LS, S2, Grid, check_asset, quality, scaled
from geosense.river import trace, transition


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "root", tmp_path)
    monkeypatch.setenv("OFFLINE", "1")
    return TestClient(main.app)


@pytest.mark.parametrize(
    "loc",
    [
        [45.01, 10.01],
        "45.0100, 10.0100",
        "POINT (10.01 45.01)",
        "45.01N 10.01E",
        "45°0'36\"N, 10°0'36\"E",
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [10.01, 45.01]},
        },
    ],
)
def test_site(client, loc):
    r = client.post("/sites", json={"location": loc})
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["location"]["coordinates"] == pytest.approx([10.01, 45.01])
    assert project(shape(s["geometry"]), 4326, s["crs"]).area == pytest.approx(
        np.pi * 500**2, rel=0.003
    )
    assert shape(s["ring"]).area > 0
    assert client.get("/sites/" + s["site_id"] + "/indicators").json() == []


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"location": [90, 500]},
        {"location": "x"},
        {"site_id": "unknown"},
        {"site_id": "dev_site_001", "location": [1, 2]},
        {"location": [1, 2], "radius_m": 49},
        {"location": [1, 2], "radius_m": True},
        {"location": [1, 2], "radius_m": 5001},
        {"location": [1, 2], "event_date": "2020-02-30"},
        {"location": [1, 2], "evil": True},
        {"location": [1, 2], "language": None},
        {"location": {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [2, 1]]]}},
    ],
)
def test_bad(client, bad):
    r = client.post("/ask", json=dict(question="Water area?", **bad))
    assert 400 <= r.status_code < 500 and "detail" in r.json()


def test_polygon(client):
    poly = "POLYGON ((0 0,0 0.01,0.01 0.01,0.01 0,0 0))"
    s = client.post(
        "/sites",
        json={
            "location": poly,
            "zones": [{"name": "all", "geometry": geometry(poly).__geo_interface__}],
        },
    ).json()
    assert shape(s["geometry"]).equals(geometry(poly)) and len(s["zones"]) == 1


def test_no_data(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/sites/unknown/evidence").status_code == 404
    assert client.get("/artifacts/secret.env").status_code == 404
    assert client.post("/ask", content="{").status_code == 422
    assert client.post("/ask", content=" " * 100001).status_code == 413
    for q in [
        {
            "location": "1, 2",
            "question": "Did removal of a dam cause more flooding since 2020?",
        },
        {"site_id": "dev_site_001", "question": "Barrier removal?"},
    ]:
        r = client.post("/ask", json=dict(question_id="test", **q))
        v = r.json()
        validators["answer"].validate(v)
        assert (
            v["barrier_status"] == "Uncertain"
            and v["needs_review"]
            and v["confidence"] == "low"
        )
        assert v["question_id"] == "test" and not v["values"] and not v["evidence"]
        assert client.get("/sites/" + r.headers["x-site-id"] + "/evidence").json() == []
        del v["removal_window"]
        with pytest.raises(ValidationError):
            validators["answer"].validate(v)


def test_planning(client):
    q = {"question": "Water within 1 km since 2020?", "site_id": "dev_site_001"}
    assert resolve(q, None)["radius_m"] == 1000
    s = resolve(dict(q, radius_m=500), None)
    assert s["radius_m"] == 500
    assert plan(q, s, date(2025, 4, 1))[2]["before"]["start"] == "2019-01-01"
    assert plan(dict(q, period_before="2001"), s)[2]["before"]["end"] == "2001-12-31"
    assert plan(q, s, date(2025, 4, 1))[2]["after"]["end"] == "2024-12-31"
    with pytest.raises(Missing):
        windows(
            {
                "before": {"start": "2022-02-02", "end": "2022-02-24"},
                "after": {"start": "2023-05-01", "end": "2023-05-31"},
            }
        )
    assert (
        "Unsupported"
        in client.post("/ask", json=dict(q, question="How many cars?")).json()["answer"]
    )


def test_qa():
    assert quality({"SCL": np.arange(12)}, S2).nonzero()[0].tolist() == [4, 5, 6]
    assert quality(
        {
            "qa_pixel": np.array([0, 1, 2, 4, 8, 16, 32, 64, 0]),
            "qa_radsat": np.arange(9) == 8,
        },
        LS,
    ).nonzero()[0].tolist() == [0, 7]
    assert scaled(2000, {}, S2, {"s2:processing_baseline": "04.00"}) == pytest.approx(0.1)
    assert scaled(10000, {}, LS, {}) == pytest.approx(0.075)
    assert np.isnan(nd(np.array([1.0]), np.array([-1.0]))[0])
    with pytest.raises(Missing):
        check_asset(S2, "https://127.0.0.1/evil.tif")


def test_indices():
    b = {
        k: np.array([v])
        for k, v in {
            "green": 0.4,
            "red": 0.2,
            "nir": 0.6,
            "swir1": 0.1,
            "red_edge": 0.3,
            "swir2": 0.4,
        }.items()
    }
    for key, val in {
        "vegetation": 0.5,
        "burn": 0.2,
        "built": 0,
        "water": 1,
        "turbidity": -1 / 3,
        "chlorophyll": 0.2,
    }.items():
        assert classify(key, b)[0] == pytest.approx(val)
    base = np.ones((5, 5))
    a = radar(base * 0.01, np.arange(25).reshape(5, 5) * 4, base, 30)
    assert np.allclose(a["db"], -20)
    assert classify("flood", a).sum() == 23


def test_raster(tmp_path):
    g = Grid(resolve({"question": "Water?", "location": [10, 10], "radius_m": 100}, None), 20)

    def obs(v):
        return (
            {
                k: np.full(g.shape, n)
                for k, n in {"green": v, "swir1": 0.2, "nir": 0.4, "swir2": v}.items()
            },
            [{"evidence_id": "unit", "role": "before", "capture_date": "2020-01-01"}],
        )

    pair = [[obs(0.1)], [obs(0.4)]]
    row, x, y = measure("water", pair, g)
    assert (
        row["difference"] == pytest.approx(g.mask.sum() * 0.04)
        and row["percent_change"] is None
    )
    assert measure("burn", pair, g)[0]["after"] == pytest.approx(row["after"])
    assert measure("water", [pair[0], pair[0]], g)[0]["status"] == "within sensitivity"
    assert (
        measure("water", [[obs(0.1), obs(0.4)], pair[1]], g)[0]["uncertainty"]
        > row["uncertainty"]
    )
    paths = write(tmp_path, g, "water", row, x, y)
    with rasterio.open(tmp_path / paths["change"]) as ds:
        assert (
            ds.tags(ns="IMAGE_STRUCTURE")["LAYOUT"] == "COG"
            and ds.nodata == -9999
            and ds.crs.to_epsg() == g.crs
        )
    assert json.loads((tmp_path / paths["polygons"]).read_bytes())["features"]
    assert (tmp_path / paths["before"]).read_bytes().startswith(b"\x89PNG")
    with pytest.raises(Missing):
        measure("water", [[obs(np.nan)], pair[1]], g)


def test_history_and_graph():
    records = [
        ("2020-01-01", "Present", "a"),
        ("2020-02-01", "Present", "b"),
        ("2021-01-01", "Absent", "c"),
    ]
    assert transition(records)[1]["earliest"] == "2020-02-01"
    assert transition(records, False)[0] == "Uncertain"
    assert transition(records + [("2021-01-01", "Present", "d")])[0] == "Uncertain"

    def height(xy):
        return xy[0]

    line = LineString([(-500, 0), (0, 0), (500, 0)])
    out = trace([line], Point(2, 1), height, 200)
    assert out["upstream"].coords[-1][0] > 200 and out["downstream"].coords[-1][0] < 0
    with pytest.raises(Missing):
        trace([line], Point(2, 1), lambda xy: 0, 200)
    with pytest.raises(Missing):
        trace([line, LineString([(100, 50), (0, 0)])], Point(-10, 1), height, 200)


def test_cache(client, monkeypatch):
    calls = []

    def stub(site, plan, question, root):
        calls.append(plan.indicators)
        return {
            "geometry": site["geometry"],
            "answer": "Test only",
            "analysis_type": plan.kind,
            "values": {"water": {"before": 1}},
            "periods": plan.periods,
            "units": {},
            "evidence": [],
            "confidence": "medium",
            "caveats": [],
            "uncertainty": {},
            "needs_review": False,
        }

    monkeypatch.setattr(main, "analyse", stub)
    for key, year in [("one", "2018"), ("two", "2018"), ("three", "2019")]:
        assert (
            client.post(
                "/ask",
                json={
                    "question_id": key,
                    "question": "Water area?",
                    "location": [1, 2],
                    "period_before": year,
                },
            ).json()["question_id"]
            == key
        )
    assert len(calls) == 2


def test_stale_site_read_is_rejected(client):
    question = {
        "question_id": "first",
        "location": [25.04, 121.51],
        "question": "What is the latest water area?",
    }
    response = client.post("/ask", json=question)
    path = "/sites/" + response.headers["x-site-id"]
    assert response.headers["x-analysis-cache"] == "miss"
    for endpoint in ("indicators", "evidence"):
        assert client.get(path + "/" + endpoint + "?question_id=other").status_code == 409
        assert client.get(path + "/" + endpoint + "?question_id=first").json() == []


def test_example_is_an_input_only(client):
    example = client.get("/example").json()
    assert set(example) == {"location", "question", "radius_m"}
    result = client.post("/ask", json=example).json()
    assert result["needs_review"] and not result["values"]


def test_unrecognized_indicator_and_malformed_geometry(client):
    for extra in (
        {"indicators": ["ozone"]},
        {"location": {"type": "Feature", "geometry": None}},
        {"location": {"type": "Polygon", "coordinates": [[]]}},
    ):
        response = client.post(
            "/ask", json={"location": [10, 12], "question": "How much water?", **extra}
        )
        assert response.status_code == 422


def test_damage_is_not_a_dam():
    assert plan({"question": "How much fire damage in 2018 and 2021?"}, {}).kind == "change"
