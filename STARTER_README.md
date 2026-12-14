# Satellite Change Detection Assistant Starter Pack v3

Organizer starter resources for the AI Exponential League challenge. Development records are synthetic format fixtures and must be replaced with reviewed benchmark cases before launch.

The canonical requirements and contracts are defined in [CHALLENGE_SPEC.md](./CHALLENGE_SPEC.md). The starter pack is a development-format fixture, not the release benchmark.

## Contents

- `data/` - synthetic development manifests and questions
- `schemas/` - submission and fixture contracts
- `reference_geometry/` - synthetic GeoJSON fixtures
- `retrieval/` - fixed-host retrieval examples
- `starter_app/` - minimal FastAPI scaffold; it does not implement the challenge analysis
- `evaluation/` and `tests/` - format validation and pack integrity checks
- `docs/` and `organizer_resources/` - release documentation and benchmark preparation guidance

The starter pack is not a complete solution. Participants must implement the challenge API, analysis pipeline, and web viewer.

## Run the scaffold

From this directory:

```bash
docker compose up --build
```

The API is available at `http://127.0.0.1:8000`; `GET /health` is the only implemented endpoint. `POST /ask` intentionally returns `501` until a participant implements the analysis pipeline.

## Validate the pack

```bash
python -m pytest
```

The tests reject generated scanner reports, Python bytecode, and local test caches. Keep these artifacts out of forum uploads.

## Security scan

Run the exact commands in `docs/SECURITY_COMMANDS.md`. Reports are always written to `../scan-reports`, outside this folder. Do not attach reports or other generated artifacts to the starter-pack release.
