import ipaddress
import json
import logging
import math
import os
import re
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import parse_qs, urlsplit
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
    if any(not ipaddress.ip_address(x[4][0]).is_global for x in socket.getaddrinfo(host, 443)):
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


# Serialize GDAL in-memory mask creation. Concurrent rasterization can
# race during MEM dataset initialization even when both transforms are valid.
_mask_lock = threading.Lock()


class Grid:
    def __init__(self, site, res):
        self.crs = site["crs"]
        self.area = project(shape(site["geometry"]), 4326, self.crs)
        west, south, east, north = self.area.bounds
        self.transform = rio.transform.from_origin(west, north, res, res)
        self.shape = (math.ceil((north - south) / res), math.ceil((east - west) / res))
        if math.prod(self.shape) > int(os.getenv("MAX_PIXELS", "500000")):
            raise Missing("Grid exceeds pixel budget")
        self.mask = self.inside(self.area)
        if not self.mask.any():
            raise Missing("Area below grid resolution")
        self.ha = abs(self.transform.determinant) / 10000

    def inside(self, geometry):
        with _mask_lock:
            return geometry_mask([mapping(geometry)], self.shape, self.transform, invert=True)


def quality(bands, collection):
    if collection == S2:
        return np.isin(bands["SCL"], [4, 5, 6])
    return (
        np.isfinite(bands["qa_pixel"])
        & ((np.nan_to_num(bands["qa_pixel"]).astype("uint16") & 63) == 0)
        & (bands["qa_radsat"] == 0)
    )


def scaled(data, asset, collection, props):
    meta = asset.get("raster:bands", [{}])[0]
    default = (
        -0.2
        if collection == LS
        else -0.1
        if float(props.get("s2:processing_baseline", 0)) >= 4
        else 0
    )
    return data * meta.get("scale", 0.0000275 if collection == LS else 0.0001) + meta.get(
        "offset", default
    )


def check_asset(collection, url):
    account, container = SOURCES[collection][:2]
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.netloc != account + ".blob.core.windows.net"
        or not parsed.path.startswith("/" + container + "/")
        or ".." in parsed.path
        or parsed.query
        or parsed.fragment
        or not parsed.path.lower().endswith((".tif", ".tiff"))
    ):
        raise Missing("Untrusted raster asset")
    return account, container


BAND_ASSETS = {
    S2: {
        "green": "B03",
        "red": "B04",
        "nir": "B08",
        "swir1": "B11",
        "swir2": "B12",
        "red_edge": "B05",
    },
    LS: {"green": "green", "red": "red", "nir": "nir08", "swir1": "swir16", "swir2": "swir22"},
}


class Provider:
    def __init__(self, site):
        self.bounds = shape(site["geometry"]).bounds
        self.point = shape(site["location"]).centroid
        self.deadline = time.monotonic() + int(os.getenv("ANALYSIS_TIMEOUT_SECONDS", "150"))
        self.tokens = {}
        self.terrain_lock = threading.Lock()
        self.terrain_cache = {}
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
            "earth-search.aws.element84.com",
            "services-eu1.arcgis.com",
            "services8.arcgis.com",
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
            ) as response:
                if response.status_code in (429, 502, 503, 504) and not attempt:
                    time.sleep(min(2, float(response.headers.get("Retry-After", 1))))
                    continue
                if response.status_code != 200:
                    raise Missing(f"Provider HTTP {response.status_code}")
                buf = bytearray()
                for chunk in response.iter_content(65536):
                    self.remaining()
                    buf.extend(chunk)
                    if len(buf) > 12000000:
                        raise Missing("Metadata limit exceeded")
                return bytes(buf) if xml else json.loads(buf)

    def search(self, collection, period=None, *, earth_search=False):
        params = {
            "collections": collection,
            "bbox": ",".join(map(str, self.bounds)),
            "limit": 32,
        }
        if period:
            params.update(
                datetime=period["start"] + "T00:00:00Z/" + period["end"] + "T23:59:59Z"
            )
        endpoint = PC + "/api/stac/v1/search"
        if earth_search:
            if collection != DEM:
                raise Missing("Unsupported terrain collection")
            endpoint = "https://earth-search.aws.element84.com/v1/search"
        result = []
        for _ in range(2):
            data = self.get(endpoint, params)
            result.extend(
                item
                for item in data["features"]
                if item["collection"] == collection
                and item["properties"].get("datetime")
                and (
                    not period
                    or period["start"] <= item["properties"]["datetime"][:10] <= period["end"]
                )
            )
            token = data.get("context", {}).get("next")
            if not token:
                # Never follow a catalogue-supplied URL. Reuse only its pagination token.
                for link in data.get("links", []):
                    if link.get("rel") == "next":
                        token = parse_qs(urlsplit(link["href"]).query).get("token", [None])[0]
                        break
            if not token:
                break
            params["token"] = token
        return sorted(
            result, key=lambda item: (item["properties"].get("eo:cloud_cover", 0), item["id"])
        )

    def band(self, url, collection, grid, nearest):
        if os.getenv("OFFLINE") == "1":
            raise Missing("Offline mode enabled")
        account, container = check_asset(collection, url)
        with self.lock:
            if collection not in self.tokens:
                public(urlsplit(url).hostname)
                self.tokens[collection] = self.get(
                    f"{PC}/api/sas/v1/token/{account}/{container}", {}
                )["token"].lstrip("?")
        return self._read_window(url + "?" + self.tokens[collection], grid, nearest)

    def terrain_tile(self, item, grid):
        """Read an anonymous GLO-30 COG only from the catalogue's public bucket."""
        if os.getenv("OFFLINE") == "1":
            raise Missing("Offline mode enabled")
        tile = item["id"]
        if item["collection"] != DEM or not re.fullmatch(
            r"Copernicus_DSM_COG_10_[NS][0-9]{2}_00_[EW][0-9]{3}_00_DEM", tile
        ):
            raise Missing("Unexpected terrain item")
        key = f"{tile}/{tile}.tif"
        if item["assets"]["data"]["href"] != "s3://copernicus-dem-30m/" + key:
            raise Missing("Unexpected terrain bucket")
        host = "copernicus-dem-30m.s3.eu-central-1.amazonaws.com"
        public(host)
        pixels = self._read_window("https://" + host + "/" + key, grid, False)
        source = evidence(
            "Element 84 Earth Search / AWS",
            DEM,
            tile,
            item["properties"]["datetime"],
            ["data"],
            "terrain",
            *SOURCES[DEM][2:],
        )
        return {"data": pixels}, source

    def _read_window(self, url, grid, nearest):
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
            rio.open(url, driver="GTiff") as src,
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

    def scene(self, item, role, grid, names):
        collection = item["collection"]
        props = item["properties"]
        aliases = BAND_ASSETS.get(collection, {})
        qa = (
            ["SCL"]
            if collection == S2
            else ["qa_pixel", "qa_radsat"]
            if collection == LS
            else []
        )
        keys = {band_name: aliases.get(band_name, band_name) for band_name in names + qa}

        if collection == S1:
            asset = item["assets"]["vv"]
            meta = asset.get("raster:bands", [{}])[0]
            if "gamma naught" not in asset.get("description", "").lower() or str(
                meta.get("unit", "linear")
            ).lower() not in ("linear", "power", "1"):
                raise Missing("Unverified VV calibration or unit")

        def read(band_name):
            asset = item["assets"][keys[band_name]]
            pixels = self.band(
                asset["href"], collection, grid, band_name in qa or collection == GSW
            )
            return (
                scaled(pixels, asset, collection, props)
                if qa and band_name not in qa
                else pixels
            )

        with ThreadPoolExecutor(4) as pool:
            bands = dict(zip(keys, pool.map(read, keys)))
        valid = quality(bands, collection) if qa else np.isfinite(bands[names[0]])
        arrays = {band_name: np.where(valid, bands[band_name], np.nan) for band_name in names}
        source = evidence(
            "Microsoft Planetary Computer",
            collection,
            item["id"],
            props["datetime"],
            list(keys.values()),
            role,
            *SOURCES[collection][2:],
        )
        return arrays, source

    def rainfall(self, day):
        capture = date.fromisoformat(day)
        expected = [str(capture - timedelta(days=offset)) for offset in range(7, 0, -1)]
        params = {
            "latitude": self.point.y,
            "longitude": self.point.x,
            "start_date": expected[0],
            "end_date": expected[-1],
            "daily": "precipitation_sum",
            "models": "era5",
            "timezone": "UTC",
        }
        res = self.get(RAIN, params)
        values = res["daily"]["precipitation_sum"]
        if (
            len(values) != 7
            or res["daily"]["time"] != expected
            or any(value is None or not math.isfinite(value) or value < 0 for value in values)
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
            "request": params,
            "daily_mm": values,
        }
