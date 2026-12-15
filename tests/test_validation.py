import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import numpy as np
import pytest
from fastapi.testclient import TestClient
from shapely.geometry import LineString, Point, shape

from geosense import main, review, river, storage
from geosense.analysis import nd
from geosense.contracts import validators
from geosense.geometry import resolve
from geosense.planning import plan
from geosense.provider import Grid, Missing
from geosense.service import compare_rainfall


@pytest.mark.parametrize(
    ("question", "kind", "indicators"),
    [
        ("Has the lake disappeared?", "change", ["water"]),
        ("Has this bridge appeared?", "presence", []),
        ("What is water temperature?", "unsupported", []),
        ("Are there any wildfires or forest changes?", "change", ["vegetation", "burn"]),
        ("Compare the channel connectivity", "river_barrier_removal", ["water", "flood"]),
        ("Water turbidity and chlorophyll?", "change", ["turbidity", "chlorophyll"]),
        ("How much groundwater is available?", "unsupported", []),
        ("Was fire damage visible?", "change", ["burn"]),
    ],
)
def test_interpretation(question, kind, indicators):
    selection = plan({"question": question}, {})
    assert (selection.kind, selection.indicators) == (kind, indicators)


@pytest.mark.parametrize(
    ("phrase", "before", "after"),
    [
        ("before 2020", 2018, 2019),
        ("before and after 2020", 2019, 2021),
        ("since 2020", 2019, 2025),
        ("over the past 4 years", 2021, 2025),
        ("between 2001 and 2010", 2001, 2010),
        ("after 2018", 2018, 2025),
    ],
)
def test_years(phrase, before, after):
    periods = plan({"question": "Water " + phrase}, {}, date(2026, 5, 1)).periods
    assert periods["before"]["start"] == f"{before}-01-01"
    assert periods["after"]["end"] == f"{after}-12-31"


def test_unsigned_raster_and_negative_reflectance():
    actual = nd(np.array([1, 3], dtype=np.uint16), np.array([3, 1], dtype=np.uint16))
    np.testing.assert_allclose(actual, [-0.5, 0.5])
    assert np.isnan(nd(np.array([-0.01, 0.0]), np.array([0.05, 0.0]))).all()


def test_flow_across_short_ways_and_intersection():
    lines = [LineString([(x, 0), (x + 100, 0)]) for x in range(-400, 400, 100)]
    # One metre per way, eight across the unbranched channel.
    reaches = river.trace(lines, Point(0, 1), lambda xy: -xy[0] / 100, 350)
    assert reaches["downstream"].length == 350
    assert reaches["upstream"].coords[-1] == (-350, 0)
    branch = LineString([(25, 0), (25, 150)])
    with pytest.raises(Missing):
        river.trace(lines + [branch], Point(0, 1), lambda xy: xy[1] - xy[0], 350)


def test_reach_polygons_are_disjoint_at_bend():
    lines = {
        "upstream": LineString([(0, 0), (100, 0)]),
        "downstream": LineString([(0, 0), (0, 100)]),
    }
    zones = river.reach_corridors(lines, Point(0, 0).buffer(200))
    assert zones["upstream"].intersection(zones["downstream"]).area == 0
    assert zones["upstream"].area == pytest.approx(8400)


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "root", tmp_path)
    monkeypatch.setenv("OFFLINE", "1")
    return TestClient(main.app)


def test_registered_radius_is_not_replaced(client):
    registered = client.post("/sites", json={"location": [34, 12], "radius_m": 850}).json()
    query = {"site_id": registered["site_id"], "question": "Any vegetation change?"}
    assert client.post("/ask", json={**query, "radius_m": 120}).status_code == 200
    result = client.post("/ask", json=query).json()
    assert shape(result["geometry"]).equals(shape(registered["geometry"]))
    assert result["needs_review"] and not result["values"]


def test_reviewed_sources_and_event_windows(client):
    features = json.loads(review.INVENTORY.read_text())["features"]
    observations = [f for f in features if f["properties"].get("event") == "removal_completed"]
    assert len(observations) >= 2
    for feature in observations:
        lon, lat = feature["geometry"]["coordinates"]
        request = {"question": "Was this dam removed since 2019?", "location": [lat, lon]}
        answer = client.post("/ask", json=request).json()
        validators["answer"].validate(answer)
        physical = answer["values"]["physical_barrier"]
        assert physical["event"] == "removal"
        assert answer["barrier_status"] == "Uncertain" and answer["needs_review"]
        assert set(physical["evidence_ids"]) == {e["evidence_id"] for e in answer["evidence"]}
        assert all(e["scene_or_item_id"].startswith("https://") for e in answer["evidence"])
        request.update(period_before="2017", period_after="2018")
        earlier = client.post("/ask", json=request).json()
        assert not earlier["values"] and not earlier["evidence"]


def test_rainfall_sources_are_replayable():
    class Weather:
        def rainfall(self, day):
            return {"dates": [day], "mm": 8, "request": {"end_date": day, "models": "era5"}}

    result = {"values": {"water": {"dates": [["2019-06-02"], ["2025-06-01"]]}}, "caveats": []}
    refs = []
    assert compare_rainfall(Weather(), result, refs)
    summaries = result["values"]["water"]["rainfall_context"]["antecedent"]
    for summary, ref in zip(summaries, refs, strict=True):
        validators["evidence"].validate(ref)
        assert ref["evidence_id"] in summary["evidence_ids"]
        assert (
            "models=era5" in ref["scene_or_item_id"]
            and ref["capture_date"] in ref["scene_or_item_id"]
        )


def test_mask_reproducibility():
    site = resolve({"question": "Show water", "location": [51, 1]}, None)
    with ThreadPoolExecutor(4) as pool:
        grids = list(pool.map(lambda i: Grid(site, 20 if i % 2 else 30), range(20)))
    for index, grid in enumerate(grids):
        assert grid.transform == grids[index % 2].transform
        np.testing.assert_array_equal(grid.mask, grids[index % 2].mask)


def test_cache_lifetime(monkeypatch, tmp_path):
    monkeypatch.setattr(storage.time, "time", lambda: 1000)
    storage.put(tmp_path, "cache:sample", {"x": 4})
    monkeypatch.setattr(storage.time, "time", lambda: 1899)
    assert storage.get(tmp_path, "cache:sample", 900) == {"x": 4}
    monkeypatch.setattr(storage.time, "time", lambda: 1900)
    assert storage.get(tmp_path, "cache:sample", 900) is None


def test_request_limits_and_artifact_names(client):
    assert (
        client.post(
            "/ask", content=b"x" * 100001, headers={"Content-Type": "application/json"}
        ).status_code
        == 413
    )
    assert (
        client.post(
            "/ask", content=b"invalid", headers={"Content-Type": "text/plain"}
        ).status_code
        == 415
    )
    assert client.get("/artifacts/answers.jsonl").status_code == 404
    assert client.get("/artifacts/" + "a" * 64 + ".py").status_code == 404


def test_duplicate_requests_share_one_calculation(client, monkeypatch):
    from threading import Event

    start = Event()
    release = Event()
    calls = []

    def compute(site, plan, question, root):
        calls.append(site["site_id"])
        start.set()
        assert release.wait(timeout=10)
        return {
            "geometry": site["geometry"],
            "analysis_type": "change",
            "periods": plan.periods,
            "values": {"vegetation": {"before": 0.0}},
            "units": {},
            "uncertainty": {},
            "confidence": "medium",
            "needs_review": False,
            "caveats": [],
            "evidence": [],
            "answer": "Test only",
        }

    monkeypatch.setattr(main, "analyse", compute)

    def ask(identifier):
        return client.post(
            "/ask",
            json={
                "question_id": identifier,
                "location": [40, 4],
                "question": "Vegetation change since 2020?",
            },
        )

    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(ask, "first")
        assert start.wait(timeout=10)
        second = pool.submit(ask, "second")
        release.set()
        responses = [first.result(), second.result()]
    assert len(calls) == 1
    assert [r.json()["question_id"] for r in responses] == ["first", "second"]
    assert sorted(r.headers["X-Analysis-Cache"] for r in responses) == ["hit", "miss"]


@pytest.mark.parametrize(
    ("language", "label"), [("es-MX", "Agua"), ("fr", "Eau"), ("de", "Wasser")]
)
def test_localized_measurement_keeps_observation_dates(language, label):
    from geosense.answers import describe
    from geosense.planning import period

    row = {
        "before": 1.2,
        "after": 2.4,
        "unit": "ha",
        "uncertainty": 0.2,
        "status": "increase",
        "difference": 1.2,
        "dates": [["2017-06-01"], ["2022-06-01"]],
    }
    result = {
        "values": {"water": row},
        "analysis_type": "change",
        "caveats": [],
        "periods": {"before": period(2017), "after": period(2022)},
    }
    summary = describe(result, language)
    assert label in summary and "2.4 ha" in summary
    assert "2017-06-01" in summary and "2022-06-01" in summary
