"""Local schema registry, input validation and stable content identifiers."""
import hashlib
import json
from pathlib import Path

from fastapi import HTTPException
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


schemas = {
    key: read(f"schemas/{key}.schema.json")
    for key in ("question", "answer", "evidence", "site")
}
registry = Registry().with_resource(
    "evidence.schema.json", Resource.from_contents(schemas["evidence"])
)
validators = {
    k: Draft202012Validator(v, registry=registry, format_checker=FormatChecker())
    for k, v in schemas.items()
}
sites = {s["site_id"]: s for s in read("data/development_sites.json")}
for s in sites.values():
    validators["site"].validate(s)


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def require(ok, message="Invalid coordinates or geometry"):
    if not ok:
        raise HTTPException(422, message)
