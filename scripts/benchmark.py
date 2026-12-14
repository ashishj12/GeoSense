import hashlib
import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from geosense.artifacts import atomic
from geosense.main import app, validators


def verify(rows):
    questions = [
        json.loads(line)
        for line in Path("data/development_questions.jsonl")
        .read_text(encoding="utf8")
        .splitlines()
        if line.strip()
    ]
    ids = [r["question_id"] for r in rows]
    if len(ids) != len(set(ids)) or sorted(ids) != sorted(
        q["question_id"] for q in questions
    ):
        raise ValueError("Question coverage")
    for row in rows:
        validators["answer"].validate(row)
        refs = {e["evidence_id"] for e in row["evidence"]}
        for m in row["values"].values():
            if "before" not in m:
                continue
            if not m["evidence_ids"] or not set(m["evidence_ids"]) <= refs:
                raise ValueError("Unlinked measurement")
            for f in m["artifacts"].values():
                if (
                    hashlib.sha256((Path("outputs") / f).read_bytes()).hexdigest()
                    != f.split(".")[0]
                ):
                    raise ValueError("Corrupt output")


if __name__ == "__main__":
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
                atomic(Path("outputs") / name, res.content)
    verify(rows)
    for key, entries in [("answers", rows), ("evidence", ev.values())]:
        atomic(
            Path("outputs") / (key + ".jsonl"),
            "".join(json.dumps(r, allow_nan=False) + "\n" for r in entries).encode(),
        )
