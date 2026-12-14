# GeoSense verification

## Scope and provenance

The review pack contains two synthetic sites and three development questions. Both reference polygons coincide despite different manifest points. GeoSense uses the manifest points. No reviewed transitions, complete European benchmark or independent ground truth were supplied. The target archive time is 15 December 2026 at 19:45 IST and the submission deadline is 20:50 IST.

The organizer specification, review update, packaging notes, reference geometry and original validator are under [challenge/](challenge/). The root instructions use their former paths. The draft specification and review differ on generality scoring (10 vs 15), river fields and enums. The [canonical schemas](schemas/) govern serialization, including nine required evidence fields. The organizer validator only checks question ID and answer text. The original checksum file had 22 byte mismatches on initial inspection, possibly including line endings. It remains unchanged as historical provenance. Each release has a separate manifest.

## Checks on 14 December 2026

- Python 3.12, Node 24 toolchain. `python -B scripts/check.py` passed 42 tests, Ruff, Prettier, TypeScript, Vite, the organizer validator and the saved evidence checks. Five added cases cover Landsat fallback, unavailable providers, leap-day rainfall and both optical band mappings. A test fixture initially omitted the rainfall grid coordinates. It now supplies the full response. Rasterio intermittently warns about georeferencing during concurrent rasterization. All four previously exported COGs reopened with CRS and transform.
- The local Compose service reached healthy status. Chrome tested previews, invalid input, the water example, evidence, downloads, disconnected map interaction, uncertain results and saved runs. The first mobile focus assertion matched two headings. After selecting the result by its accessible name, the 390 px viewport check passed. Editing comparison dates clears the old report. The viewer reads each answer and its measurements from one response. The CI workflow has only been exercised through its local commands.
- OpenGrep identified three mutable action references and a curl pipeline in the new workflow. The workflow now pins official v6 commit hashes and checks local responses through the requests library.
- Trivy 0.77.0 found zero reported vulnerabilities and zero secrets in the rebuilt Wolfi image using the existing local database.
- The rolling water query at 45.01 N, 10.01 E returned one baseline date and three follow-up dates through 6 December 2026. The difference was −0.32 ha with sensitivity ±1.16 ha. Sparse observations triggered review. This query did not replace the saved examples.

## Earlier measurements and checks

The bundled results use the original live API runs. The two river requests took 28.30 and 31.97 seconds. The water request took 0.08 seconds cached and 9.73 seconds on an earlier fresh run. The three results link 34 distinct evidence records and 16 artifacts. Water changed from 0.08 to 0.60 ha within ±0.82 ha sensitivity. Both river sites lacked a supported channel snap and had mismatched rainfall. An additional Limmat request returned two reaches with insufficient zonal coverage. There is no verified positive removal case.

The earlier release passed 37 tests at 69% statement coverage. OpenGrep 2.1.0 and Trivy 0.77.0 scanned that revision. Replacing the Debian runtime with Wolfi cleared the reported high-severity image findings. The three-page PDF and 63.6-second recording are local. No hosted video URL or external submission is available.

## Review matrix

IDs refer to the [organizer review](challenge/REVIEW_CONTEXT_UPDATE.md). Live means a provider responded during development. It does not establish accuracy against ground truth.

### REQ_01 Location, geometry and request input handling

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_01 | Geometry normalization | Tested | Geometry and API tests |
| CONSTR_02 | Decimal, hemisphere and DMS coordinates | Tested | Geometry and API tests |
| CONSTR_03 | Manifest resolution and required inputs | Tested | Geometry and API tests |
| CONSTR_04 | Radius limits and projected buffers | Tested | Geometry and API tests |
| CONSTR_05 | Named zones and comparison ring | Tested | Geometry and API tests |

### REQ_02 REST API endpoints and structured JSON result

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_06 | Four required endpoints | Tested | Geometry and API tests |
| CONSTR_07 | Structured answer fields | Tested | Geometry and API tests |
| CONSTR_08 | River-specific answer fields | Tested | Geometry and API tests |
| CONSTR_09 | Indicator measurements by site | Tested | Geometry and API tests |
| CONSTR_10 | Invalid requests and unknown IDs | Tested | Geometry and API tests |

### REQ_03 Map web viewer

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_11 | Local map and study area | Tested | Chrome and Compose |
| CONSTR_12 | Before and after chips | Tested | Chrome and Compose |
| CONSTR_13 | Measurement table | Tested | Chrome and Compose |
| CONSTR_14 | Evidence inspection | Tested | Chrome and Compose |
| CONSTR_15 | Question and answer flow | Tested | Chrome and Compose |

### REQ_04 Public imagery discovery, quality filtering and comparable periods

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_16 | Sentinel-2, Sentinel-1 and Landsat search | Live | Planetary Computer and quality masks |
| CONSTR_17 | Quality masks | Live | Planetary Computer and quality masks |
| CONSTR_18 | Seasonal matching | Live | Planetary Computer and quality masks |
| CONSTR_19 | Rainfall comparison | Partial | ERA5 date and grid metadata, no item ID |
| CONSTR_20 | Explicit and inferred periods | Live | Planetary Computer and quality masks |

### REQ_05 Indicator methods and output units

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_21 | Water area | Live | Planetary Computer and quality masks |
| CONSTR_22 | Radar flood extent | Live proxy | RTC + occurrence + DEM, no event truth |
| CONSTR_23 | NDVI | Live | Planetary Computer and quality masks |
| CONSTR_24 | Bare or built area | Live | Planetary Computer and quality masks |
| CONSTR_25 | Turbidity and chlorophyll proxies | Live | Planetary Computer and quality masks |
| CONSTR_26 | Thresholds | Documented | Method note |

### REQ_06 Change measurement, uncertainty and output artifacts

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_27 | Change and units | Tested | numerical and artifact tests, live benchmark |
| CONSTR_28 | Sensitivity | Tested | numerical and artifact tests, live benchmark |
| CONSTR_29 | Cloud-optimized GeoTIFF | Tested | numerical and artifact tests, live benchmark |
| CONSTR_30 | Gain and loss polygons | Tested | numerical and artifact tests, live benchmark |
| CONSTR_31 | JSONL results | Tested | numerical and artifact tests, live benchmark |

### REQ_07 Presence classification, removal status and timing

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_32 | Presence classes | Tested | schema and insufficient evidence |
| CONSTR_33 | Independent presence evidence | Partial | reviewed transitions tested, no supplied independent observations |
| CONSTR_34 | Transition window | Partial | reviewed transitions tested, no supplied independent observations |
| CONSTR_35 | Removal records and map history | Partial | ROE and OSM live, historical Overpass blocked |
| CONSTR_36 | Uncertain presence | Tested | schema and insufficient evidence |

### REQ_08 Connected river reaches and before/after hydrological comparison

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_37 | Local hydrography and barriers | Live | EU waterways and ROE, limited geography |
| CONSTR_38 | Connected upstream and downstream reaches | Partial | terrain-directed trace live, coverage intermittent |
| CONSTR_39 | Reach water and width | Partial | corridor tests, no confirmed live removal or matched impact |
| CONSTR_40 | Reach flood comparison | Partial | corridor tests, no confirmed live removal or matched impact |
| CONSTR_41 | Analysis without an established removal date | Partial | reviewed transitions tested, no supplied independent observations |
| CONSTR_42 | Unresolved connectivity | Tested | schema and insufficient evidence |

### REQ_09 Question mapping, language-model boundary and causation

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_43 | Question planning | Tested | deterministic response and policy checks |
| CONSTR_44 | Traceable quantities | Tested | deterministic response and policy checks |
| CONSTR_45 | Causal limitations | Tested | deterministic response and policy checks |
| CONSTR_46 | Unsupported questions | Tested | deterministic response and policy checks |
| CONSTR_47 | Response language | Partial | English and Spanish summaries, technical diagnostics in English |

### REQ_10 needs_review, confidence and insufficient-evidence behaviour

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_48 | Review flags | Tested | schema and insufficient evidence |
| CONSTR_49 | Confidence rules | Tested | schema and insufficient evidence |
| CONSTR_50 | Conflicts and caveats | Tested | schema and insufficient evidence |
| CONSTR_51 | No usable observations | Tested | schema and insufficient evidence |
| CONSTR_52 | Provider failures | Tested | schema and insufficient evidence |

### REQ_11 Evidence traceability

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_53 | Evidence fields | Verified | schemas and ID links for satellite outputs |
| CONSTR_54 | Measurement references | Verified | schemas and ID links for satellite outputs |
| CONSTR_55 | Source IDs and acquisition dates | Verified | schemas and ID links for satellite outputs |
| CONSTR_56 | Evidence API | Verified | schemas and ID links for satellite outputs |
| CONSTR_57 | Delivered JSONL | Verified | schemas and ID links for satellite outputs |

### REQ_12 Generalisation to unseen sites and periods

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_58 | No answer lookup | Implemented | shared pipeline and cache tests |
| CONSTR_59 | No site-specific branching | Implemented | shared pipeline and cache tests |
| CONSTR_60 | Date independence | Implemented | shared pipeline and cache tests |
| CONSTR_61 | Raw coordinates and registered sites | Implemented | shared pipeline and cache tests |
| CONSTR_62 | Cache separation | Implemented | shared pipeline and cache tests |

### REQ_13 Deployment, security, tests, documentation and deliverables

| ID | Check | Status | Evidence or limitation |
| --- | --- | --- | --- |
| CONSTR_63 | Compose startup | Verified | non-root Docker Compose |
| CONSTR_64 | Credential handling | Implemented | no credentials required |
| CONSTR_65 | Automated assertions | Passed | pytest |
| CONSTR_66 | Setup and licensing | Documented | README and inventories, no legal audit |
| CONSTR_67 | Method note | Documented | Method note |
| CONSTR_68 | Results and video | Partial | three live answers, relative local video link only |
