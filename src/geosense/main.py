import json
import logging
import os
import re
import sqlite3
import threading
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from . import storage
from .contracts import digest, schemas, sites, validators
from .geometry import resolve
from .planning import plan
from .provider import SOURCE_ERRORS
from .service import analyse

app = FastAPI(docs_url=None, redoc_url=None)
root = Path(os.getenv("CACHE_DIR", ".local"))
slots = threading.BoundedSemaphore(2)
locks = [threading.Lock() for _ in range(32)]


def lookup(site_id):
    return storage.get(root, "site:" + site_id)


@app.middleware("http")
async def protect(request, call_next):
    request_id = uuid.uuid4().hex
    try:
        response = await call_next(request)
    except (sqlite3.Error, RuntimeError, *SOURCE_ERRORS) as exc:
        logging.getLogger(__name__).error(
            "Request %s failed (%s)", request_id, type(exc).__name__
        )
        response = JSONResponse({"detail": "Unable to complete request"}, 500)
    response.headers.update(
        {
            "X-Request-ID": request_id,
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
        }
    )
    return response


async def body(request):
    mime = request.headers.get("content-type", "").partition(";")[0].lower()
    if mime and mime != "application/json":
        raise HTTPException(415, "Use application/json")
    raw = bytearray()
    async for part in request.stream():
        raw.extend(part)
        if len(raw) > 100000:
            raise HTTPException(413, "Request exceeds 100 kB")
    try:
        obj = json.loads(raw)
        json.dumps(obj, allow_nan=False, ensure_ascii=False).encode()
        if isinstance(obj, dict):
            return obj
    except (ValueError, RecursionError):
        pass
    raise HTTPException(422, "Expected a finite JSON object")


def prepare(payload):
    try:
        site = resolve(payload, lookup)
        options = plan(payload, site)
    except HTTPException:
        raise
    except SOURCE_ERRORS:
        raise HTTPException(422, "Check coordinates, zones and ISO date ranges") from None
    storage.put(root, "site:" + site["site_id"], site)
    return site, options


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/sites")
async def register(request: Request):
    payload = await body(request)
    payload.setdefault("question", "Register site")
    return (await run_in_threadpool(prepare, payload))[0]


def run(payload):
    if not slots.acquire(False):
        raise HTTPException(429, "Two analyses active. Try again shortly.")
    try:
        site, options = prepare(payload)
        site_id = site["site_id"]
        key = "cache:" + digest(
            [
                "v1.3",
                site,
                options,
                payload["question"],
                os.getenv("ENABLE_OVERPASS"),
                os.getenv("MAX_SCENES_PER_PERIOD"),
                os.getenv("OFFLINE"),
            ]
        )
        with locks[int(key[-2:], 16) % len(locks)]:
            result = storage.get(root, key, 900)
            fresh = result is None
            if fresh:
                result = analyse(site, options, payload["question"], root)
            result.update(
                question_id=payload.get("question_id", str(uuid.uuid4())),
                question=payload["question"],
            )
            validators["answer"].validate(result)
            if (
                fresh
                and result["analysis_type"] == "change"
                and result["values"]
                and not result["needs_review"]
            ):
                storage.put(root, key, result)
            storage.put(root, "latest:" + site_id, result)
            return JSONResponse(result, headers={"X-Site-ID": site_id})
    finally:
        slots.release()


def contract():
    schema = json.loads(json.dumps(schemas["answer"]))
    schema["properties"]["evidence"]["items"] = schemas["evidence"]

    def content(obj):
        return {"application/json": {"schema": obj}}

    return {
        "requestBody": {"required": True, "content": content(schemas["question"])},
        "responses": {"200": {"description": "Analysis", "content": content(schema)}},
    }


@app.post("/ask", openapi_extra=contract())
async def ask(request: Request):
    return await run_in_threadpool(run, await body(request))


def latest(site_id):
    if site_id not in sites and not lookup(site_id):
        raise HTTPException(404, "Unknown site")
    return storage.get(root, "latest:" + site_id) or {}


@app.get("/sites/{site_id}/indicators")
def indicators(site_id: str):
    return [
        dict(name=k, **v) for k, v in latest(site_id).get("values", {}).items() if "before" in v
    ]


@app.get("/sites/{site_id}/evidence")
def evidence(site_id: str):
    return latest(site_id).get("evidence", [])


@app.get("/artifacts/{name}")
def artifact(name: str):
    if not re.fullmatch(r"[0-9a-f]{64}\.(tif|png|geojson|json)", name):
        raise HTTPException(404, "Unknown artifact")
    path = root / name
    if not path.is_file():
        path = Path("outputs") / name
    if not path.is_file() or path.is_symlink():
        raise HTTPException(404, "Unknown artifact")
    return FileResponse(
        path,
        media_type={
            "tif": "image/tiff",
            "png": "image/png",
            "json": "application/json",
            "geojson": "application/geo+json",
        }[name.split(".")[-1]],
    )


@app.get("/reports")
def reports():
    path = Path("outputs/answers.jsonl")
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf8").splitlines()
        if line.strip()
    ]


if Path("frontend/dist").is_dir():
    app.mount("/", StaticFiles(directory="frontend/dist", html=True))
