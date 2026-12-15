import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = [sys.executable, "-B", "-m"]
# Keep the supplied challenge tests byte-for-byte intact while running them with pytest.
ORGANIZER_TESTS = {"test_contract.py", "test_pack_integrity.py"}
AUTHORED = [
    "src",
    "scripts",
    *[
        str(path.relative_to(ROOT))
        for path in sorted((ROOT / "tests").glob("*.py"))
        if path.name not in ORGANIZER_TESTS
    ],
]


def run(*command):
    print(">", *command, flush=True)
    subprocess.run(
        command,
        cwd=ROOT,
        check=True,
        env={
            **os.environ,
            "PYTHONPATH": str(ROOT / "src"),
            "OFFLINE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        },
    )


def check():
    npm = "npm.cmd" if os.name == "nt" else "npm"
    run(*PYTHON, "ruff", "check", "--no-cache", *AUTHORED)
    run(*PYTHON, "ruff", "format", "--check", "--no-cache", *AUTHORED)
    with tempfile.TemporaryDirectory(prefix="geo-tests-") as temp:
        run(*PYTHON, "pytest", "-q", "--basetemp", str(Path(temp) / "work"))
    run(
        sys.executable,
        "-B",
        "challenge/evaluation/validate_submission.py",
        "--submission",
        "outputs/answers.jsonl",
    )
    run(sys.executable, "-B", "scripts/benchmark.py")
    run(npm, "--prefix", "frontend", "run", "check")
    run(npm, "--prefix", "frontend", "run", "build")


if __name__ == "__main__":
    check()
