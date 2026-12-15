# GeoSense evaluation | 15 December 2026

## Executive summary

Ready for local evaluation and manual release review. Scientific accuracy on withheld labels remains unknown. The two independently documented removals support a physical finding. Neither establishes causal impact. The implementation has no external model dependency.

**Software checks** cover 13 groups and 68 numbered constraints. There are 65 PASS and 3 PARTIAL (40, 47 and 66), with no FAIL, UNVERIFIED or DEFERRED entries in that matrix. These counts describe functionality, not an official score. Each ID links to the exact criterion below. Five additional checks are counted separately.

## Assessment basis

The [challenge capture](CHALLENGE_REQUIREMENTS.txt), [specification](../challenge/CHALLENGE_SPEC.md), [review context](../challenge/REVIEW_CONTEXT_UPDATE.md), [change log](../challenge/CHANGELOG.md), [packaging instructions](../challenge/PACKAGING.md), [organizer resources](../challenge/organizer_resources/), [starter](../challenge/starter_app/), [evaluation script](../challenge/evaluation/validate_submission.py) and [canonical schemas](../schemas/) govern the assessment. The checkout started clean at a16a186. The supplied originals match the preceding verified source revision. No additional forum decisions were supplied.

The draft river example omits required fields. Use the strict answer schema and the canonical physical enums. Keep document details inside values and removal_window. The four core routes plus health are served. The illustrative reference polygons coincide despite separate manifest points. Manifest locations control requests. The official seven-category 100-point table takes precedence over differing review text. No sample answers are ground truth.

### Additional gates beyond the constraint matrix

| Source | Status | Evidence or dependency |
| --- | --- | --- |
| Specification sections 9 and 11, health and constrained latency | PASS | Healthy loopback Compose service, resource inspection and two timed request pairs below |
| Submission guidelines, benchmark inputs | PARTIAL | data/ has all supplied inputs. No sites/ path in the source history. challenge/reference_geometry and challenge/site_templates are genuine starter material. No template was promoted to an observation. |
| Sections 12-14 and 19, release benchmark, labels and tolerances | UNVERIFIED | No full 25-site development set, 10 validation sites or 40-50 private sites. The 4/2/6 European split, no-change proportions, independent adjudication, area tolerance of 15%, index tolerance of 0.05, percentage tolerance of 10 points, timing, exact status and adjacent confidence bands require organizer labels. |
| Sections 16-17 and 19, final release and external workflow | UNVERIFIED | Compose at root, source history retained, local scanner results below. No new archive, checksum manifest or history bundle was produced. Final extraction, organizer CI and official scans remain outside this run. |
| Section 15 and challenge submission guidelines, hosted demo URL | DEFERRED — USER ACTION | Local recording preserved. |

These five gates add one pass, one partial, two unverified and one deferred. Across the 73 audit entries the totals are 66 PASS, 4 PARTIAL, 0 FAIL, 2 UNVERIFIED and 1 DEFERRED. This grouping is for review and does not introduce new organizer constraint IDs.

## River evidence and hydrology

[Source records and attribution](DATA_AND_LICENSES.md) identify every document. [The inventory](../data/reviewed_observations.geojson) is queried by distance, category and date. No question ID selects an outcome. Observations are limited to reviewed objects within 50 m. A disappearance alone does not establish removal. Stable states do not require a transition. Inventory and dated map agreement can inform a state. A map deletion, a publication or an edit timestamp cannot establish an exact work day.

| Fresh-cache input | Seconds | Observed outcome |
| --- | ---: | --- |
| Vezins, France, 48.5786, -1.2336, 1500 m, since 2019 | 29.97 | Physical Absent, removal. Dam Removal Europe documented partial demolition on 2019-08-30. INRAE reported dismantling during 2019-2020 on 2023-11-08. Sandre ROE8509 records complete destruction. |
| Dove Cliff, England, 52.844759, -1.61736, 1300 m, since 2020 | 105.50 | Physical Absent, removal. Environment Agency application 2019-04-26 and completion notice 2021-10-15, one authority. No DEM-supported channel within 50 m. |
| Eder, Germany, 51.185, 9.057, 1200 m, since 2019 | 150.44 | GDW_ID 3673. Ambiguous confluence. Water measured, radar deadline reached and rain unavailable. Physical removal unresolved. |
| Freiburg, Germany, 47.989, 7.864, 1400 m, 2018 and 2024 | 131.42 | Water measured. No supported channel at this coordinate and too few matching radar scenes. |
| Garda WKT point 10.609 45.528, 600 m, 2018 and 2024 | 11.73 | Six Sentinel-2 indicators returned with eight supporting records. |
| Garda WKT polygon, 10.59 to 10.60 E and 45.51 to 45.52 N, 2005 and 2010 | 6.89 | Landsat water 86.94 ha in each period. No measured difference. Rainfall mismatch requires review. |

These six TestClient calls shared a new, initially empty cache. Each reported a miss. Field observations preceded final narrative and sparse-retry refinements. The final Docker browser run repeated Vezins. It again showed directed reaches, documentary removal and Uncertain integrated status.

At Vezins the snap distance was 3.35 m. The DEM-directed centerline extended 1203.69 m upstream and 378.87 m downstream. July 2018 versus July 2025 upstream water changed from 6.56 to 0 classified ha with 1.16 ha sensitivity. The equivalent width went from 54.5 to 0 m with 9.64 m sensitivity. Downstream classified area was zero in both periods. The site radar proxy changed from 5.13 to 0 ha with 7.20 ha sensitivity. Downstream radar coverage was inadequate. Missing endpoint support prevented a path decision in both periods. Rainfall differed. A zero mask does not prove a dry channel. No stage, gauge discharge, fish passage or causal effect is inferred.

The graph now splits intersections and merges degree-two seams before testing relief. It stops at junctions and rejects flat, cyclic or unsupported paths. Shared corridor pixels are excluded. A water component must reach the snap as well as both endpoints. A mapped crossing can still be topologically ambiguous. Terrain endpoints may reflect bridges and vegetation. History access remains opt-in. No live historical Overpass or gauge validation is claimed.

## Development results and independent checks

The original baseline passed 67 development tests and the supplied validator. The entire batch was then refreshed together in a different empty cache. All five comparisons used three dates per period. Saved data are isolated from live analysis.

| ID | Cold seconds | References | Result |
| --- | ---: | ---: | --- |
| q_dev_001 | 53.98 | 24 | Water and flood proxy both 0 to 0 ha. Low confidence. |
| q_dev_002 | 44.30 | 23 | Water and flood proxy both 0 to 0 ha. Low confidence. |
| q_dev_003 | 14.36 | 8 | Water 0.08 to 0.60 ha. Difference +0.52 within sensitivity of 0.82 ha. Medium confidence. |

Neither supplied river question identifies a reliable channel or supports removal. The 44 distinct evidence records include traceable ERA5 requests. The 28 linked files include five COGs, two GeoJSON collections, 16 PNGs and five JSON sidecars. All matched Docker downloads byte for byte. The validator returned VALID. Checks covered hashes, dimensions, CRS, affine transform, bounds, masks, acquisition dates, scene counts, raster differences, signed polygon areas and nested evidence IDs. Independent PNG pixel counts agreed with all ten before and after areas. All six field responses also passed schema and layer checks.

Independent numerical checks used 300 optical samples and four uniform radar powers. Corrected unsigned subtraction, negative index inputs and baseline burn sensitivity. Sentinel-2 B03/B04/B08/B11/B12/B05, Landsat green/red/nir08/swir16/swir22 and linear RTC VV are processed separately. Each retained layer uses the common footprint. Nine-pixel review and sparse-month retry limits are heuristics. No calibrated concentration or confidence is claimed.

## Engineering evidence

- The development command passed 94 tests, Ruff checks and formatting, the official validator, layer verification, Prettier, TypeScript and Vite. The complete in-place suite passed 95 including the organizer integrity check. Rasterio georeferencing and deprecation warnings were promoted to errors. Serializing GDAL mask creation eliminated the intermittent warning in these runs. No PyProj or NumPy warning recurred. A separate all-warning diagnostic raised ResourceWarning from the organizer test_contract.py line 14 opening a file without closing it. That file remains unchanged.
- TestClient and local Uvicorn exercised offline operation. Chrome inspected the local document links and the Docker map, live imagery, masks, error states, evidence, keyboard focus, downloads and saved-report reset. Screens included 390, 1024, 1280 and 1440 px widths. A second Docker run displayed the French river legend. The reviewed three-page method note fits its limit. Poppler emitted font lookup notices but rendered all pages legibly. The existing 66.88 s local clip was preserved.
- Docker Compose reported healthy, UID 10001, read-only root, four CPUs, 16 GiB, no GPU request. Vegetation for 2020 and 2024 returned six sources per request. Point 10.6065 45.5214 with 730 m radius took 15.469 s cold and 0.063 s cached. A polygon took 6.75 and 0.062 s. These are observed misses and hits against 180/15 s targets. Network failures can exhaust the work budget.
- OpenGrep 2.1.0 reported 126 files and 554 rules with zero findings or errors. Normal size and directory skips applied. Trivy 0.77.0 with database dated 2026-12-14 07:10 UTC reported no vulnerabilities, secrets or misconfiguration findings in the applicable image and source scans. Licence findings were 41 low and 12 medium. Python automatic licence detection was incomplete. scripts/licenses.py checked installed Python pins and npm lock metadata. pip check and npm audit passed. Refer to [licences](LIBRARIES.md). The local scan is not the external release gate.
- Production source review found no coordinate, question-ID, site-specific answer, synthetic evidence or benchmark-year branches. Registration overrides no longer change stored defaults. Cache identity includes the method version, time budget, geometry, plan, question and provider settings. Concurrent identical requests share computation. Test doubles remain in tests. Removed duplicate planning checks and obsolete release path rewrites. Only obsolete generated layers were retired. No organizer inputs, user files or dependencies were deleted.
- The viewer is intended for local evaluation. It lacks multi-user authentication and encrypted storage. Public network calls reveal requested bounds. Use the configured loopback binding. The read-only container, fixed hosts, no redirects, body limits and artifact name validation reduce exposure.

### Reproduction

From an activated Python 3.12 environment set PYTHONPATH to src as described in [README](../README.md). Run the refresh only in a fresh directory. Network and catalogue changes can alter scene selection.

```sh
npm ci --prefix frontend --ignore-scripts
python -B scripts/check.py
python -B -m pytest -o "addopts=-p no:cacheprovider" -W error::rasterio.errors.NotGeoreferencedWarning -W error::DeprecationWarning -q
python -B challenge/evaluation/validate_submission.py --submission outputs/answers.jsonl
python -B scripts/benchmark.py
python -B scripts/benchmark.py --refresh --directory .local/new-run
docker compose config --quiet
docker compose up -d --build --wait
python -B scripts/browser.py
python -m pip check
npm audit --prefix frontend
opengrep scan --config auto . tests/test_validation.py
trivy fs --skip-db-update --include-dev-deps --scanners vuln,secret,misconfig,license .
trivy image --skip-db-update --scanners vuln,secret geosense-api:latest
```

Use a populated database cache for the Trivy commands. Windows host and Linux containers were exercised. Standalone macOS, Linux and hosted CI remain unverified. The release script was inspected only. It now refuses untracked work to avoid omitting new tests. Older ignored release products are historical and should not be submitted.

## Rubric and readiness

| Criterion | Weight | Basis and remaining risk |
| --- | ---: | --- |
| Presence and timing | 20 | Two documented removals and controlled stable/conflict cases. Geographic coverage limited. |
| Indicator and hydrological accuracy | 20 | Numerical and common-footprint checks. No independent field labels or resolved barrier impact. |
| Answer quality | 15 | Measured dates, units and review explanations. Limited grammar and incomplete translation. |
| Confidence calibration | 5 | Evidence-based bands. No labelled calibration. |
| Evidence and clarity | 15 | Replayed source links and file hashes. Provider availability varies. |
| Engineering | 15 | Local build, browser, tests and scanner checks. External verification pending. |
| Generality | 10 | Six new requests and no benchmark branches. Some channels and providers remain unresolved. |

No official score is estimated. Build failure, nonreproducibility, hardcoded answers and untraceable claims can result in zero. Local checks address these risks within the available scope. Review missing organizer fixtures and the licence limitations before manual release.

## Constraint matrix

PASS means the named behavior was exercised or directly checked. PARTIAL identifies incomplete coverage. FAIL denotes an unmet deliverable. UNVERIFIED denotes an unavailable test or external dependency. Module names refer to [the backend](../src/geosense/), [viewer](../frontend/src/), [tests](../tests/) and [verification tools](../scripts/).

### REQ_01 Location, geometry and request input handling · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_01](../challenge/REVIEW_CONTEXT_UPDATE.md#L167) | PASS | geometry.geometry • site & polygon tests • pairs, WKT, GeoJSON Feature and polygon |
| [CONSTR_02](../challenge/REVIEW_CONTEXT_UPDATE.md#L171) | PASS | geometry.angle • decimal, hemisphere and DMS resolve in latitude-first order |
| [CONSTR_03](../challenge/REVIEW_CONTEXT_UPDATE.md#L175) | PASS | geometry.resolve • manifest and absent inputs tested |
| [CONSTR_04](../challenge/REVIEW_CONTEXT_UPDATE.md#L179) | PASS | geometry.resolve • UTM area and 49/5001 m rejection tests |
| [CONSTR_05](../challenge/REVIEW_CONTEXT_UPDATE.md#L183) | PASS | geometry.resolve • polygon, named zones, ring and optional fields |

### REQ_02 REST API endpoints and structured JSON result · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_06](../challenge/REVIEW_CONTEXT_UPDATE.md#L196) | PASS | main routes • TestClient and Docker requests |
| [CONSTR_07](../challenge/REVIEW_CONTEXT_UPDATE.md#L200) | PASS | contracts.validators • all saved answers validated |
| [CONSTR_08](../challenge/REVIEW_CONTEXT_UPDATE.md#L204) | PASS | main.ask • all five conditional fields validated even when empty |
| [CONSTR_09](../challenge/REVIEW_CONTEXT_UPDATE.md#L208) | PASS | main.indicators • before/after, uncertainty, unit, difference and counts |
| [CONSTR_10](../challenge/REVIEW_CONTEXT_UPDATE.md#L212) | PASS | main.body and prepare • malformed bodies, unknown ID, invalid zones and dates |

### REQ_03 Map web viewer · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_11](../challenge/REVIEW_CONTEXT_UPDATE.md#L225) | PASS | Workspace and MapView • area preview and unknown-site browser test |
| [CONSTR_12](../challenge/REVIEW_CONTEXT_UPDATE.md#L229) | PASS | Results.Comparison • actual chips and matching dates |
| [CONSTR_13](../challenge/REVIEW_CONTEXT_UPDATE.md#L233) | PASS | useAnalysis and Measures • guarded indicator GET, table and responsive layout |
| [CONSTR_14](../challenge/REVIEW_CONTEXT_UPDATE.md#L237) | PASS | useAnalysis and Results • guarded evidence GET and source details |
| [CONSTR_15](../challenge/REVIEW_CONTEXT_UPDATE.md#L241) | PASS | Workspace • live ask, review flag and caveats |

### REQ_04 Public imagery discovery, quality filtering and comparable periods · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_16](../challenge/REVIEW_CONTEXT_UPDATE.md#L254) | PASS | provider.search • live Sentinel-2, Sentinel-1 RTC and Landsat C2 searches |
| [CONSTR_17](../challenge/REVIEW_CONTEXT_UPDATE.md#L258) | PASS | provider.quality and observations.mosaic • QA bits, SCL, gaps and 70% support |
| [CONSTR_18](../challenge/REVIEW_CONTEXT_UPDATE.md#L262) | PASS | observations.windows • matching month and unmatched-period rejection |
| [CONSTR_19](../challenge/REVIEW_CONTEXT_UPDATE.md#L266) | PASS | service.compare_rainfall • seven previous ERA5 days, live mismatches and leap day |
| [CONSTR_20](../challenge/REVIEW_CONTEXT_UPDATE.md#L270) | PASS | planning.comparison_periods • explicit periods, event years, relative time and date counts |

### REQ_05 Indicator methods and output units · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_21](../challenge/REVIEW_CONTEXT_UPDATE.md#L283) | PASS | analysis.classify • MNDWI and common-footprint hectare test |
| [CONSTR_22](../challenge/REVIEW_CONTEXT_UPDATE.md#L287) | PASS | observations.radar • RTC VV, terrain and JRC mask. Flood-event accuracy unverified |
| [CONSTR_23](../challenge/REVIEW_CONTEXT_UPDATE.md#L291) | PASS | analysis.classify • NDVI arithmetic and live vegetation |
| [CONSTR_24](../challenge/REVIEW_CONTEXT_UPDATE.md#L295) | PASS | analysis.layers and classify • NDBI, dNBR area and live optical proxies |
| [CONSTR_25](../challenge/REVIEW_CONTEXT_UPDATE.md#L299) | PASS | analysis.classify • NDTI and NDCI water-only tests and live results |
| [CONSTR_26](../challenge/REVIEW_CONTEXT_UPDATE.md#L303) | PASS | analysis and observations constants • thresholds in README and PDF |

### REQ_06 Change measurement, uncertainty and output artifacts · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_27](../challenge/REVIEW_CONTEXT_UPDATE.md#L316) | PASS | analysis.measure • zero baseline, percentages, date support and differences |
| [CONSTR_28](../challenge/REVIEW_CONTEXT_UPDATE.md#L320) | PASS | analysis.measure • IQR, threshold shifts and edge tests. No calibrated intervals |
| [CONSTR_29](../challenge/REVIEW_CONTEXT_UPDATE.md#L324) | PASS | artifacts.write • COG layout, projected CRS, nodata and pixel sums reopened |
| [CONSTR_30](../challenge/REVIEW_CONTEXT_UPDATE.md#L328) | PASS | artifacts.write • signed polygon areas and PNG alpha checked against COG |
| [CONSTR_31](../challenge/REVIEW_CONTEXT_UPDATE.md#L332) | PASS | scripts/benchmark.py • generated JSONL, COG, PNG and GeoJSON |

### REQ_07 Presence classification, removal status and timing · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_32](../challenge/REVIEW_CONTEXT_UPDATE.md#L345) | PASS | review and contracts • canonical Present, Absent and Uncertain |
| [CONSTR_33](../challenge/REVIEW_CONTEXT_UPDATE.md#L349) | PASS | review.lookup and resolve_barrier • stable states, transitions, no-data and a documented removal |
| [CONSTR_34](../challenge/REVIEW_CONTEXT_UPDATE.md#L353) | PASS | review.lookup, river.transition and tests/test_validation.py. Two sources per event, last old and first new state. Publication dates and work years kept distinct. |
| [CONSTR_35](../challenge/REVIEW_CONTEXT_UPDATE.md#L357) | PASS | river.inventory, review.resolve_barrier. Sandre ROE8509 and two Vezins records. Map history is optional and was tested with controlled states only. |
| [CONSTR_36](../challenge/REVIEW_CONTEXT_UPDATE.md#L361) | PASS | review.lookup and service • conflict, small target and insufficient support tests |

### REQ_08 Connected river reaches and before/after hydrological comparison · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_37](../challenge/REVIEW_CONTEXT_UPDATE.md#L374) | PASS | river.waterways and dam_candidates. Live French, British and German coordinates. Inventory years alone cannot establish status. |
| [CONSTR_38](../challenge/REVIEW_CONTEXT_UPDATE.md#L378) | PASS | river.trace. Live Vezins directed geometry and Chrome map. Short-way, junction, flat and missing DEM tests. |
| [CONSTR_39](../challenge/REVIEW_CONTEXT_UPDATE.md#L382) | PASS | river.zonal. Vezins upstream and downstream hectares and area-derived widths. No gauge inference. |
| [CONSTR_40](../challenge/REVIEW_CONTEXT_UPDATE.md#L386) | PARTIAL | river.zonal and tests/test_review.py. Real Sentinel-1 site comparison. Vezins downstream support and both endpoint paths unresolved. Positive and broken paths tested on arrays. |
| [CONSTR_41](../challenge/REVIEW_CONTEXT_UPDATE.md#L390) | PASS | planning.comparison_periods and review.lookup. Coordinates with since 2019 and since 2020 recovered the two reviewed events. |
| [CONSTR_42](../challenge/REVIEW_CONTEXT_UPDATE.md#L394) | PASS | review.river_decision • absent reach data or unmatched rain forces uncertainty |

### REQ_09 Question mapping, language-model boundary and causation · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_43](../challenge/REVIEW_CONTEXT_UPDATE.md#L407) | PASS | planning.plan • rule-based intent, unsupported requests and damage/dam regression |
| [CONSTR_44](../challenge/REVIEW_CONTEXT_UPDATE.md#L411) | PASS | answers.describe • deterministic formatting from computed fields, no LLM |
| [CONSTR_45](../challenge/REVIEW_CONTEXT_UPDATE.md#L415) | PASS | service.prepare_result • causal questions get an explicit limitation |
| [CONSTR_46](../challenge/REVIEW_CONTEXT_UPDATE.md#L419) | PASS | service.prepare_result • pre-sensor, future and subpixel cases |
| [CONSTR_47](../challenge/REVIEW_CONTEXT_UPDATE.md#L423) | PARTIAL | planning and answers. Localized values and dates tested in Spanish, French and German. Some river text and caveats remain English. |

### REQ_10 needs_review, confidence and insufficient-evidence behaviour · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_48](../challenge/REVIEW_CONTEXT_UPDATE.md#L436) | PASS | service.assess and review • seven review triggers covered by rules and failure tests |
| [CONSTR_49](../challenge/REVIEW_CONTEXT_UPDATE.md#L440) | PASS | service.assess. Observed low and medium bands. Review gates and threshold logic verified. No external calibration. |
| [CONSTR_50](../challenge/REVIEW_CONTEXT_UPDATE.md#L444) | PASS | review and service • conflicts, dates and missing sources exposed |
| [CONSTR_51](../challenge/REVIEW_CONTEXT_UPDATE.md#L448) | PASS | tests/test_review.py • empty evidence and measurements on unsupported observations |
| [CONSTR_52](../challenge/REVIEW_CONTEXT_UPDATE.md#L452) | PASS | observations and service • offline, missing DEM and explicit Landsat fallback |

### REQ_11 Evidence traceability · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_53](../challenge/REVIEW_CONTEXT_UPDATE.md#L465) | PASS | contracts.validators • nine evidence fields and rejected unknown fields |
| [CONSTR_54](../challenge/REVIEW_CONTEXT_UPDATE.md#L469) | PASS | service.compare_rainfall, benchmark.check_links. Nested evidence references checked for six additional sites and the saved batch. ERA5 references the exact request. |
| [CONSTR_55](../challenge/REVIEW_CONTEXT_UPDATE.md#L473) | PASS | provider.scene and river.record • source IDs, catalogue times and map edit dates |
| [CONSTR_56](../challenge/REVIEW_CONTEXT_UPDATE.md#L477) | PASS | main.evidence • latest site and mismatched question ID tests |
| [CONSTR_57](../challenge/REVIEW_CONTEXT_UPDATE.md#L481) | PASS | benchmark.verify_outputs • deduplicated evidence matches answers |

### REQ_12 Generalisation to unseen sites and periods · PASS

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_58](../challenge/REVIEW_CONTEXT_UPDATE.md#L494) | PASS | main.run • saved reports isolated, offline example returns no measurement |
| [CONSTR_59](../challenge/REVIEW_CONTEXT_UPDATE.md#L498) | PASS | service and provider • one analytical pipeline, no benchmark-coordinate branches |
| [CONSTR_60](../challenge/REVIEW_CONTEXT_UPDATE.md#L502) | PASS | planning • input and current-date windows, no fixed benchmark periods |
| [CONSTR_61](../challenge/REVIEW_CONTEXT_UPDATE.md#L506) | PASS | geometry.resolve • same service for both input paths |
| [CONSTR_62](../challenge/REVIEW_CONTEXT_UPDATE.md#L510) | PASS | main.run and storage. Concurrent identical requests computed once, distinct IDs retained. TTL boundary, method key, periods, radius override and Docker hits tested. |

### REQ_13 Deployment, security, tests, documentation and deliverables · PARTIAL

| Check | Result | Implementation and evidence |
| --- | --- | --- |
| [CONSTR_63](../challenge/REVIEW_CONTEXT_UPDATE.md#L523) | PASS | Dockerfile and compose.yaml • non-root health, CPU and memory inspected |
| [CONSTR_64](../challenge/REVIEW_CONTEXT_UPDATE.md#L527) | PASS | provider • temporary signing in memory, fixed hosts and credential checks |
| [CONSTR_65](../challenge/REVIEW_CONTEXT_UPDATE.md#L531) | PASS | tests • independent arithmetic, schema failure and unknown site cases |
| [CONSTR_66](../challenge/REVIEW_CONTEXT_UPDATE.md#L535) | PARTIAL | README, docs/DATA_AND_LICENSES.md and docs/LIBRARIES.md. Pinned libraries inventoried. Third-party mirror terms and bundled licences require further verification. |
| [CONSTR_67](../challenge/REVIEW_CONTEXT_UPDATE.md#L539) | PASS | scripts/method.py • three pages with methods, sources and limitations |
| [CONSTR_68](../challenge/REVIEW_CONTEXT_UPDATE.md#L543) | PASS | All three question IDs in outputs/answers.jsonl, distinct from the sample. Local recording link and runtime verified. Hosting is assessed separately. |
