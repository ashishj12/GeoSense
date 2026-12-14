# GeoSense technical audit · 14 December 2026

**Verdict — PARTIAL.** The application can be reviewed locally. No hosted demonstration or independently verified positive removal case is available. Do not interpret passing software checks as geospatial accuracy. No external upload was performed.

## Assessment basis

The [challenge page capture](docs/CHALLENGE_REQUIREMENTS.txt), [draft specification](challenge/CHALLENGE_SPEC.md), [review context](challenge/REVIEW_CONTEXT_UPDATE.md) and [schemas](schemas/) control this assessment. The master prompt and older status reports provide context only. The review describes different filenames, relaxed evidence fields and extra status classes. Serialization uses the on-disk schemas, including all nine evidence keys and the five conditional river fields. The sample river answer omits required fields. The published 100-point weights take precedence over a conflicting 15-point generality reference.

The two supplied sites and three questions are development fixtures. Their reference polygons coincide despite separate manifest points. The resolver uses manifest inputs. No additional sites folder or forum update was supplied. The 25-site development set, 10 validation sites, 40–50 private sites and 4/2/6 European split are unavailable. Specification §§12–14 and 19 are organizer dependencies. Label review, adjudication, control proportions, ±15% area, ±0.05 index, ±10 percentage-point change, exact status, timing and adjacent confidence tolerances are **UNVERIFIED**.

## Findings and corrections

- **Hardcoding.** No production path from a question ID or coordinate to a stored answer was found. The example now reads only public input fields. The map’s initial viewport, documented scientific thresholds and test inputs remain explicit. Saved reports are labelled and isolated. No LLM or mock provider supplies observations.
- **Science.** Earlier mosaics could overwrite higher-ranked observations and overcount dates in small zones. Same-day tiles now fill gaps. Dates and evidence follow spatial support. Radar orbits favor shared date support. Invalid elevation and occurrence cells are masked. ERA5 retains the request and daily totals. Neither height nor discharge is measured directly.
- **River review.** A water-path record alone could satisfy an incomplete decision test. Both directed reaches and measurements are now required. Tracing stops at a junction without selecting a tributary. Historical tags, mapped barrier candidates and physical observations stay distinct. The secondary GLO-30 catalogue has an exact bucket and tile check. Terrain windows are shared within one request.
- **API and viewer.** Unsupported explicit indicators are rejected. Fire damage no longer triggers a dam query. GET requests check the run ID before replacing the response data. Cache keys include the method version and pixel budget. The map supports a local coastline and grid. Comparison shows measured median bands where available, derived masks, common coverage and percentage change. Saved results are cleared on form changes.
- **Repository.** All 41 organizer, data, example and schema Git blobs match the pre-reorganization revision 2d9986f at their original paths. Prior starter checksums differ from the working tree and remain historical. Application code stays under src and frontend. Test doubles remain in tests. Superseded generated results moved into ignored backup storage. Build files, databases, captures, dependencies, development prompts and scanner reports are excluded from the working archive. Git history retains tracked originals. The original user edit in .gitignore is outside the release commit.
- **Risk.** External calls use fixed hosts, response limits and nonredirecting metadata requests. GDAL window reads may outlast a request budget. Disk use from saved sites and artifacts requires operator monitoring. This loopback service has no public multi-user authorization. No claim of penetration testing or production certification is made.

## Reproduction evidence

Baseline at f0a3bfb passed 42 tests. The revised suite passed 56. Ruff, formatting, Prettier, TypeScript, Vite, organizer validation and the independent artifact verifier passed. The organizer script checks only question IDs and nonempty answers. The additional checks validate canonical rows, dates, evidence linkage, hashes, COG layout and totals, PNG alpha, sidecars and polygon areas. Rasterio intermittently warned during concurrent rasterization. Delivered rasters reopened with projected CRS and transform.

| Saved run | Time on host | Result and interpretation |
| --- | ---: | --- |
| q_dev_001 | 68.42 s | Water and radar measurements, unresolved snap and removal. Derived chips only. |
| q_dev_002 | 80.20 s | Both whole-area measurements, incompatible radar rainfall, unresolved removal. |
| q_dev_003 | 15.16 s | Water 0.08 to 0.60 ha. Change +0.52 within ±0.82 ha sensitivity. |

These are complete responses from two fresh TestClient runs, selected for sensor coverage and three dates on each side. The first predates optional band previews. The others include source bands. No measurements were spliced. The delivery contains 39 unique evidence records, four COGs, two GeoJSON files, eleven PNGs and five sidecars. Content addressing shares identical artifacts. Later attempts lost DEM or optical reads and sometimes returned only one date. A 149.66 s run reached the provider deadline and lacked flood data. Reproduction depends on access, scene availability and selected dates.

Supplemental optical tests near Lake Garda exercised all six optical indicators. A Landsat 2005/2010 run measured 78.39 ha in both periods with rainfall mismatch. European tests near Zürich and Grenoble encountered missing terrain or ambiguous channels. Freiburg returned two directed reaches and zonal radar and water measurements. The endpoint water path remained unresolved. No independently labelled structure or barrier event was available.

Compose ran with 4,000,000,000 NanoCPUs, 17,179,869,184 bytes RAM, UID 10001 and no GPU request. A new 660 m WKT point vegetation request took 67.906 s on a confirmed cache miss and 0.063 s on a hit. A WKT polygon took 17.609 s. A rolling 880 m query took 49.484 s and used imagery through 6 December 2026. These samples meet the 180/15 s targets. They do not establish worst-case latency.

Chrome checked the map, errors, disconnected interaction, preview, live question, signal/mask switch, downloads, evidence, uncertain response and saved-run reset. Screenshots at 1440, 1024 and 390 pixels were inspected. The first signal selector was ambiguous. An explicit accessible combobox name fixed it. The new 1360 by 850 recording is 66.88 seconds long. Poppler reports three PDF pages.

OpenGrep scanned 123 tracked files with 554 rules and returned zero findings and errors. Standard size and directory skips applied. Local Trivy image and filesystem scans used the cached database, including development dependencies in the filesystem pass. No vulnerabilities, secrets or configuration findings were reported. Python licence auto-discovery was incomplete. The separate metadata inventory is retained. GitHub-hosted CI and the official organizer environment remain UNVERIFIED.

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

Conservative engineering estimate **59/100**, subject to the organizer's zero-score gates. Presence and timing 5/20, indicator accuracy 11/20, answers 11/15, calibration 2/5, evidence 11/15, engineering 12/15 and generality 7/10. This judgment gives limited credit to uncalibrated results and unresolved river cases. It is not a measured benchmark score.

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
| CONSTR_33 | PARTIAL | review.lookup • reviewed-state tests only, no independently labelled live case |
| CONSTR_34 | PARTIAL | river.transition • bounding dates tested, physical timing unverified |
| CONSTR_35 | PARTIAL | river.inventory and context • Sandre and OSM context. Historical Overpass access limited |
| CONSTR_36 | PASS | review.lookup and service • conflict, small target and insufficient support tests |

### REQ_08 Connected river reaches and before/after hydrological comparison · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_37 | PASS | river.waterways • live European spatial queries for raw and registered locations |
| CONSTR_38 | PARTIAL | river.trace • directed reaches at Freiburg. Flat sites, junctions and missing DEM limit coverage |
| CONSTR_39 | PARTIAL | river.zonal • area and width proxy per reach. No gauge or verified removal pair |
| CONSTR_40 | PARTIAL | river.zonal • radar measurements and synthetic water-path test. No resolved live change across a barrier |
| CONSTR_41 | PARTIAL | planning and review • open-period requests run, no supported live removal bracket |
| CONSTR_42 | PASS | review.river_decision • absent reach data or unmatched rain forces uncertainty |

### REQ_09 Question mapping, language-model boundary and causation · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| CONSTR_43 | PASS | planning.plan • rule-based intent, unsupported requests and damage/dam regression |
| CONSTR_44 | PASS | answers.describe • deterministic formatting from computed fields, no LLM |
| CONSTR_45 | PASS | service.prepare_result • causal questions get an explicit limitation |
| CONSTR_46 | PASS | service.prepare_result • pre-sensor, future and subpixel cases |
| CONSTR_47 | PARTIAL | answers.describe • English and basic Spanish. Technical messages remain English |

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
