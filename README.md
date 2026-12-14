# GeoSense · Satellite change analysis

Run `docker compose up --build` from this directory. Open [the viewer](http://127.0.0.1:8000/) or [health](http://127.0.0.1:8000/health). Use Docker Compose v2 with Linux containers, 4 CPUs and 16 GB RAM. The first build needs access to Docker Hub, Chainguard’s public Wolfi registry and package repository, PyPI and npm. No GPU, account, key or model is required. Stop with `docker compose down`. The named store survives restarts.

## Review in five minutes

1. Select **Load water example**, preview the area and run it. The example fills in the question and location. A new analysis queries remote providers unless a recent eligible result is cached.
2. Inspect the dates, sensitivity, chips and evidence. The example's small positive change was within sensitivity. A zero measured area means no qualifying pixels in the supported footprint. No observations means no measurement.
3. Use **Saved development runs** to inspect the bundled dated outputs independently of the live API. For air-gapped review after building, set OFFLINE=1 in the shell and restart Compose. A new request in that mode returns a reviewable lack of evidence. All viewer assets are served locally. Refreshing the page requires the local server.
4. Enter another location and ask "What is the latest water area?" for a rolling comparison. The API processes requests on demand. Satellite acquisitions are periodic and publication can lag. It does not stream live video. Clicking the map fills coordinates. High zoom uses a local grid.
5. [Play the local demo](./demo.webm) or inspect [the three-page method note](./method-note.pdf). The demo is a silent recording of the running app including health, a water analysis, source records, invalid input, review and a saved run. The link file is relative to the ZIP. No hosted URL is supplied.

## API

```bash
curl -H 'Content-Type: application/json' -d '{"location":[45.01,10.01],"radius_m":1000}' http://127.0.0.1:8000/sites
curl -H 'Content-Type: application/json' -d '{"site_id":"dev_site_001","question":"Compare upstream and downstream water since 2020."}' http://127.0.0.1:8000/ask
curl http://127.0.0.1:8000/sites/dev_site_001/indicators
curl http://127.0.0.1:8000/sites/dev_site_001/evidence
```

Use one of location or site_id. Decimal pairs, arrays and hemisphere or DMS strings use latitude first. GeoJSON Point, Polygon, MultiPolygon and Feature, and WKT use longitude first. Use named zones with name and polygon geometry inside the area. Up to 16 zones. Radius is 50-5000 m, default 500 m or manifest default. POST /sites returns area, ring, original location, zones and site_id. POST /ask accepts canonical fields, returns the answer directly and identifies the site in X-Site-ID. GET routes read the latest persisted analysis for that identifier. GET /artifacts/{name} uses SHA-256 filenames. GET /reports returns the saved runs only. See /openapi.json and [canonical contracts](schemas/).

Dates accept a year, ISO day, start/end ISO range or object with start and end. Explicit period fields override inference. Use matching months. "Since 2020" compares the preceding year with the latest complete year, capped by the manifest end. The default compares the last two complete years. "After 2019" starts with 2019. Event dates use adjacent years. "Latest" compares a 45-day lookback with one year earlier. Available imagery and selected dates determine the measurements. Use water, flood, vegetation, built, burn, turbidity and chlorophyll as indicator names. English and basic Spanish summaries use deterministic rules. Technical caveats remain in English.

## Interpretation

The [method note](method-note.pdf) details selection, masking, common UTM grids, formulas, thresholds and confidence. The implementation uses Microsoft Planetary Computer Sentinel-2 L2A, Sentinel-1 RTC, Landsat C2 L2, JRC occurrence and Copernicus DEM. It also queries Open-Meteo ERA5, Sandre ROE and an Esri OSM waterway layer covering Europe. See [data terms](DATA_AND_LICENSES.md) and [dependencies](LIBRARIES.md).

D(a,b) = (a-b)/(a+b). Water uses D(green,SWIR1)>0, vegetation averages D(NIR,red), built uses D(SWIR1,NIR)>0 excluding water and NDVI >=0.3. Burn candidates exceed 0.1 pre minus post D(NIR,SWIR2). The pre self-reference for burn is zero. Water-only D(red,green) and D(red edge,red) are relative indices. Radar uses median-filtered VV below -17 dB excluding >=90% permanent water and terrain slopes >=0.15. Areas are hectares. Dates used are unique observation days. Uncertainty is a sensitivity estimate. The output directory deduplicates identical files, including empty change polygon collections. Positive change means after minus before.

The two river questions resolved neither a supported snap within 50 m nor independent removal timing. Their results refer to the whole study area. Missing reaches, flat terrain, narrow channels and unmatched rainfall preclude firm conclusions. Summer composites may miss floods. The DEM slope screen is approximate. Orbit matching does not guarantee identical incidence angles. The static historical JRC layer can bias earlier dates. Long explicit periods are sampled, not exhaustively searched. Site categories, fixture polygons and sample answers supply no labels. No reviewed removal validation split was delivered.

To supply independent observations, an operator can add a GeoJSON FeatureCollection at data/reviewed_observations.geojson before building. Each feature needs a located geometry and properties object_id, category (presence or river_barrier_removal), reviewed (true), state (Present or Absent), and evidence conforming to the original evidence schema. Include only independently verified dated observations. The service searches within 50 m, rejects ambiguous objects, and uses last old and first new observation dates. Map edits and inventory updates provide context only. No independent dataset ships. No statement of causation is supported.

## Configuration and resources

See .env.example. Compose passes OFFLINE (0), ENABLE_OVERPASS (0), MAX_SCENES_PER_PERIOD (3, capped at 6), MAX_PIXELS (500000), MAX_AREA_KM2 (100) and ANALYSIS_TIMEOUT_SECONDS (150). Overpass and historical snapshots require permission from that service. Leave disabled on blocked networks. Provider hosts are fixed. Live queries disclose study bounds and dates to the listed providers. Use only public locations. Two simultaneous analyses are allowed. The deadline limits new work. An in-flight GDAL operation can outlast it. Use a smaller area or narrower matching windows after a timeout.

CACHE_DIR defaults to .local outside Docker and /store inside it. SQLite stores sites and latest results. Eligible successful change requests cache for 15 minutes by site, dates, question, indicators, language and method configuration. IDs are regenerated or preserved per request. The cache is capped at 128 entries. Latest results and content-addressed artifacts remain until the operator retires the store. Monitor disk space. The viewer uses a 180 s client timeout. Stop waiting does not cancel server work.

Measured host TestClient times on the supplied requests were 28.30 s, 31.97 s and 0.08 s (third warm, 9.73 s in an earlier retrieval). Network conditions vary. No guaranteed latency or ground-truth accuracy claim. See [verification log](IMPLEMENTATION_STATUS.md).

## Local development

Use Python 3.12 in an external virtual environment and Node 24 or a compatible newer version. The following uses a POSIX shell. In PowerShell set $env:PYTHONPATH='src' and $env:PYTHONDONTWRITEBYTECODE='1' instead of export.

```bash
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1
python -m pip install -r requirements.lock
npm ci --prefix frontend --ignore-scripts
npm run build --prefix frontend
python -B -m pytest -p no:cacheprovider -q
python -m ruff check src scripts tests/test_geosense.py tests/test_review.py
python -m uvicorn geosense.main:app --host 127.0.0.1 --port 8000
```

Running `python scripts/benchmark.py` replaces outputs/answers.jsonl and outputs/evidence.jsonl with the current API results. Preserve the shipped results first if offline. Validate with `python evaluation/validate_submission.py --submission outputs/answers.jsonl`. The runner also validates exact ID coverage, evidence references and artifact hashes. `python scripts/supplemental.py` runs extra live diagnostics. With the app running and Chrome installed, `python scripts/browser.py` checks the UI and saves screenshots under .local/screens. To regenerate the recording, install Playwright FFmpeg and run `python scripts/record.py`. The PDF generator is scripts/method.py. See [starter instructions](STARTER_README.md) for the original scaffold. The Compose service runs src/geosense. Original pack checksums document provenance only. The archive has a separate SUBMISSION.sha256 manifest. Use `git clone history.bundle local-history` from an extracted package to inspect the local commits. The working ZIP omits development prompts. History retains the original tracked pack. Run `python scripts/package.py` from a clean development checkout after committing the intended files to create a revision-named archive in the parent folder.
