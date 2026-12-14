import ipaddress
import json
import logging
import math
import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import urlsplit
from xml.etree.ElementTree import ParseError

import certifi
import numpy as np
import rasterio as rio
import requests
from jsonschema import ValidationError
from pyproj.exceptions import ProjError
from rasterio.features import geometry_mask
from rasterio.vrt import WarpedVRT
from shapely.errors import ShapelyError
from shapely.geometry import mapping, shape

from .contracts import digest, validators
from .geometry import project

PC = "https://planetarycomputer.microsoft.com"
OSM = "https://overpass-api.de/api/interpreter"
RAIN = "https://archive-api.open-meteo.com/v1/archive"
S2 = "sentinel-2-l2a"
LS = "landsat-c2-l2"
S1 = "sentinel-1-rtc"
DEM = "cop-dem-glo-30"
GSW = "jrc-gsw"
SOURCES = {
    S2: (
        "sentinel2l2a01",
        "sentinel2-l2",
        "Copernicus Sentinel Data Legal Notice",
        "Contains modified Copernicus Sentinel-2 data",
    ),
    LS: (
        "landsateuwest",
        "landsat-c2",
        "Public domain",
        "Landsat imagery courtesy of the U.S. Geological Survey",
    ),
    S1: (
        "sentinel1euwestrtc",
        "sentinel1-grd-rtc",
        "Copernicus Sentinel Data Legal Notice",
        "Contains modified Copernicus Sentinel-1 data processed by Microsoft",
    ),
    DEM: (
        "elevationeuwest",
        "copernicus-dem",
        "Copernicus DEM GLO-30 licence",
        "Copernicus DEM, European Union and ESA",
    ),
    GSW: (
        "ai4edataeuwest",
        "jrcglobalwater",
        "European Commission reuse policy",
        "EC JRC/Google Global Surface Water, Pekel et al. 2016",
    ),
}
logging.getLogger("rasterio").setLevel(logging.CRITICAL)
logging.getLogger("urllib3").setLevel(logging.WARNING)


class Missing(Exception):
    pass


SOURCE_ERRORS = (
    Missing,
    OSError,
    ValueError,
    KeyError,
    IndexError,
    TypeError,
    ArithmeticError,
    rio.errors.RasterioError,
    ValidationError,
    ShapelyError,
    ProjError,
    ParseError,
    requests.RequestException,
)


def public(host):
    if any(
        not ipaddress.ip_address(x[4][0]).is_global
        for x in socket.getaddrinfo(host, 443)
    ):
        raise Missing("Non-public destination rejected")


def evidence(provider, collection, item, stamp, bands, role, licence, attribution):
    e = {
        "provider": provider,
        "collection": collection,
        "scene_or_item_id": item,
        "capture_date": stamp,
        "bands": bands,
        "role": role,
        "licence": licence,
        "attribution": attribution,
    }
    e["evidence_id"] = digest(e)[:24]
    validators["evidence"].validate(e)
    return e


class Grid:
    def __init__(self, site, res):
        self.crs = site["crs"]
        self.area = project(shape(site["geometry"]), 4326, self.crs)
        x, y, X, Y = self.area.bounds
        self.transform = rio.transform.from_origin(x, Y, res, res)
        self.shape = (math.ceil((Y - y) / res), math.ceil((X - x) / res))
        if math.prod(self.shape) > int(os.getenv("MAX_PIXELS", "500000")):
            raise Missing("Grid exceeds pixel budget")
        self.mask = self.inside(self.area)
        if not self.mask.any():
            raise Missing("Area below grid resolution")
        self.ha = abs(self.transform.determinant) / 10000

    def inside(self, g):
        return geometry_mask([mapping(g)], self.shape, self.transform, invert=True)


def quality(b, c):
    if c == S2:
        return np.isin(b["SCL"], [4, 5, 6])
    return (
        np.isfinite(b["qa_pixel"])
        & ((np.nan_to_num(b["qa_pixel"]).astype("uint16") & 63) == 0)
        & (b["qa_radsat"] == 0)
    )


def scaled(data, asset, c, props):
    meta = asset.get("raster:bands", [{}])[0]
    default = (
        -0.2
        if c == LS
        else -0.1
        if float(props.get("s2:processing_baseline", 0)) >= 4
        else 0
    )
    return data * meta.get("scale", 0.0000275 if c == LS else 0.0001) + meta.get(
        "offset", default
    )


def check_asset(c, url):
    account, container = SOURCES[c][:2]
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or u.netloc != account + ".blob.core.windows.net"
        or not u.path.startswith("/" + container + "/")
        or ".." in u.path
        or u.query
        or u.fragment
        or not u.path.lower().endswith((".tif", ".tiff"))
    ):
        raise Missing("Untrusted raster asset")
    return account, container


class Provider:
    def __init__(self, site):
        self.bounds = shape(site["geometry"]).bounds
        self.point = shape(site["location"]).centroid
        self.deadline = time.monotonic() + int(
            os.getenv("ANALYSIS_TIMEOUT_SECONDS", "150")
        )
        self.tokens = {}
        self.lock = threading.Lock()

    def remaining(self):
        left = self.deadline - time.monotonic()
        if left < 1:
            raise Missing("Analysis deadline reached")
        return left

    def get(self, url, params, xml=False):
        target = urlsplit(url)
        if target.scheme != "https" or target.netloc not in (
            "services.sandre.eaufrance.fr",
            "services-eu1.arcgis.com",
            "planetarycomputer.microsoft.com",
            "archive-api.open-meteo.com",
            "overpass-api.de",
        ):
            raise Missing("Unknown provider")
        if os.getenv("OFFLINE") == "1":
            raise Missing("Offline mode enabled")
        public(urlsplit(url).hostname)
        for attempt in range(2):
            with requests.get(
                url,
                headers={"User-Agent": "GeoSense/1.0 (satellite change research)"},
                params=params,
                stream=True,
                allow_redirects=False,
                timeout=(4, min(12, self.remaining())),
            ) as r:
                if r.status_code in (429, 502, 503, 504) and not attempt:
                    time.sleep(min(2, float(r.headers.get("Retry-After", 1))))
                    continue
                if r.status_code != 200:
                    raise Missing(f"Provider HTTP {r.status_code}")
                buf = bytearray()
                for chunk in r.iter_content(65536):
                    self.remaining()
                    buf.extend(chunk)
                    if len(buf) > 12000000:
                        raise Missing("Metadata limit exceeded")
                return bytes(buf) if xml else json.loads(buf)

    def search(self, c, p=None):
        params = {
            "collections": c,
            "bbox": ",".join(map(str, self.bounds)),
            "limit": 32,
        }
        if p:
            params.update(datetime=p["start"] + "T00:00:00Z/" + p["end"] + "T23:59:59Z")
        result = []
        for _ in range(2):
            data = self.get(PC + "/api/stac/v1/search", params)
            result.extend(
                f
                for f in data["features"]
                if f["collection"] == c
                and f["properties"].get("datetime")
                and (
                    not p or p["start"] <= f["properties"]["datetime"][:10] <= p["end"]
                )
            )
            token = data.get("context", {}).get("next")
            if not token:
                break
            params["token"] = token
        return sorted(
            result, key=lambda f: (f["properties"].get("eo:cloud_cover", 0), f["id"])
        )

    def band(self, url, c, grid, nearest):
        account, container = check_asset(c, url)
        with self.lock:
            if c not in self.tokens:
                public(urlsplit(url).hostname)
                self.tokens[c] = self.get(
                    f"{PC}/api/sas/v1/token/{account}/{container}", {}
                )["token"].lstrip("?")
        with (
            rio.Env(
                GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                GDAL_HTTP_TIMEOUT=str(min(18, int(self.remaining()))),
                GDAL_HTTP_CONNECTTIMEOUT="4",
                GDAL_HTTP_MAX_RETRY="0",
                GDAL_HTTP_FOLLOW_REDIRECTS="NO",
                CURL_CA_BUNDLE=certifi.where(),
                GDAL_CACHEMAX=64000000,
                GDAL_NUM_THREADS="1",
            ),
            rio.open(url + "?" + self.tokens[c], driver="GTiff") as src,
            WarpedVRT(
                src,
                crs=grid.crs,
                transform=grid.transform,
                width=grid.shape[1],
                height=grid.shape[0],
                dtype="float32",
                nodata=np.nan,
                resampling=rio.enums.Resampling.nearest
                if nearest
                else rio.enums.Resampling.bilinear,
            ) as vrt,
        ):
            return vrt.read(1)

    def scene(self, f, role, grid, names):
        c = f["collection"]
        props = f["properties"]
        aliases = dict(
            zip(
                ["g", "r", "n", "s", "b", "e"],
                ["green", "red", "nir08", "swir16", "swir22"]
                if c == LS
                else ["B03", "B04", "B08", "B11", "B12", "B05"],
            )
        )
        qa = ["SCL"] if c == S2 else ["qa_pixel", "qa_radsat"] if c == LS else []
        keys = {n: aliases.get(n, n) for n in names + qa}

        if c == S1:
            asset = f["assets"]["vv"]
            meta = asset.get("raster:bands", [{}])[0]
            if "gamma naught" not in asset.get("description", "").lower() or str(
                meta.get("unit", "linear")
            ).lower() not in ("linear", "power", "1"):
                raise Missing("Unverified VV calibration or unit")

        def read(n):
            asset = f["assets"][keys[n]]
            a = self.band(asset["href"], c, grid, n in qa or c == GSW)
            return scaled(a, asset, c, props) if qa and n not in qa else a

        with ThreadPoolExecutor(4) as pool:
            bands = dict(zip(keys, pool.map(read, keys)))
        valid = quality(bands, c) if qa else np.isfinite(bands[names[0]])
        arrays = {n: np.where(valid, bands[n], np.nan) for n in names}
        ev = evidence(
            "Microsoft Planetary Computer",
            c,
            f["id"],
            props["datetime"],
            list(keys.values()),
            role,
            *SOURCES[c][2:],
        )
        return arrays, ev

    def rainfall(self, day):
        d = date.fromisoformat(day)
        res = self.get(
            RAIN,
            {
                "latitude": self.point.y,
                "longitude": self.point.x,
                "start_date": str(d - timedelta(days=7)),
                "end_date": str(d - timedelta(days=1)),
                "daily": "precipitation_sum",
                "models": "era5",
                "timezone": "UTC",
            },
        )
        values = res["daily"]["precipitation_sum"]
        if (
            len(values) != 7
            or None in values
            or res["daily_units"]["precipitation_sum"] != "mm"
        ):
            raise Missing("Incomplete rainfall")
        # The API returns coordinates and dates but no source item ID.
        return {
            "mm": sum(values),
            "dates": res["daily"]["time"],
            "latitude": res["latitude"],
            "longitude": res["longitude"],
            "source": "ERA5 via Open-Meteo",
        }
