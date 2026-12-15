# GeoSense · Satellite change analysis

A change in a satellite image can reflect cloud cover, season, rainfall or the feature itself. GeoSense compares observations on the same ground, shows the imagery behind the measurement and flags comparisons that need review.

## Run the viewer

Use Docker Compose v2 with Linux containers, four CPUs and 16 GiB RAM. The first build needs internet access. No GPU, API key or language model is required.

```sh
docker compose up -d --build --wait
```

Open [GeoSense](http://127.0.0.1:8000). Choose **Load water example**, **Preview area**, then **Run analysis**. Compare the median satellite band with the derived mask using **Display**. Open **Evidence** for item IDs, dates and attribution. The [demo](demo.webm) runs locally.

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
2. [Observations](src/geosense/observations.py) tries each matching calendar month until both periods have usable observations or the time budget runs low, favoring local summer for full years. It masks poor observations, mosaics tiles by acquisition day and takes per-pixel medians. Sentinel-2 uses 20 m grids. Landsat and radar use 30 m.
3. [Analysis](src/geosense/analysis.py) measures common valid pixels and converts projected area to hectares. [Service](src/geosense/service.py) combines measurements with rainfall, confidence and traceable source records.

| Indicator | Method using D(a,b) = (a − b) / (a + b) |
| --- | --- |
| Water | MNDWI = D(green, SWIR1) > 0 |
| Vegetation | Mean NDVI = D(NIR, red) |
| Bare or built land | NDBI = D(SWIR1, NIR) > 0 outside water with NDVI < 0.3 |
| Burn candidates | Baseline minus follow-up D(NIR, SWIR2) > 0.1. The self-reference baseline is zero. |
| Turbidity and chlorophyll | Water-only D(red, green) and D(red edge, red). Both are uncalibrated proxies. |
| Flood proxy | Matched Sentinel-1 RTC orbits, median-filtered VV below −17 dB, JRC water occurrence below 90% and terrain slope below 0.15 |

The [method note](method-note.pdf) gives quality masks, thresholds and failure cases. Sensitivity uses scene spread, threshold shifts and spatial variability. Confidence bands are heuristic. Missing observations, sparse dates or incompatible hydrology trigger review.

### Reading a result

Both periods use the same finite pixels. The service reports their count, hectares and fraction of the area. A value of zero requires usable observations. Missing coverage has no measurement. For water-quality proxies the footprint is restricted to water in both periods. Normalized differences require nonnegative reflectance and a denominator above 0.000001. Areas use the UTM affine determinant and whole pixel centers. A zero baseline has no percentage change.

Sentinel-2 keeps SCL vegetation, bare land and water. Landsat rejects fill, cloud, cirrus, shadow, snow and saturated pixels. Source metadata controls scaling. Fallback factors are 0.0001 for Sentinel-2 with an offset of -0.1 from processing baseline 04.00 and 0.0000275 with offset -0.2 for Landsat. The red-edge proxy requires Sentinel-2. Positive RTC VV power is converted using 10 log10 and filtered over 3 by 3 cells.

Zero is the equal-band boundary for water and built land. The NDVI screen limits vegetation confusion. A 0.1 NBR decline screens for disturbance. Low radar return can indicate smooth water, but terrain shadows can look similar. The slope and permanent-water masks reduce this ambiguity. None of these thresholds is locally calibrated. Sensitivity tests shift index thresholds by 0.05 and radar by 2 dB. Spatial variation and acquisition spread also contribute.

Dates need 70% valid coverage. One additional matched month may replace a sparse pair if the budget permits. Fewer than three dates on either side or fewer than nine common pixels triggers review. The pixel minimum flags footprints smaller than a 3 by 3 neighborhood in area. High confidence requires at least 90% coverage and differences exceeding twice sensitivity for all measured indicators, subject to the review gates. This is a heuristic.

### River analysis

[River tracing](src/geosense/river.py) uses mapped waterways, French Sandre records, Global Dam Watch candidates and [reviewed records](data/reviewed_observations.geojson). The nearest eligible channel must be within 50 m. Unbranched segments are joined before testing a 2 m minimum DEM drop. Tracing stops at junctions. Opposite 60 m corridors exclude overlap. Dividing wetted area by mapped length gives a width proxy. Water paths must cross the snap neighborhood and both endpoint neighborhoods.

Read values.physical_barrier separately from barrier_status. The first describes the reviewed event. The second also requires comparable water and radar observations, timing, directed reaches and water-path support. ERA5 rainfall totals cover the seven days preceding the middle acquisition in each period. A difference above the larger of 5 mm and 25% of the larger sum triggers review. Rainfall cannot establish discharge or causation. A map deletion cannot establish physical removal.

The evidence array links each measurement to catalog items. For rainfall the reproducible query is the item reference and capture_date is the last daily sample. Document dates identify publications. The event interval may be narrower when a source explicitly reports work years. The downloadable COG represents signed change. GeoJSON records the gain or loss footprint, PNGs show measured bands or classified outputs, and JSON sidecars record the grid, acquisitions and layer hashes.

## Configuration and operations

Live requests disclose public study bounds and dates to providers. [Source terms](docs/DATA_AND_LICENSES.md) cover Planetary Computer Sentinel and Landsat, JRC, Copernicus DEM via Earth Search or Planetary Computer, ERA5 via Open-Meteo, OpenStreetMap, Sandre and Natural Earth. See [library licences](docs/LIBRARIES.md).

| Setting | Default | Effect |
| --- | --- | --- |
| OFFLINE / ENABLE_OVERPASS | 0 / 0 | Block provider calls / opt into map history where permitted |
| MAX_SCENES_PER_PERIOD | 3 | Date limit from 1 to 6 |
| MAX_AREA_KM2 / MAX_PIXELS | 100 / 500000 | Area and raster limits |
| ANALYSIS_TIMEOUT_SECONDS | 150 | Provider work budget. In-flight reads can run longer. |
| CACHE_DIR | .local or /store in Docker | SQLite and derived files |

Keep the viewer on loopback. No authentication or per-user data isolation is provided. Do not put credentials in questions or locations. Provider calls use restricted HTTPS hosts and temporary signing tokens. Cache storage is local and unencrypted. Check the [security review](docs/SECURITY_REVIEW.md) before deployment.

English, Spanish, French and German keywords can select indicators and river questions. Indicator labels and change summaries use those languages. Detailed caveats and some river terms remain in English. Other languages fall back to English. Use explicit ISO dates and indicator names for ambiguous requests.

The server admits two analyses at a time. Eligible change results expire after 15 minutes. On one constrained Docker run an unseen vegetation request took 15.469 s cold and 0.063 s cached. Network conditions vary. If requests time out, reduce the area or choose shorter matching seasons. Check `docker compose logs api` for startup failures. Stop with `docker compose down`. The named volume retains results and artifacts. Monitor disk usage.

## Development and release

Use Python 3.12, Node 24 with npm and Git. Create a virtual environment outside the checkout. Run these commands from the repository root.

**Windows PowerShell**

```powershell
py -3.12 -m venv ..\geosense-env
..\geosense-env\Scripts\Activate.ps1
$env:PYTHONPATH = 'src'
```

If PowerShell blocks npm.ps1, use npm.cmd for the commands below.

**Linux and macOS**

```sh
python3.12 -m venv ../geosense-env
. ../geosense-env/bin/activate
export PYTHONPATH=src
```

**Build and run on either platform**

 The TypeScript build produces the static viewer that FastAPI serves. Run these commands from the root.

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

For an ordinary checkout, python -m pytest runs the development suite. Its scope excludes the organizer archive test, which recursively rejects even local bytecode. The packaging script runs the full suite with bytecode disabled in the extracted archive, alongside the original validator, artifact checks and Compose configuration check. A clean commit is needed because the archive includes HEAD history. Restore it with git clone history.bundle restored from the extracted directory.

The first command checks saved outputs. Use a fresh directory for each refresh so stale files cannot be mistaken for new layers. The second queries providers into a separate directory. Inspect the evidence before promoting a candidate. Run the [security checks](docs/SECURITY_COMMANDS.md) and the test suite before packaging a clean commit. The ZIP includes a checksum manifest and Git bundle.

| Path | Contents |
| --- | --- |
| src/geosense, frontend/src | Python API, science and React viewer |
| data, schemas, examples, challenge | Official inputs, reviewed records, contracts, examples and reference materials |
| tests, scripts, requirements | Automated checks, release tools and pinned dependencies |
| outputs | Saved measurements, evidence and derived layers. The recording and method note live at the root. |
| docs | Source terms, library inventory and security guidance |

See the [technical audit](PROJECT_AUDIT.md) for the 68 checks, benchmark gaps and remaining limitations.

## Test data

The organizer supplied two site definitions and three development questions in data/. The starter includes templates and reference geometries in challenge/. A separate sites/ collection was unavailable. The inventory of reviewed records is separate from the development questions. Saved reports are read through /reports only. Live requests always resolve the supplied geometry and periods.

| Question | Input | What to inspect |
| --- | --- | --- |
| Was the dam removed since 2019? | 48.5786, -1.2336 with 1500 m radius | Vezins publication dates, reported work years, directed reaches and missing observations |
| Was a weir removed since 2020? | 52.844759, -1.617360 with 1300 m radius | Dove Cliff documentary evidence and river review flag |
| Compare vegetation and water between 2020 and 2024 | POINT (10.6065 45.5214) | Source dates and evidence IDs |
| What is the water temperature? | Any valid location | Unsupported request |

For a local PowerShell smoke test after startup, run

```powershell
$body = @{ location = @(45.01,10.01); question = 'Has water extent changed since 2020?' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType application/json -Body $body
```

For named zones, send an array of objects with name and geometry. Each polygon must lie inside the study area and have a unique name. Register with POST /sites and reuse the returned site_id. A one-off radius override does not replace the registered default. The frontend is served by FastAPI from frontend/dist. After editing it, rebuild with npm run build --prefix frontend and reload. No second web server is needed.

Use python -B -m pytest -o "addopts=-p no:cacheprovider" -q to include the organizer integrity check in a clean checkout. It checks the whole tree for prohibited caches. Use a virtual environment outside the repository. If downloads fail, check provider access and the acquisition dates. A 409 means another analysis replaced the latest result for that site. A 429 means both worker slots are busy. Retry after a request finishes.
