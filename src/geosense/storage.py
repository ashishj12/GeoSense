"""Persist registered sites and latest answers separately from the expiring cache."""
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path


def db(root: Path) -> sqlite3.Connection:
    root.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(root / "geosense.sqlite", timeout=5)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, body TEXT, created REAL)"
    )
    return conn


def get(root: Path, key: str, ttl: int | None = None) -> dict | None:
    with closing(db(root)) as conn, conn:
        row = conn.execute(
            "SELECT body,created FROM records WHERE id=?", (key,)
        ).fetchone()
        if row and (ttl is None or time.time() - row[1] < ttl):
            return json.loads(row[0])


def put(root: Path, key: str, obj: dict) -> None:
    with closing(db(root)) as conn, conn:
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
