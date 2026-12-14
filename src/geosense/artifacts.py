import hashlib
import io
import json
import os
import tempfile
from pathlib import Path

import numpy as np
import rasterio as rio
from PIL import Image
from rasterio.features import shapes
from rasterio.warp import transform_geom
from shapely.geometry import shape


def atomic(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        handle.write(data)
    os.replace(handle.name, path)


def write(root, grid, indicator, row, baseline, follow_up):
    files = {}

    def save(key, suffix, data):
        name = hashlib.sha256(data).hexdigest() + "." + suffix
        atomic(Path(root) / name, data)
        files[key] = name

    valid = np.isfinite(baseline + follow_up)
    diff = np.where(valid, follow_up - baseline, -9999).astype("float32")
    with rio.MemoryFile() as mem:
        with mem.open(
            driver="COG",
            compress="DEFLATE",
            blocksize=256,
            width=grid.shape[1],
            height=grid.shape[0],
            count=1,
            dtype="float32",
            nodata=-9999,
            crs=grid.crs,
            transform=grid.transform,
        ) as ds:
            ds.write(diff, 1)
        with mem.open() as ds:
            if ds.tags(ns="IMAGE_STRUCTURE").get("LAYOUT") != "COG":
                raise ValueError("COG validation failed")
        save("change", "tif", mem.read())
    features = []
    for geom, val in shapes(
        np.sign(diff).astype("int16"), mask=valid & (diff != 0), transform=grid.transform
    ):
        if len(features) >= 20000:
            raise ValueError("Polygon limit")
        features.append(
            {
                "type": "Feature",
                "geometry": transform_geom(grid.crs, "EPSG:4326", geom),
                "properties": {
                    "direction": "gain" if val > 0 else "loss",
                    "ha": shape(geom).area / 10000,
                },
            }
        )
    save(
        "polygons",
        "geojson",
        json.dumps({"type": "FeatureCollection", "features": features}).encode(),
    )

    for name, layer in [("before", baseline), ("after", follow_up)]:
        intensity = np.nan_to_num(layer if row["unit"] == "ha" else (layer + 1) / 2).clip(0, 1)
        pixels = np.stack(
            [230 - 190 * intensity, 227 - 106 * intensity, 210 - 25 * intensity, 255 * valid],
            axis=-1,
        ).astype("uint8")
        buf = io.BytesIO()
        Image.fromarray(pixels).save(buf, format="PNG")
        save(name, "png", buf.getvalue())
    save(
        "metadata",
        "json",
        json.dumps(
            {
                "version": "1.0",
                "indicator": indicator,
                "crs": grid.crs,
                "affine": list(grid.transform),
                "shape": grid.shape,
                "extent": rio.transform.array_bounds(*grid.shape, grid.transform),
                "measurement": row,
                "sha256_files": files,
            },
            allow_nan=False,
        ).encode(),
    )
    return files
