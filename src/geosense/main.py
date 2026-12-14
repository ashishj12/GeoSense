import json
import logging
import os
import re
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from .domain import digest, plan, resolve, schemas, sites, validators
from .provider import SOURCE_ERRORS
from .service import analyse

app = FastAPI(docs_url=None, redoc_url=None)
root = Path(os.getenv("CACHE_DIR", ".local"))
slots = threading.BoundedSemaphore(2)
locks = [threading.Lock() for _ in range(32)]


def db():
    root.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(root / "geosense.sqlite", timeout=5)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, body TEXT, created REAL)"
    )
    return conn


def get(key, ttl=None):
    with closing(db()) as conn, conn:
        row = conn.execute(
            "SELECT body,created FROM records WHERE id=?", (key,)
        ).fetchone()
        if row and (ttl is None or time.time() - row[1] < ttl):
            return json.loads(row[0])


def put(key, obj):
    with closing(db()) as conn, conn:
        conn.execute(
            "INSERT OR REPLACE INTO records VALUES(?,?,?)",
            (key, json.dumps(obj, allow_nan=False), time.time()),
        )
        conn.execute(
            "DELETE FROM records WHERE id IN (SELECT id FROM records WHERE id LIKE 'cache:%' ORDER BY created DESC LIMIT -1 OFFSET 128)"
        )
        conn.execute(
            "DELETE FROM records WHERE id LIKE 'cache:%' AND created<?",
            (time.time() - 3600,),
        )


def lookup(sid):
    return get("site:" + sid)


@app.middleware("http")
async def protect(request, call_next):
    rid = uuid.uuid4().hex
    try:
        response = await call_next(request)
    except (sqlite3.Error, RuntimeError, *SOURCE_ERRORS) as exc:
        logging.getLogger(__name__).error(
            "Request %s failed (%s)", rid, type(exc).__name__
        )
        response = JSONResponse({"detail": "Unable to complete request"}, 500)
    response.headers.update(
        {
            "X-Request-ID": rid,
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


def prepare(q):
    try:
        s = resolve(q, lookup)
        options = plan(q, s)
    except HTTPException:
        raise
    except SOURCE_ERRORS:
        raise HTTPException(
            422, "Check coordinates, zones and ISO date ranges"
        ) from None
    put("site:" + s["site_id"], s)
    return s, options


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/sites")
async def register(request: Request):
    q = await body(request)
    q.setdefault("question", "Register site")
    return (await run_in_threadpool(prepare, q))[0]


def run(q):
    if not slots.acquire(False):
        raise HTTPException(429, "Two analyses active. Try again shortly.")
    try:
        s, options = prepare(q)
        sid = s["site_id"]
        key = "cache:" + digest(
            [
                "v1.3",
                s,
                options,
                q["question"],
                os.getenv("ENABLE_OVERPASS"),
                os.getenv("MAX_SCENES_PER_PERIOD"),
                os.getenv("OFFLINE"),
            ]
        )
        with locks[int(key[-2:], 16) % len(locks)]:
            result = get(key, 900)
            if not result:
                result = analyse(s, *options, q["question"], root)
                fresh = True
            else:
                fresh = False
            result.update(
                question_id=q.get("question_id", str(uuid.uuid4())),
                question=q["question"],
            )
            validators["answer"].validate(result)
            if (
                fresh
                and result["analysis_type"] == "change"
                and result["values"]
                and not result["needs_review"]
            ):
                put(key, result)
            put("latest:" + sid, result)
            return JSONResponse(result, headers={"X-Site-ID": sid})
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


def latest(sid):
    if sid not in sites and not lookup(sid):
        raise HTTPException(404, "Unknown site")
    return get("latest:" + sid) or {}


@app.get("/sites/{sid}/indicators")
def indicators(sid: str):
    return [
        dict(name=k, **v)
        for k, v in latest(sid).get("values", {}).items()
        if "before" in v
    ]


@app.get("/sites/{sid}/evidence")
def evidence(sid: str):
    return latest(sid).get("evidence", [])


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
