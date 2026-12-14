# GeoSense · Satellite change analysis

A change in a satellite image can reflect cloud cover, season, rainfall or the feature itself. GeoSense compares observations on the same ground, shows the imagery behind the measurement and flags comparisons that need review.

## Run the viewer

Use Docker Compose v2 with Linux containers, four CPUs and 16 GiB RAM. The first build needs internet access. No GPU, API key or language model is required.

```sh
docker compose up -d --build --wait
```

Open [GeoSense](http://127.0.0.1:8000). Choose **Load water example**, **Preview area**, then **Run analysis**. Compare the median satellite band with the derived mask using **Display**. Open **Evidence** for item IDs, dates and attribution. The [demo](submission/demo.webm) runs locally.

**For recent observations**, ask “What is the latest water area?” The service searches back 45 days and compares with 365 days earlier. Check actual acquisition dates. Clouds, revisit schedules and catalogue publication delay the newest usable observation.

**For offline review**, start the already built service with `OFFLINE=1` in the shell or a local `.env`. Open **Saved development runs** for the three recorded examples. The map, reports and downloads use the local server. New satellite requests without data return review flags.

## API

The [health check](http://127.0.0.1:8000/health), [OpenAPI definition](http://127.0.0.1:8000/openapi.json) and [canonical schemas](schemas/) describe the service. These examples use a POSIX shell.

```sh
curl -H 'Content-Type: application/json' -d '{"location":[45.01,10.01],"radius_m":1000}' http://127.0.0.1:8000/sites
curl -H 'Content-Type: application/json' -d '{"site_id":"dev_site_002","question":"Has water extent changed here since 2020?"}' http://127.0.0.1:8000/ask
curl http://127.0.0.1:8000/sites/dev_site_002/indicators
curl http://127.0.0.1:8000/sites/dev_site_002/evidence
```

Use one of `location` or `site_id`. Coordinate pairs take latitude first. GeoJSON and WKT use longitude first. Points default to 500 m or the manifest radius and accept 50–5,000 m. Supply `period_before` and `period_after` as years or ISO date ranges with shared calendar months. An event date selects adjacent years. Without dates, the default uses the last two complete years within the manifest end.

An excerpt of `values.water` from a live development run, rounded for readability, illustrates why the absolute uncertainty matters.

```json
{"before":0.08,"after":0.6,"difference":0.52,"unit":"ha","uncertainty":0.82,"scene_count":[3,3],"status":"within sensitivity"}
```

The increase falls within sensitivity. Its direction remains unresolved. Keep the full response for a specific run. Both site GET routes return the latest result and accept `?question_id=` to reject stale reads. The response includes `X-Site-ID` and `X-Analysis-Cache`. GET `/artifacts/{name}` downloads a content-addressed file. GET `/reports` reads saved runs. GET `/example` returns a sample input only.

## Architecture and workflow

```mermaid
flowchart LR
    UI[React and Leaflet] --> API[FastAPI]
    API --> Plan[Validate geometry and dates]
    Plan --> Fetch[STAC and river records]
    Fetch --> Grid[Mask and align rasters]
    Grid --> Measure[Indicators and reaches]
    Measure --> Review[Evidence and uncertainty]
    Review --> API
    API --> Store[(SQLite and artifacts)]
    UI -->|Saved runs| Reports[Bundled outputs]
```

1. [Geometry](src/geosense/geometry.py) projects the area into local UTM. [Planning](src/geosense/planning.py) interprets the question using rules. Explicit dates take precedence.
2. [Observations](src/geosense/observations.py) selects up to three matching month pairs, favoring local summer for full years. It masks poor observations, mosaics tiles by acquisition day and takes per-pixel medians. Sentinel-2 uses 20 m grids. Landsat and radar use 30 m.
3. [Analysis](src/geosense/analysis.py) measures common valid pixels and converts projected area to hectares. [Service](src/geosense/service.py) combines measurements with rainfall, confidence and traceable source records.

| Indicator | Method using D(a,b) = (a − b) / (a + b) |
| --- | --- |
| Water | MNDWI = D(green, SWIR1) > 0 |
| Vegetation | Mean NDVI = D(NIR, red) |
| Bare or built land | NDBI = D(SWIR1, NIR) > 0 outside water with NDVI < 0.3 |
| Burn candidates | Baseline minus follow-up D(NIR, SWIR2) > 0.1. The self-reference baseline is zero. |
| Turbidity and chlorophyll | Water-only D(red, green) and D(red edge, red). Both are uncalibrated proxies. |
| Flood proxy | Matched Sentinel-1 RTC orbits, median-filtered VV below −17 dB, JRC water occurrence below 90% and terrain slope below 0.15 |

The [method note](submission/method-note.pdf) gives quality masks, thresholds and failure cases. Sensitivity uses scene spread, threshold shifts and spatial variability. Confidence bands are heuristic. Missing observations, sparse dates or incompatible hydrology trigger review.

[River analysis](src/geosense/river.py) queries mapped European waterways and Sandre records, directs channels using DEM elevation, stops at ambiguous junctions and compares 60 m corridors on each side. Wetted width is a proxy. A water path requires connected pixels. Neither inventory edits nor changing water area establish physical removal. Independently reviewed observations may be supplied in `data/reviewed_observations.geojson` following [review.py](src/geosense/review.py). Neither supplied river question established a removal date or causal effect.

## Configuration and operations

Live requests disclose public study bounds and dates to providers. [Source terms](docs/DATA_AND_LICENSES.md) cover Planetary Computer Sentinel and Landsat, JRC, Copernicus DEM via Earth Search or Planetary Computer, ERA5 via Open-Meteo, OpenStreetMap, Sandre and Natural Earth. See [library licences](docs/LIBRARIES.md).

| Setting | Default | Effect |
| --- | --- | --- |
| OFFLINE / ENABLE_OVERPASS | 0 / 0 | Block provider calls / opt into map history where permitted |
| MAX_SCENES_PER_PERIOD | 3 | Date limit from 1 to 6 |
| MAX_AREA_KM2 / MAX_PIXELS | 100 / 500000 | Area and raster limits |
| ANALYSIS_TIMEOUT_SECONDS | 150 | Provider work budget. In-flight reads can run longer. |
| CACHE_DIR | .local or /store in Docker | SQLite and derived files |

The server admits two analyses at a time. Eligible change results expire after 15 minutes. On one constrained Docker run an unseen vegetation request took 67.906 s cold and 0.063 s cached. Network conditions vary. If requests time out, reduce the area or choose shorter matching seasons. Check `docker compose logs api` for startup failures. Stop with `docker compose down`. The named volume retains results and artifacts. Monitor disk usage.

## Development and release

Use Python 3.12 in an activated environment outside the repository and Node 24. The TypeScript build produces the static viewer that FastAPI serves. Run these commands from the root.

```sh
python -m pip install -r requirements/dev.txt
npm ci --prefix frontend --ignore-scripts
npm run build --prefix frontend
python -B scripts/check.py
python -B -m uvicorn geosense.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Use either Docker or local Uvicorn on port 8000. With Chrome installed, run `python -B scripts/browser.py` against the service. Set `PYTHONPATH=src` for the following release tools, using `export PYTHONPATH=src` or `$env:PYTHONPATH='src'` in PowerShell.

```sh
python -B scripts/benchmark.py
python -B scripts/benchmark.py --refresh --directory .local/candidate
python -B scripts/package.py
```

The first command checks saved outputs. The second queries providers into a separate directory. Inspect the evidence before promoting a candidate. Run the [security checks](docs/SECURITY_COMMANDS.md) and the test suite before packaging a clean commit. The ZIP includes a checksum manifest and Git bundle.

| Path | Contents |
| --- | --- |
| src/geosense, frontend/src | Python API, science and React viewer |
| data, schemas, examples, challenge | Official inputs, contracts, examples and reference materials |
| tests, scripts, requirements | Automated checks, release tools and pinned dependencies |
| outputs, submission | Saved measurements, evidence, media and method note. Media move to the ZIP root. |
| docs | Source terms, library inventory and security guidance |

See the [technical audit](PROJECT_AUDIT.md) for the 68 checks, benchmark gaps and remaining limitations.
