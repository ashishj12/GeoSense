import hashlib
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from benchmark import verify_outputs


def git(*args):
    return subprocess.check_output(["git", *args])


def checked(name):
    path = PurePosixPath(name)
    forbidden = {
        ".git",
        "venv",
        ".venv",
        "node_modules",
        "dist",
        "__pycache__",
        ".pytest_cache",
        ".local",
        "scan-reports",
        ".ruff_cache",
        ".aws",
        ".codex",
        "trivy.yaml",
        ".semgrepignore",
        "opengrep-results.json",
        "trivy-results.json",
    }
    if (
        path.is_absolute()
        or ".." in path.parts
        or "\\" in name
        or ":" in name
        or forbidden.intersection(path.parts)
    ):
        raise ValueError(name)
    if (
        path.suffix.lower()
        in {".pem", ".key", ".pyo", ".pyc", ".db", ".sqlite", ".pfx", ".zip"}
        or path.name.startswith(".env")
        and path.name != ".env.example"
    ):
        raise ValueError(name)
    if path.parts[0] in (
        "data",
        "sites",
        "docs",
        "examples",
    ) and path.suffix.lower() not in (
        ".json",
        ".jsonl",
        ".geojson",
        ".md",
        ".txt",
        ".pdf",
        ".png",
    ):
        raise ValueError(name)
    return path


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def package():
    if git("status", "--porcelain", "--untracked-files=no").strip():
        raise ValueError("Commit source changes before packaging")
    revision = git("rev-parse", "--short", "HEAD").decode().strip()
    target = Path.cwd().parent / ("GeoSense-" + revision + ".zip")
    stage = Path(tempfile.mkdtemp(prefix="geosense-check-"))
    verify_outputs()
    manifest = []
    history = stage / "history.bundle"
    git("bundle", "create", str(history), "HEAD")
    git("bundle", "verify", str(history))
    names = git("ls-files", "-z").decode().strip("\0").split("\0")
    names = [name for name in names if name not in {"SUBMISSION.sha256", "history.bundle"}]
    with zipfile.ZipFile(
        target, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=7
    ) as archive:
        for name in [*names, "history.bundle"]:
            if name.startswith(".agents/") or name in {
                "AGENTS.md",
                "docs/CODEX_MASTER_PROMPT_V3.md",
                "docs/FRONTEND_DESIGN.md",
            }:
                continue
            checked(name)
            p = history if name == "history.bundle" else Path(name)
            if p.is_symlink() or (p != history and not p.resolve().is_relative_to(Path.cwd())):
                raise ValueError(name)
            raw = p.read_bytes()
            if re.search(
                rb"-----BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY-----|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30}|[?&]sig=[A-Za-z0-9%]{12,}",
                raw,
            ):
                raise ValueError("Potential credential in " + name)
            # Topcoder expects the demo and method note alongside compose.yaml.
            name = name.removeprefix("submission/")
            checked(name)
            if name == "README.md":
                raw = raw.replace(b"](submission/", b"](")
            archive.writestr(name, raw)
            manifest.append(checksum(raw) + "  " + name)
        archive.writestr("SUBMISSION.sha256", "\n".join(manifest) + "\n")
    dest = stage / "extracted"
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() or len(set(archive.namelist())) != len(archive.namelist()):
            raise ValueError("Zip integrity")
        for name in archive.namelist():
            checked(name)
        archive.extractall(dest)
    entries = (dest / "SUBMISSION.sha256").read_text().splitlines()
    if sorted(line.split("  ", 1)[1] for line in entries) != sorted(
        p.relative_to(dest).as_posix()
        for p in dest.rglob("*")
        if p.is_file() and p.name != "SUBMISSION.sha256"
    ):
        raise ValueError("Manifest coverage")
    for line in entries:
        h, name = line.split("  ", 1)
        if checksum((dest / name).read_bytes()) != h:
            raise ValueError(name)
    for name in (
        "compose.yaml",
        "Dockerfile",
        "method-note.pdf",
        "demo.webm",
        "demo-video-link.txt",
        "challenge/evaluation/validate_submission.py",
        "data/development_questions.jsonl",
        "data/reviewed_observations.geojson",
        "data/development_sites.json",
        "schemas/answer.schema.json",
    ):
        if not (dest / name).is_file():
            raise ValueError(name)
    print(
        target,
        checksum(target.read_bytes()),
        target.stat().st_size,
        len(manifest) + 1,
        flush=True,
    )
    print(dest, flush=True)
    os.chdir(dest)
    os.environ["PYTHONPATH"] = str(dest / "src")
    subprocess.run([sys.executable, "-B", "scripts/benchmark.py"], check=True)
    subprocess.run(
        [
            sys.executable,
            "-B",
            "challenge/evaluation/validate_submission.py",
            "--submission",
            "outputs/answers.jsonl",
        ],
        check=True,
    )
    subprocess.run(["docker", "compose", "config", "--quiet"], check=True)

    subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "pytest",
            "-o",
            "addopts=-p no:cacheprovider",
            "--basetemp",
            str(stage / "pytest"),
            "-q",
        ],
        check=True,
    )


if __name__ == "__main__":
    package()
