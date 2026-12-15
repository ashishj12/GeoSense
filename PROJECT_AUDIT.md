# GeoSense technical audit | 15 December 2026

**Partial compliance.** The local application and recording work. A hosted demo URL and any additional organizer fixtures remain unavailable. No public upload was made.

## Assessment basis

The [challenge page capture](docs/CHALLENGE_REQUIREMENTS.txt), [draft specification](challenge/CHALLENGE_SPEC.md), [review context](challenge/REVIEW_CONTEXT_UPDATE.md) and [schemas](schemas/) control this assessment. The review describes different filenames, relaxed evidence fields and extra status classes. Serialization uses the on-disk schemas, including all nine evidence keys and the five conditional river fields. The sample river answer omits required fields. The published 100-point weights take precedence over a conflicting 15-point generality reference.

The two supplied sites and three questions are development fixtures. Their reference polygons coincide despite separate manifest points. The resolver uses manifest inputs. No additional sites folder or forum update was supplied. The 25-site development set, 10 validation sites, 40–50 private sites and 4/2/6 European split are unavailable. Specification §§12–14 and 19 are organizer dependencies. Label review, adjudication, control proportions, ±15% area, ±0.05 index, ±10 percentage-point change, exact status, timing and adjacent confidence tolerances are **UNVERIFIED**.

## Review findings

The submission instructions explicitly mention both data/ and sites/. The original tree at 2d9986f contains manifests, reference_geometry and site_templates. No sites/ path appears in Git history. All supplied inputs, templates and reference geometry are preserved. The reference files live under challenge/. The validator shebang was restored. Comparing challenge, examples, schemas, the two organizer tests, workflows and the original manifests with bdda902 found no remaining Git content differences. The original starter checksums are historical. The previous release manifest had 17 mismatches. Build products now stay outside version control and scripts/package.py generates one fresh manifest and one verified HEAD bundle.

### Physical evidence and river impact

The [reviewed observations](data/reviewed_observations.geojson) link two [Environment Agency publications](docs/DATA_AND_LICENSES.md) through the same structure and grid reference. The 2019-04-26 application describes an existing weir. The 2021-10-15 notice confirms removal. These are publications from one authority, independent of the satellite analysis. They cannot establish the exact work day. The point was transformed from SK 25869 27541. A Docker request comparing 2018 and 2023 at this point took 51.58 s on a miss. It returned values.physical_barrier with status Absent, event removal and two traceable references. The combined barrier_status stayed Uncertain. There was no DEM-supported channel within 50 m, rainfall differed and observations were sparse. Do not attribute water or flood changes to the works.

review.lookup handles stable observations separately from transitions. Only explicit completion evidence upgrades a disappearance to removal. review.resolve_barrier tests agreement between dated map states and a recognized inventory state. Edits cannot date construction or removal. Conflicts require review. Sandre is national, the GDW mirror is a third-party spatial inventory, and Overpass history remains opt-in. A live German search identified GDW_ID 3673 at Eder. The inventory alone cannot validate physical condition. One reviewed event provides limited coverage of European removals.

river.trace rejects ambiguous snaps, flat or missing nearest terrain and cycles. The walk stops at junctions. Opposite measurement masks exclude shared pixels. Wetted width and its sensitivity reflect water area divided by mapped length. Width cannot measure stage or discharge. A mapped Freiburg confluence was rejected. A Zurich request produced water and flood values with unresolved connectivity. A separate Freiburg request lost radar support when terrain was unavailable. A further test at a mapped segment midpoint took 143.97 s and had insufficient radar dates and no terrain-supported channel. Reach and path arithmetic were tested on controlled geometries.

### Measurements and evidence

All development questions were refreshed together. The first batch lost one flood measurement when both DEM sources failed. A bounded terrain retry was added and the entire batch was repeated in a new cache. Only the second batch is bundled. Dates can differ when remote tile reads fail. The seasonal search now continues beyond three candidate months when time permits. Sparse successful pairs still trigger review.

| Question | Cold seconds | Supporting records | Result |
| --- | ---: | ---: | --- |
| q_dev_001 | 128.45 | 17 | Water and flood both 0 to 0 ha. Two baseline radar dates. Low confidence. |
| q_dev_002 | 92.22 | 18 | Water and flood both 0 to 0 ha. No reliable connected channel. Low confidence. |
| q_dev_003 | 18.38 | 6 | Water 0.08 to 0.60 ha. Difference +0.52 ha within sensitivity of 0.82 ha. Medium confidence. |

Both river answers require review. Zero classified area does not exclude subpixel streams. The bundle contains 34 distinct evidence records, four unique COGs, two GeoJSON collections, 15 PNGs and five metadata sidecars. Identical artifacts share content hashes. scripts/benchmark.py checks coverage, hashes, projected raster totals, image masks, signed polygon areas, schema validity, dates and evidence references. A separate calculation counted classified PNG pixels against projected pixel areas for all five measurements. Independent arithmetic checks on 300 optical samples and four uniform radar powers agreed with the classifiers. Live Garda requests returned six optical indicators and a 2005/2010 Landsat comparison. These checks establish numerical consistency. No ground-truth accuracy estimate is available.

### Engineering verification

- Python 3.12, scripts/check.py, 67 development tests passed. Ruff, frontend formatting, TypeScript, production build and the original validator passed. Some runs emitted a Rasterio georeferencing warning on test masks. Release verification runs the unmodified organizer integrity test too, in a bytecode-free extraction. Local development caches are excluded from the ZIP.
- Docker Compose reported healthy with four CPUs, 16 GiB and UID 10001. Unseen vegetation queries in 2019 and 2024 returned six source records each. WKT point cold/hit took 34.75/0.062 s and WKT polygon 19.86/0.046 s. These samples meet 180/15 s. In-flight reads can outlast the provider deadline.
- Chrome exercised the map, live analysis, evidence, downloads, image switching, offline interaction, error states, saved-run reset and mobile focus. Screenshots were inspected at tablet and phone sizes. Local media playback reached 66.88 s at 1360 by 850. Poppler reported three A4 pages.
- OpenGrep reported zero findings and errors on 119 files under 554 rules, subject to standard size and directory skips. Trivy with a cached database found no vulnerabilities, secrets or misconfiguration findings across the filesystem and image checks. Filesystem licence findings comprise 41 low and 12 medium. Python licence discovery was incomplete. See docs/LIBRARIES.md. Hosted CI and organizer scans remain unverified.

## Deliverables and score

| Specification | Status | Basis |
| --- | --- | --- |
| §§1–4, 6–10, 20 | PARTIAL | End-to-end measurements, API and map work. Limitations below include language and incomplete independent evidence. |
| §5 mandatory river analysis | PARTIAL | Genuine provider requests and conservative declines, no confirmed removal impact |
| §11 portability | PASS | Constrained Compose and measured cache results above |
| §15 source, history, tests, reports, methods | PASS | Code, Git bundle, pinned requirements, three-page note and all supplied question IDs |
| §15 hosted demo link | FAIL | Relative link to the bundled recording only |
| §§16–17 packaging and scanning | PARTIAL | Root Compose, history, checksums and preserved organizer inputs. Organizer-hosted scans remain unverified. |
| §18 scoring | UNVERIFIED | No hidden labels, official grader or hosted score |

The largest scoring risks are presence and timing, uncalibrated indicator accuracy, and unresolved connectivity. Reproducible measurements, API contracts and evidence are better supported. No numeric score can be justified without labels and the organizer evaluation. A missing required submission item could still affect eligibility.

## Constraint matrix

PASS means the named behavior was exercised or directly checked. PARTIAL identifies incomplete coverage. FAIL denotes an unmet deliverable. UNVERIFIED denotes an unavailable test or external dependency. Module names refer to [the backend](src/geosense/), [viewer](frontend/src/), [tests](tests/) and [verification tools](scripts/).

### REQ_01 Location, geometry and request input handling · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_01 | PASS | geometry.geometry • site & polygon tests • pairs, WKT, GeoJSON Feature and polygon |
| CONSTR_02 | PASS | geometry.angle • decimal, hemisphere and DMS resolve in latitude-first order |
| CONSTR_03 | PASS | geometry.resolve • manifest and absent inputs tested |
| CONSTR_04 | PASS | geometry.resolve • UTM area and 49/5001 m rejection tests |
| CONSTR_05 | PASS | geometry.resolve • polygon, named zones, ring and optional fields |

### REQ_02 REST API endpoints and structured JSON result · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_06 | PASS | main routes • TestClient and Docker requests |
| CONSTR_07 | PASS | contracts.validators • all saved answers validated |
| CONSTR_08 | PASS | main.ask • all five conditional fields validated even when empty |
| CONSTR_09 | PASS | main.indicators • before/after, uncertainty, unit, difference and counts |
| CONSTR_10 | PASS | main.body and prepare • malformed bodies, unknown ID, invalid zones and dates |

### REQ_03 Map web viewer · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_11 | PASS | Workspace and MapView • area preview and unknown-site browser test |
| CONSTR_12 | PASS | Results.Comparison • actual chips and matching dates |
| CONSTR_13 | PASS | useAnalysis and Measures • guarded indicator GET, table and responsive layout |
| CONSTR_14 | PASS | useAnalysis and Results • guarded evidence GET and source details |
| CONSTR_15 | PASS | Workspace • live ask, review flag and caveats |

### REQ_04 Public imagery discovery, quality filtering and comparable periods · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_16 | PASS | provider.search • live Sentinel-2, Sentinel-1 RTC and Landsat C2 searches |
| CONSTR_17 | PASS | provider.quality and observations.mosaic • QA bits, SCL, gaps and 70% support |
| CONSTR_18 | PASS | observations.windows • matching month and unmatched-period rejection |
| CONSTR_19 | PASS | service.compare_rainfall • seven previous ERA5 days, live mismatches and leap day |
| CONSTR_20 | PASS | planning.comparison_periods • explicit periods, event years, relative time and date counts |

### REQ_05 Indicator methods and output units · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_21 | PASS | analysis.classify • MNDWI and common-footprint hectare test |
| CONSTR_22 | PASS | observations.radar • RTC VV, terrain and JRC mask. Flood-event accuracy unverified |
| CONSTR_23 | PASS | analysis.classify • NDVI arithmetic and live vegetation |
| CONSTR_24 | PASS | analysis.layers and classify • NDBI, dNBR area and live optical proxies |
| CONSTR_25 | PASS | analysis.classify • NDTI and NDCI water-only tests and live results |
| CONSTR_26 | PASS | analysis and observations constants • thresholds in README and PDF |

### REQ_06 Change measurement, uncertainty and output artifacts · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_27 | PASS | analysis.measure • zero baseline, percentages, date support and differences |
| CONSTR_28 | PASS | analysis.measure • IQR, threshold shifts and edge tests. No calibrated intervals |
| CONSTR_29 | PASS | artifacts.write • COG layout, projected CRS, nodata and pixel sums reopened |
| CONSTR_30 | PASS | artifacts.write • signed polygon areas and PNG alpha checked against COG |
| CONSTR_31 | PASS | scripts/benchmark.py • generated JSONL, COG, PNG and GeoJSON |

### REQ_07 Presence classification, removal status and timing · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_32 | PASS | review and contracts • canonical Present, Absent and Uncertain |
| CONSTR_33 | PASS | review.lookup and resolve_barrier • stable states, transitions, no-data and a documented removal |
| CONSTR_34 | PARTIAL | river.transition • two documentary bounds, exact physical timing unknown |
| CONSTR_35 | PARTIAL | river.inventory, dam_candidates and review.resolve_barrier • dated agreement tested, live Overpass history unverified |
| CONSTR_36 | PASS | review.lookup and service • conflict, small target and insufficient support tests |

### REQ_08 Connected river reaches and before/after hydrological comparison · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_37 | PASS | river.waterways • live European spatial queries for raw and registered locations |
| CONSTR_38 | PARTIAL | river.trace • junction, flat terrain, missing DEM and cycle safeguards. Limited live coverage |
| CONSTR_39 | PARTIAL | river.zonal • area and width proxy per reach. No gauge or verified removal pair |
| CONSTR_40 | PARTIAL | river.zonal • radar measurements and synthetic water-path test. No resolved live change across a barrier |
| CONSTR_41 | PARTIAL | planning and review • open periods handled, one documented event, general event coverage limited |
| CONSTR_42 | PASS | review.river_decision • absent reach data or unmatched rain forces uncertainty |

### REQ_09 Question mapping, language-model boundary and causation · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_43 | PASS | planning.plan • rule-based intent, unsupported requests and damage/dam regression |
| CONSTR_44 | PASS | answers.describe • deterministic formatting from computed fields, no LLM |
| CONSTR_45 | PASS | service.prepare_result • causal questions get an explicit limitation |
| CONSTR_46 | PASS | service.prepare_result • pre-sensor, future and subpixel cases |
| CONSTR_47 | PARTIAL | planning and answers • English, Spanish, French and German intent keywords, partial Spanish output, English fallback |

### REQ_10 needs_review, confidence and insufficient-evidence behaviour · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_48 | PASS | service.assess and review • seven review triggers covered by rules and failure tests |
| CONSTR_49 | PARTIAL | service.assess • bands depend on evidence, calibration against labels unverified |
| CONSTR_50 | PASS | review and service • conflicts, dates and missing sources exposed |
| CONSTR_51 | PASS | tests/test_review.py • empty evidence and measurements on unsupported observations |
| CONSTR_52 | PASS | observations and service • offline, missing DEM and explicit Landsat fallback |

### REQ_11 Evidence traceability · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_53 | PASS | contracts.validators • nine evidence fields and rejected unknown fields |
| CONSTR_54 | PARTIAL | benchmark.verify • scene references checked. ERA5 supplies query, dates and daily values but no provider item ID |
| CONSTR_55 | PASS | provider.scene and river.record • source IDs, catalogue times and map edit dates |
| CONSTR_56 | PASS | main.evidence • latest site and mismatched question ID tests |
| CONSTR_57 | PASS | benchmark.verify_outputs • deduplicated evidence matches answers |

### REQ_12 Generalisation to unseen sites and periods · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_58 | PASS | main.run • saved reports isolated, offline example returns no measurement |
| CONSTR_59 | PASS | service and provider • one analytical pipeline, no benchmark-coordinate branches |
| CONSTR_60 | PASS | planning • input and current-date windows, no fixed benchmark periods |
| CONSTR_61 | PASS | geometry.resolve • same service for both input paths |
| CONSTR_62 | PASS | main.run and storage • request digest, method version, 900 s TTL, tested miss/hit |

### REQ_13 Deployment, security, tests, documentation and deliverables · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_63 | PASS | Dockerfile and compose.yaml • non-root health, CPU and memory inspected |
| CONSTR_64 | PASS | provider • temporary signing in memory, fixed hosts and credential checks |
| CONSTR_65 | PASS | tests • independent arithmetic, schema failure and unknown site cases |
| CONSTR_66 | PARTIAL | README and docs • service and package inventory, licence completeness not independently certified |
| CONSTR_67 | PASS | scripts/method.py • three pages with methods, sources and limitations |
| CONSTR_68 | PARTIAL | three question IDs, linked local WebM and answer JSONL. No hosted video URL |
