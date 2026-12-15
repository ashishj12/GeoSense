# Development and operation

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

Use either Docker or local Uvicorn on port 8000. With Chrome installed, run `python -B scripts/browser.py` against the service.

## Verify a release

Set `PYTHONPATH=src` for the following release tools, using `export PYTHONPATH=src` or `$env:PYTHONPATH='src'` in PowerShell.

```sh
python -B scripts/benchmark.py
python -B scripts/benchmark.py --refresh --directory .local/candidate
```

The first command checks the saved outputs. The refresh command contacts providers. Choose a new directory each time and inspect the new evidence before replacing any outputs.

Read the [security commands](SECURITY_COMMANDS.md) before release. The offline development suite skips the organizer's recursive checkout hygiene test. To include it in a clean checkout, run `python -B -m pytest -o "addopts=-p no:cacheprovider" -q`. If the default pytest directory is inaccessible, add `--basetemp` followed by a new, unused scratch path. Keep environments and build caches out of that tree.

When packaging is authorized, update the demo link, commit the intended files and run `python -B scripts/package.py` from a clean checkout. It packages tracked files, generates a history bundle and checksums, then validates the extracted archive, including the full tests and Compose configuration.

## Repository map

| Directory | Contents |
| --- | --- |
| [src/geosense](../src/geosense/) | FastAPI service and scientific pipeline |
| [frontend](../frontend/) | React viewer and local map assets |
| [tests](../tests/), [scripts](../scripts/), [requirements](../requirements/) | Tests, verification commands and dependency pins |
| [data](../data/), [schemas](../schemas/), [examples](../examples/) | Site inputs, contracts and sample requests |
| [challenge](../challenge/) | Original organizer materials and validator |
| [outputs](../outputs/) | Development answers, evidence and derived layers |
| [media](../media/) | Demonstration and subtitles |

## Configuration and operations

Live requests disclose public study bounds and dates to providers. [Source terms](DATA_AND_LICENSES.md) cover Planetary Computer Sentinel and Landsat, JRC, Copernicus DEM via Earth Search or Planetary Computer, ERA5 via Open-Meteo, OpenStreetMap, Sandre and Natural Earth. See [library licences](LIBRARIES.md).

| Setting | Default | Effect |
| --- | --- | --- |
| OFFLINE / ENABLE_OVERPASS | 0 / 0 | Block provider calls / opt into map history where permitted |
| MAX_SCENES_PER_PERIOD | 3 | Date limit from 1 to 6 |
| MAX_AREA_KM2 / MAX_PIXELS | 100 / 500000 | Area and raster limits |
| ANALYSIS_TIMEOUT_SECONDS | 150 | Provider work budget. In-flight reads can run longer. |
| CACHE_DIR | .local or /store in Docker | SQLite and derived files |

Keep the viewer on loopback. No authentication or per-user data isolation is provided. Do not put credentials in questions or locations. Provider calls use restricted HTTPS hosts and temporary signing tokens. Cache storage is local and unencrypted. Check the [security review](SECURITY_REVIEW.md) before deployment.

English, Spanish, French and German keywords can select indicators and river questions. Indicator labels and change summaries use those languages. Detailed caveats and some river terms remain in English. Other languages fall back to English. Use explicit ISO dates and indicator names for ambiguous requests.

The server admits two analyses at a time. Eligible change results expire after 15 minutes. On one constrained Docker run an unseen vegetation request took 15.469 s cold and 0.063 s cached. Network conditions vary. If requests time out, reduce the area or choose shorter matching seasons. Check `docker compose logs api` for startup failures. Stop with `docker compose down`. The named volume retains results and artifacts. Monitor disk usage.
