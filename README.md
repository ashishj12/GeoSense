## Live demo

[Watch the GeoSense live demo](https://drive.google.com/file/d/1e5HvLdR4CUToSyhu7o4vOcx2Q93b2l91/view?usp=sharing)

# GeoSense

GeoSense compares satellite observations of the same place over time. Ask a question about water, vegetation or a river barrier. The map shows where the change occurred, which observations support it and when the result needs review.

[Watch the 4 min 32 s walkthrough](media/GeoSense.mp4) · [English subtitles](media/GeoSense.srt) · [Method note](method-note.pdf) · [Saved answers](outputs/answers.jsonl)

## Start the viewer

Use Docker Compose v2 with Linux containers, 4 CPUs and 16 GiB of memory. The first build needs internet access. No API key or GPU is required.

```sh
docker compose up -d --build --wait
```

Open [GeoSense on port 8000](http://127.0.0.1:8000). If startup fails, check [service health](http://127.0.0.1:8000/health) and run `docker compose logs api`. Stop the service with `docker compose down`.

## Check a result in two minutes

1. Open **Saved development runs** and choose **Has water extent changed here since 2020?** (`q_dev_003`). This uses the included observations and works without provider access.
2. In **Observation comparison**, switch **Display** from green reflectance to the water mask. Open **Evidence** to inspect dates, bands and source IDs.
3. Compare the increase of **0.52 ha** with its sensitivity of **0.82 ha**. The estimate rose, but the difference is too small to establish a gain.

## Run a live investigation

Enter `48.5786, -1.2336` and set **Radius** to `1500` metres. Select **Preview area**, ask **Was the dam removed since 2019?**, then select **Run analysis**.

At Vezins, records document demolition in 2019 and 2020. The satellite analysis asks a different question. Do the observations support a change in the river? Check upstream and downstream coverage before interpreting the flood result.

![GeoSense workflow from a location and question to matched satellite observations, measurements and downloadable evidence](docs/workflow.png)

For recent imagery, ask **What is the latest water area?** GeoSense searches the past 45 days. The acquisition dates show how recent the available observations are.

## Operating limits

| Setting                         | Default                                                                   |
| ------------------------------- | ------------------------------------------------------------------------- |
| `OFFLINE`                       | `0`. Set to `1` in a local `.env` before startup to block provider calls. |
| `ENABLE_OVERPASS`               | `0`. Optional map history is off.                                         |
| `MAX_SCENES_PER_PERIOD`         | 3 acquisition dates                                                       |
| `MAX_AREA_KM2` and `MAX_PIXELS` | 100 km² and 500,000 pixels                                                |
| `ANALYSIS_TIMEOUT_SECONDS`      | 150 seconds for provider work. Active reads may finish later.             |
| `CACHE_DIR`                     | Docker stores results in the `/store` volume. Local runs use `.local`.    |

Live requests share study bounds and dates with providers. Keep this unauthenticated service on loopback. One recorded Docker vegetation query took 15.47 s on first use and 0.063 s from cache. Network and coverage affect runtime.

## Further reading

- [Analysis and limitations](docs/analysis.md) covers the indicators, river logic and uncertainty.
- [API and sample queries](docs/api.md) covers coordinates, dates, examples and [schemas](schemas/).
- [Development](docs/development.md) covers local setup, testing, offline checks and packaging.
- [Source licences](docs/DATA_AND_LICENSES.md) covers Sentinel, Landsat, JRC, Copernicus DEM, ERA5, OpenStreetMap and Sandre. See also [library licences](docs/LIBRARIES.md).
- [Security review](docs/SECURITY_REVIEW.md) and [evaluation record](docs/PROJECT_AUDIT.md) document checks and remaining gaps.
