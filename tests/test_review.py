import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from jsonschema import ValidationError
from shapely.geometry import LineString

from geosense import main, review, river
from geosense.artifacts import atomic
from geosense.contracts import validators
from geosense.geometry import resolve
from geosense.provider import Grid, evidence


def source(stamp):
    return evidence(
        "Test only",
        "Unit tests",
        stamp,
        stamp,
        ["inspection"],
        "review",
        "test",
        "test",
    )


def test_local_ref():
    valid = source("2019-05-01")
    validators["evidence"].validate(valid)
    with pytest.raises(ValidationError):
        validators["evidence"].validate(dict(valid, capture_date="2019-02-30"))
    with pytest.raises(ValidationError):
        validators["evidence"].validate(dict(valid, unexpected=1))
    for row in map(
        json.loads,
        Path("outputs/answers.jsonl").read_text(encoding="utf8").splitlines(),
    ):
        validators["answer"].validate(row)
        with pytest.raises(ValidationError):
            validators["answer"].validate(dict(row, evidence=[{}]))


def test_dated_sources(tmp_path, monkeypatch):
    file = tmp_path / "inventory.geojson"
    monkeypatch.setattr(review, "INVENTORY", file)
    monkeypatch.setattr(main, "root", tmp_path)
    monkeypatch.setenv("OFFLINE", "1")
    features = []

    def observation(state, day):
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [11, 40]},
                "properties": {
                    "object_id": "unit",
                    "reviewed": True,
                    "category": "presence",
                    "evidence": source(day),
                    "state": state,
                },
            }
        )
        atomic(
            file,
            json.dumps({"type": "FeatureCollection", "features": features}).encode(),
        )

    observation("Present", "2019-06-02")
    observation("Absent", "2021-02-12")
    c = TestClient(main.app)
    q = {"location": [40, 11], "question": "Has a structure disappeared since 2020?"}
    answer = c.post("/ask", json=q).json()
    assert answer["values"]["presence"]["status"] == "Absent"
    assert answer["values"]["presence"]["window"]["earliest"] == "2019-06-02"
    observation("Present", "2021-02-12")
    answer = c.post("/ask", json=q).json()
    assert answer["needs_review"] and answer["values"]["presence"]["status"] == "Uncertain"
    assert any("Conflicting" in s for s in answer["caveats"])


def test_river_review_rules():
    window = {"earliest": "2019-08-31", "latest": "2020-05-01"}
    result = {
        "upstream_downstream_measurements": {"water_path": {"before": False, "after": True}},
        "values": {"water": {}, "flood": {}},
        "periods": {"before": {"end": "2018-01-01"}, "after": {"start": "2021-01-01"}},
        "caveats": [],
    }
    assert review.river_decision("Absent", window, result, True, False) == "Uncertain"
    result["connected_reaches"] = {}
    for side in ("upstream", "downstream"):
        result["connected_reaches"][side] = {
            "type": "LineString",
            "coordinates": [[0, 0], [1, 1]],
        }
        result["upstream_downstream_measurements"][side] = {
            "water": {"before": 2, "after": 3},
            "flood": {"before": 1, "after": 1},
        }
    assert review.river_decision("Absent", window, result, True, False) == "Absent"
    for hydro, sparse in [(False, False), (True, True)]:
        assert review.river_decision("Absent", window, result, hydro, sparse) == "Uncertain"
    assert review.river_decision("Absent", {}, result, True, False) == "Uncertain"
    result["upstream_downstream_measurements"] = {}
    assert review.river_decision("Absent", window, result, True, False) == "Uncertain"


def test_channel():
    s = resolve({"location": [45, 1], "question": "water?"}, None)
    grid = Grid(s, 20)
    x, y = grid.area.centroid.coords[0]
    reaches = {
        side: LineString([(x, y), (x + sign * 320, y)])
        for side, sign in [("upstream", -1), ("downstream", 1)]
    }
    ones = np.ones(grid.shape)
    water = ones.copy()
    water[:, 23:27] = 0.1

    def obs(g):
        return [({"green": g, "swir1": 0.5 * ones}, [source("2020-01-01")])]

    result = {"upstream_downstream_measurements": {}}
    river.zonal(result, reaches, "water", grid, [obs(water), obs(ones)])
    link = result["upstream_downstream_measurements"]["water_path"]
    assert link["after"] and not link["before"]
    assert result["upstream_downstream_measurements"]["upstream"]["water"]["difference"] > 0


@pytest.mark.parametrize(
    "question",
    [
        "What about this 2 m wide dam?",
        "Is there water since 2100?",
        "Water in 1900 and 1920?",
        "Was a weir removed since 2020?",
    ],
)
def test_insufficient(monkeypatch, tmp_path, question):
    monkeypatch.setenv("OFFLINE", "1")
    monkeypatch.setattr(main, "root", tmp_path)
    r = (
        TestClient(main.app)
        .post("/ask", json={"question": question, "location": [34, 22]})
        .json()
    )
    assert not r["evidence"] and not r["values"] and r["needs_review"] and r["caveats"]


def test_trace_stops_before_selecting_a_tributary():
    from shapely.geometry import Point

    lines = [
        LineString([(-400, 0), (-200, 0), (200, 0), (400, 0)]),
        LineString([(-400, 10), (-200, 0)]),
    ]
    reaches = river.trace(lines, Point(0, 0), lambda point: -point[0], 350)
    assert reaches["upstream"].coords[-1] == (-200, 0)
    assert reaches["downstream"].coords[-1] == (350, 0)


def test_documented_removal_does_not_imply_hydrological_impact(monkeypatch, tmp_path):
    monkeypatch.setenv("OFFLINE", "1")
    monkeypatch.setattr(main, "root", tmp_path)
    records = json.loads(review.INVENTORY.read_text())["features"]
    lon, lat = records[0]["geometry"]["coordinates"]
    client = TestClient(main.app)
    q = {"location": [lat, lon], "question": "Was a barrier removed between 2018 and 2023?"}
    answer = client.post("/ask", json=q).json()
    validators["answer"].validate(answer)
    physical = answer["values"]["physical_barrier"]
    assert physical["status"] == "Absent" and physical["event"] == "removal"
    assert set(physical["evidence_ids"]) == {e["evidence_id"] for e in answer["evidence"]}
    assert len(physical["evidence_ids"]) == 2
    assert answer["barrier_status"] == "Uncertain" and answer["needs_review"]
    q["location"] = [lat + 0.01, lon]
    assert not client.post("/ask", json=q).json()["values"]


@pytest.mark.parametrize(
    "states,event",
    [
        (["Present", "Present"], "presence"),
        (["Absent", "Absent"], "absence"),
        (["Absent", "Present"], "appearance"),
        (["Present", "Absent"], "disappearance"),
    ],
)
def test_object_state_without_invented_removal(states, event, monkeypatch, tmp_path):
    monkeypatch.setattr(review, "INVENTORY", tmp_path / "reports.geojson")
    monkeypatch.setattr(main, "root", tmp_path)
    monkeypatch.setenv("OFFLINE", "1")
    records = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [11, 40]},
            "properties": {
                "category": "presence",
                "reviewed": True,
                "object_id": "test",
                "state": state,
                "evidence": source(day),
            },
        }
        for state, day in zip(states, ["2019-01-02", "2021-12-01"])
    ]
    review.INVENTORY.write_text(json.dumps({"type": "FeatureCollection", "features": records}))
    q = {"location": [40, 11], "question": "Was the bridge still present in 2019 and 2021?"}
    value = TestClient(main.app).post("/ask", json=q).json()["values"]["presence"]
    assert value["status"] == states[-1]
    assert value["event"] == event
    assert bool(value["window"]["earliest"]) == (states[0] != states[-1])


def test_inventory_needs_map_agreement_and_cannot_date_removal():
    refs = [source("2021-03-01"), source("2021-08-01")]
    window = {
        "inventory": [
            {"recorded_state": "En service", "evidence_ids": [refs[0]["evidence_id"]]}
        ],
        "map_history": {"mapped_status": "Present", "latest_ref": refs[1]["evidence_id"]},
    }
    result = {
        "values": {},
        "caveats": [],
        "periods": {"after": {"start": "2021-01-01", "end": "2021-12-31"}},
    }
    assert review.resolve_barrier("Uncertain", window, result, refs) == "Present"
    window["map_history"]["mapped_status"] = "Absent"
    assert review.resolve_barrier("Uncertain", window, result, refs) == "Uncertain"
    assert not window.get("earliest")


@pytest.mark.parametrize("height", [0, np.nan])
def test_flat_nearest_channel_is_not_replaced_by_distant_river(height):
    from shapely.geometry import Point

    lines = [LineString([(-200, dy), (200, dy)]) for dy in (0, 30)]
    with pytest.raises(river.Missing):
        river.trace(lines, Point(0, 0), lambda p: height if p[1] == 0 else -p[0], 150)
