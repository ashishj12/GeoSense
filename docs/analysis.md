# How GeoSense measures change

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

## Observation pipeline

1. [Geometry](../src/geosense/geometry.py) projects the area into local UTM. [Planning](../src/geosense/planning.py) interprets the question using rules. Explicit dates take precedence.
2. [Observations](../src/geosense/observations.py) tries each matching calendar month until both periods have usable observations or the time budget runs low, favoring local summer for full years. It masks poor observations, mosaics tiles by acquisition day and takes per-pixel medians. Sentinel-2 uses 20 m grids. Landsat and radar use 30 m.
3. [Analysis](../src/geosense/analysis.py) measures common valid pixels and converts projected area to hectares. [Service](../src/geosense/service.py) combines measurements with rainfall, confidence and traceable source records.

## Indicators

| Indicator | Method using D(a,b) = (a − b) / (a + b) |
| --- | --- |
| Water | MNDWI = D(green, SWIR1) > 0 |
| Vegetation | Mean NDVI = D(NIR, red) |
| Bare or built land | NDBI = D(SWIR1, NIR) > 0 outside water with NDVI < 0.3 |
| Burn candidates | Baseline minus follow-up D(NIR, SWIR2) > 0.1. The self-reference baseline is zero. |
| Turbidity and chlorophyll | Water-only D(red, green) and D(red edge, red). Both are uncalibrated proxies. |
| Flood proxy | Matched Sentinel-1 RTC orbits, median-filtered VV below −17 dB, JRC water occurrence below 90% and terrain slope below 0.15 |

The [method note](../method-note.pdf) gives quality masks, thresholds and failure cases. Sensitivity uses scene spread, threshold shifts and spatial variability. Confidence bands are heuristic. Missing observations, sparse dates or incompatible hydrology trigger review.

### Reading a result

Both periods use the same finite pixels. The service reports their count, hectares and fraction of the area. A value of zero requires usable observations. Missing coverage has no measurement. For water-quality proxies the footprint is restricted to water in both periods. Normalized differences require nonnegative reflectance and a denominator above 0.000001. Areas use the UTM affine determinant and whole pixel centers. A zero baseline has no percentage change.

Sentinel-2 keeps SCL vegetation, bare land and water. Landsat rejects fill, cloud, cirrus, shadow, snow and saturated pixels. Source metadata controls scaling. Fallback factors are 0.0001 for Sentinel-2 with an offset of -0.1 from processing baseline 04.00 and 0.0000275 with offset -0.2 for Landsat. The red-edge proxy requires Sentinel-2. Positive RTC VV power is converted using 10 log10 and filtered over 3 by 3 cells.

Zero is the equal-band boundary for water and built land. The NDVI screen limits vegetation confusion. A 0.1 NBR decline screens for disturbance. Low radar return can indicate smooth water, but terrain shadows can look similar. The slope and permanent-water masks reduce this ambiguity. None of these thresholds is locally calibrated. Sensitivity tests shift index thresholds by 0.05 and radar by 2 dB. Spatial variation and acquisition spread also contribute.

Dates need 70% valid coverage. One additional matched month may replace a sparse pair if the budget permits. Fewer than three dates on either side or fewer than nine common pixels triggers review. The pixel minimum flags footprints smaller than a 3 by 3 neighborhood in area. High confidence requires at least 90% coverage and differences exceeding twice sensitivity for all measured indicators, subject to the review gates. This is a heuristic.

### River analysis

[River tracing](../src/geosense/river.py) uses mapped waterways, French Sandre records, Global Dam Watch candidates and [reviewed records](../data/reviewed_observations.geojson). The nearest eligible channel must be within 50 m. Unbranched segments are joined before testing a 2 m minimum DEM drop. Tracing stops at junctions. Opposite 60 m corridors exclude overlap. Dividing wetted area by mapped length gives a width proxy. Water paths must cross the snap neighborhood and both endpoint neighborhoods.

Read values.physical_barrier separately from barrier_status. The first describes the reviewed event. The second also requires comparable water and radar observations, timing, directed reaches and water-path support. ERA5 rainfall totals cover the seven days preceding the middle acquisition in each period. A difference above the larger of 5 mm and 25% of the larger sum triggers review. Rainfall cannot establish discharge or causation. A map deletion cannot establish physical removal.

The evidence array links each measurement to catalog items. For rainfall the reproducible query is the item reference and capture_date is the last daily sample. Document dates identify publications. The event interval may be narrower when a source explicitly reports work years. The downloadable COG represents signed change. GeoJSON records the gain or loss footprint, PNGs show measured bands or classified outputs, and JSON sidecars record the grid, acquisitions and layer hashes.
