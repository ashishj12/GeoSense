# GeoSense

Compare satellite observations of the same place across two periods. Each measurement includes the dates, source scenes, usable coverage and an estimate of how sensitive the result is to the method.

## Run locally

Use Docker Compose v2 with Linux containers, 4 CPUs and 16 GB of RAM. The first build downloads public images and dependencies. You don’t need an API key or GPU.

```sh
docker compose up -d --build --wait
```

Open [GeoSense](http://127.0.0.1:8000). Choose **Load water example**, **Preview area**, then **Run analysis**. Open **Evidence** to see which scenes contributed. For an example without provider access, open **Saved development runs**. The [demo](submission/demo.webm) shows both workflows.

**How recent is the result?** Ask “What is the latest water area?” to compare the last 45 days with the same period a year earlier. GeoSense queries published satellite scenes on demand. Revisit schedules, publication delays and clouds limit freshness. Check the capture dates before interpreting a change.

## Query the API

```sh
curl -H 'Content-Type: application/json' -d '{"location":[45.01,10.01],"radius_m":1000}' http://127.0.0.1:8000/sites
curl -H 'Content-Type: application/json' -d '{"site_id":"dev_site_001","question":"What is the latest water area?"}' http://127.0.0.1:8000/ask
curl http://127.0.0.1:8000/sites/dev_site_001/indicators
curl http://127.0.0.1:8000/sites/dev_site_001/evidence
```

- Pass a site ID or a location. Pairs take latitude first. WKT and GeoJSON take longitude first. A point uses a 500 m radius by default, or the site’s manifest radius. Allowed radii range from 50 to 5,000 m.
- Set `period_before` and `period_after` to years or ISO date ranges such as `2020-06-01/2020-08-31`. Use overlapping calendar months. Without dates, GeoSense compares the last two complete years available for the site.
- Keep the full response from `POST /ask` for a specific run. Both site GET routes return the latest result for that site. See the [schemas](schemas/) and [OpenAPI definition](http://127.0.0.1:8000/openapi.json).

## Interpret a result

GeoSense matches seasons and compares common valid pixels in a local UTM grid. Optical scenes come from Sentinel-2 or Landsat through Microsoft Planetary Computer. The table uses D(a,b) = (a − b) / (a + b).

| Indicator | Measurement |
| --- | --- |
| Water | Hectares with D(green, SWIR1) > 0 |
| Vegetation | Mean D(NIR, red) |
| Bare or built land | Hectares with D(SWIR1, NIR) > 0 and NDVI < 0.3 outside water |
| Burn candidates | Hectares where D(NIR, SWIR2) falls by more than 0.1 from baseline |
| Turbidity and chlorophyll | Water-only D(red, green) and D(red edge, red). Both are uncalibrated indices. |
| Flood proxy | Sentinel-1 VV below −17 dB, JRC water occurrence below 90% and Copernicus DEM slope below 0.15 |

Read the change alongside its sensitivity. In the saved water example, the increase of 0.52 ha falls within the 0.82 ha sensitivity estimate. The available observations leave the direction of change unresolved.

River analysis combines mapped channels, elevation, Sandre inventory records and seven days of ERA5 rainfall via Open-Meteo. Both supplied river cases lack a reliable channel match and independent removal dates. Their whole-area measurements cannot establish a removal effect. See the [method note](submission/method-note.pdf), [source terms](docs/DATA_AND_LICENSES.md) and [library licences](docs/LIBRARIES.md).

## Operate the service

Live requests share study bounds and dates with providers. Use public locations. For offline review, copy [.env.example](.env.example) to a new `.env`, set `OFFLINE=1` and rerun Compose. New requests without observations return a review flag. The server still serves the map, saved reports and downloads.

The defaults allow two concurrent analyses, 100 km², 500,000 pixels, three scenes per period and 150 seconds to start work. Historical Overpass queries are disabled. Eligible changes are cached for 15 minutes. The Docker volume retains site results and artifacts after `docker compose down`. Monitor free space.

The three development requests took 28.30 s, 31.97 s and 0.08 s on the original host run. The last used the cache and took 9.73 s in an earlier fresh run. If a request times out, try a smaller area and shorter matching seasons. Check [health](http://127.0.0.1:8000/health) and `docker compose logs api` for startup failures.

## Develop and verify

Use Python 3.12 in an activated environment outside the checkout and Node 24. Run from the repository root.

```sh
python -m pip install -r requirements/dev.txt
npm ci --prefix frontend --ignore-scripts
python -B scripts/check.py
python -B -m uvicorn geosense.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Start in [main.py](src/geosense/main.py) for HTTP routes and [service.py](src/geosense/service.py) for the analysis sequence. [observations.py](src/geosense/observations.py) selects scenes. [analysis.py](src/geosense/analysis.py) measures change. [river.py](src/geosense/river.py) traces reaches. The [viewer](frontend/src/) keeps request state, map rendering and results separate. [challenge/](challenge/) holds the original reference materials and validator.

Add a regression test with each behavior change. The check command runs lint, formatting, tests, saved-output validation, TypeScript and the viewer build. With Chrome and the service running, use `python -B scripts/browser.py` for browser checks. See [verification and known gaps](IMPLEMENTATION_STATUS.md).

For release tools set `PYTHONPATH=src` in your shell. Only `python -B scripts/benchmark.py --refresh` replaces saved results. Review the diff and run checks before committing. From a clean checkout, `python -B scripts/package.py` writes a revision-named ZIP in the parent directory and checks the extracted files. The ZIP includes a SHA-256 manifest and a Git history bundle.
