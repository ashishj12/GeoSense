import argparse
import hashlib
import io
import json
import time
from pathlib import Path

import numpy as np
import rasterio
from fastapi.testclient import TestClient
from PIL import Image
from shapely.geometry import shape

from geosense.artifacts import atomic
from geosense.contracts import digest, validators
from geosense.main import app


def verify_layers(directory, measurement):
    """Reconcile each delivered raster with the reported change and its supporting files."""
    paths = measurement["artifacts"]
    files = {}
    required = {"before", "after", "change", "polygons", "metadata"}
    if "source_display" in measurement:
        required.update(["signal_before", "signal_after"])
    if set(paths) != required:
        raise ValueError("Unexpected or missing artifacts")
    for kind in required:
        name = paths[kind]
        if Path(name).name != name:
            raise ValueError("Invalid artifact path")
        raw = (directory / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != Path(name).stem:
            raise ValueError("Corrupt artifact")
        files[kind] = raw
    with rasterio.open(directory / paths["change"]) as raster:
        if (
            raster.tags(ns="IMAGE_STRUCTURE").get("LAYOUT") != "COG"
            or not raster.crs
            or not raster.crs.is_projected
            or raster.nodata != -9999
        ):
            raise ValueError("Invalid COG")
        metadata = json.loads(files["metadata"])
        if (
            metadata["crs"] != raster.crs.to_epsg()
            or metadata["shape"] != [raster.height, raster.width]
            or not np.allclose(metadata["extent"], raster.bounds, rtol=0, atol=1e-6)
            or not np.allclose(metadata["affine"], tuple(raster.transform), rtol=0, atol=1e-6)
        ):
            raise ValueError("Raster grid differs from metadata")
        values = raster.read(1, masked=True)
        if measurement.get("common_pixels", values.count()) != values.count():
            raise ValueError("Common pixel count mismatch")
        pixel_ha = abs(raster.transform.determinant) / 10000
        expected = (
            values.sum(dtype=np.float64) * pixel_ha
            if measurement["unit"] == "ha"
            else values.mean(dtype=np.float64)
        )
        if not values.count() or not np.isclose(expected, measurement["difference"], atol=1e-6):
            raise ValueError("Raster disagrees with measurement")
        for key in (name for name in files if name.endswith(("before", "after"))):
            with Image.open(io.BytesIO(files[key])) as chip:
                if (
                    chip.format != "PNG"
                    or chip.size != (raster.width, raster.height)
                    or not np.array_equal(
                        np.array(chip.getchannel("A")) > 0, ~np.ma.getmaskarray(values)
                    )
                ):
                    raise ValueError("Chip has different coverage")
    if metadata["sha256_files"] != {
        key: name for key, name in paths.items() if key != "metadata"
    } or any(
        metadata["measurement"][key] != measurement[key]
        for key in (
            "dates",
            "scene_count",
            "evidence_ids",
            "unit",
            "before",
            "after",
            "difference",
            "uncertainty",
            "coverage",
        )
    ):
        raise ValueError("Sidecar mismatch")
    polygons = json.loads(files["polygons"])
    if polygons["type"] != "FeatureCollection" or any(
        not shape(feature["geometry"]).is_valid for feature in polygons["features"]
    ):
        raise ValueError("Invalid change polygons")
    for sign, label in ((1, "gain"), (-1, "loss")):
        hectares = sum(
            feature["properties"]["ha"]
            for feature in polygons["features"]
            if feature["properties"]["direction"] == label
        )
        if not np.isclose(hectares, (values * sign > 0).sum() * pixel_ha):
            raise ValueError("Polygon area mismatch")


def check_links(obj, refs):
    if isinstance(obj, list):
        for element in obj:
            check_links(element, refs)
    elif isinstance(obj, dict):
        if not set(obj.get("evidence_ids", [])) <= refs:
            raise ValueError("Unlinked supporting evidence")
        for element in obj.values():
            check_links(element, refs)


def verify(rows, directory=Path("outputs")):
    questions = [
        json.loads(line)
        for line in Path("data/development_questions.jsonl")
        .read_text(encoding="utf8")
        .splitlines()
        if line.strip()
    ]
    ids = [r["question_id"] for r in rows]
    if len(ids) != len(set(ids)) or sorted(ids) != sorted(q["question_id"] for q in questions):
        raise ValueError("Question coverage")
    by_id = {question["question_id"]: question for question in questions}
    for row in rows:
        if row["question"] != by_id[row["question_id"]]["question"]:
            raise ValueError("Wrong question text")
        validators["answer"].validate(row)
        for record in row["evidence"]:
            fields = {k: v for k, v in record.items() if k != "evidence_id"}
            if record["evidence_id"] != digest(fields)[:24]:
                raise ValueError("Evidence identifier mismatch")
        refs = {e["evidence_id"] for e in row["evidence"]}
        if len(refs) != len(row["evidence"]):
            raise ValueError("Duplicate evidence ID")

        check_links(row, refs)
        for m in row["values"].values():
            if "before" not in m:
                continue
            if not m["evidence_ids"] or not set(m["evidence_ids"]) <= refs:
                raise ValueError("Unlinked measurement")
            for role, dates, count in zip(
                ("before", "after"), m["dates"], m["scene_count"], strict=True
            ):
                linked = {
                    ref["capture_date"][:10]
                    for ref in row["evidence"]
                    if ref["role"] == role and ref["evidence_id"] in m["evidence_ids"]
                }
                period = row["periods"][role]
                if (
                    sorted(linked) != dates
                    or len(linked) != count
                    or not all(period["start"] <= day <= period["end"] for day in dates)
                ):
                    raise ValueError("Untraceable acquisition date")
            verify_layers(directory, m)


def verify_outputs(directory=Path("outputs")):
    rows = [
        json.loads(line)
        for line in (directory / "answers.jsonl").read_text(encoding="utf8").splitlines()
    ]
    verify(rows, directory)
    linked = {
        name
        for row in rows
        for value in row["values"].values()
        for name in value.get("artifacts", {}).values()
    }
    if linked | {"answers.jsonl", "evidence.jsonl"} != {p.name for p in directory.iterdir()}:
        raise ValueError("Missing or unreferenced benchmark files")
    refs = {e["evidence_id"]: e for row in rows for e in row["evidence"]}
    if refs != {
        e["evidence_id"]: e
        for e in map(
            json.loads,
            (directory / "evidence.jsonl").read_text(encoding="utf8").splitlines(),
        )
    }:
        raise ValueError("Evidence mismatch")


def refresh(directory):
    client = TestClient(app)
    rows = []
    ev = {}
    for line in (
        Path("data/development_questions.jsonl").read_text(encoding="utf8").splitlines()
    ):
        if not line.strip():
            continue
        q = json.loads(line)
        start = time.monotonic()
        response = client.post("/ask", json=q)
        response.raise_for_status()
        r = response.json()
        print(
            q["question_id"],
            round(time.monotonic() - start, 2),
            r["answer"],
            len(r["evidence"]),
            flush=True,
        )
        rows.append(r)
        ev.update({e["evidence_id"]: e for e in r["evidence"]})
        for m in r["values"].values():
            for name in m.get("artifacts", {}).values():
                res = client.get("/artifacts/" + name)
                res.raise_for_status()
                atomic(directory / name, res.content)
    verify(rows, directory)
    for key, entries in [("answers", rows), ("evidence", ev.values())]:
        atomic(
            directory / (key + ".jsonl"),
            "".join(json.dumps(r, allow_nan=False) + "\n" for r in entries).encode(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Validate bundled measurements or refresh them from providers."
    )
    parser.add_argument(
        "--refresh", action="store_true", help="Replace the saved runs with live API responses"
    )
    parser.add_argument("--directory", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    if args.refresh:
        refresh(args.directory)
    verify_outputs(args.directory)
    print("Validated question coverage, schemas, evidence links and file hashes.")
