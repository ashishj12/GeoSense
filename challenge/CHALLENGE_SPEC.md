# Satellite Change Detection Assistant Challenge Specification

**Status:** Draft  
**Specification version:** 4.0.0  
**Runtime:** Python 3.11 or later

## 1. Purpose

Participants build a reproducible assistant that:

- accepts a location and a natural-language question;
- retrieves relevant public observations;
- performs reproducible geospatial analysis;
- returns traceable values, dates, classifications, uncertainty, and evidence;
- exposes a REST API and a minimal web viewer.

The system must support previously unseen locations and periods without
location-specific branches or fixed period frames.

## 2. Starter-pack status

The files in this repository are an organizer development fixture, not the
release benchmark.

The fixture currently contains:

- 2 development sites: `dev_site_001` and `dev_site_002`;
- 3 development questions: `q_dev_001`, `q_dev_002`, and `q_dev_003`;
- synthetic geometry and format examples;
- no public-validation site list;
- no private benchmark.

The identifiers and values in `data/`, `examples/`, and
`reference_geometry/` are illustrative only. They are not reference answers,
and they must not be treated as a launch benchmark.

The challenge remains **DRAFT** until the full benchmark described in this
specification is reviewed, versioned, checksummed, and released.

## 3. Evidence-first rule

A language model may interpret intent, select tools, and explain findings.
Every number, date, classification, and change statement must be produced or
supported by the analytical pipeline and linked to source observations.

Participants must not:

- invent measurements, dates, scene identifiers, or evidence;
- claim presence without evidence;
- infer causation from temporal association alone;
- hide conflicting or missing evidence.

Participants must set `needs_review` when confidence is low, valid scene
counts are insufficient, river connectivity cannot be resolved, objects are
below sensor resolution, sources conflict, hydrological conditions are not
comparable, or a removal date lacks sufficient support.

## 4. Required functional scope

### 4.1 Location and zone creation

- Resolve points, coordinate strings, GeoJSON, WKT, and manifest site IDs.
- Create a configurable point buffer, supplied polygon, comparison ring, and
  named zones.
- Return the final geometry used by the analysis.
- Accept unknown sites and periods when the request provides a reasonable
  location and question.

### 4.2 Imagery retrieval

- Search Sentinel-2 L2A, Sentinel-1 GRD/RTC, Landsat 5-9, and relevant
  supporting sources.
- Filter clouds, shadows, snow, and unusable observations.
- Match seasons and relevant hydrological conditions.
- Record the exact source, collection, item identifier, capture date, and
  applicable licence.

### 4.3 Change measurement

Calculate:

- before value;
- after value;
- difference;
- uncertainty;
- valid scene count;
- comparable period details.

Generate:

- change rasters or Cloud-Optimized GeoTIFFs;
- GeoJSON polygons;
- before/after PNG chips.

### 4.4 Presence and timing

Classify objects as `Present`, `Absent`, or `Uncertain`.

When timing is requested, bracket appearance or disappearance using supported
observations and report an accepted observation window.

### 4.5 Indicators

| Indicator               | Minimum method                                  | Output                |
| ----------------------- | ----------------------------------------------- | --------------------- |
| Water area              | MNDWI or validated equivalent                   | Hectares              |
| Flood extent            | Sentinel-1 classification minus permanent water | Hectares              |
| Vegetation              | NDVI                                            | Index and/or hectares |
| Bare or built-up        | NDBI or validated equivalent                    | Hectares              |
| Burned area             | dNBR                                            | Hectares              |
| Turbidity / chlorophyll | NDTI / NDCI or validated equivalent             | Index                 |

## 5. River barrier, dam, and weir removal

This use case is mandatory and must be tested across multiple locations,
including European cases.

For a relevant request, the system must:

- assess whether a known or suspected barrier was removed;
- identify plausible connected upstream and downstream river reaches;
- compare pre-removal and post-removal water extent, water-level proxies,
  channel connectivity, and flood extent;
- distinguish observed association from causation;
- use authoritative removal records, map history, or reviewed imagery where
  available while keeping imagery-derived measurements independently
  traceable;
- return `Uncertain` and set `needs_review` when timing, connectivity, or
  hydrological impact cannot be resolved reliably.

The mandatory question pattern is:

> Given coordinates X,Y and a period beginning in 2019 or 2020, determine
> whether a barrier, dam, or weir was removed; identify connected river
> reaches; compare before/after water extent or level proxies; and assess
> whether observed flood extent changed.

## 6. Canonical request contract

`POST /ask` accepts one JSON object with the following fields.

| Field           |                    Required | Type                     | Rules                                                   |
| --------------- | --------------------------: | ------------------------ | ------------------------------------------------------- |
| `question_id`   |                          No | string                   | Stable identifier for the request or benchmark question |
| `location`      | One of `location`/`site_id` | string, object, or array | Coordinates, GeoJSON, or WKT                            |
| `site_id`       | One of `location`/`site_id` | string                   | Identifier from the supplied site manifest              |
| `question`      |                         Yes | string                   | Natural-language request; 5-2,000 characters            |
| `radius_m`      |                          No | integer                  | 50-5,000; default 500                                   |
| `period_before` |                          No | object or string         | Explicit or inferred comparison period                  |
| `period_after`  |                          No | object or string         | Explicit or inferred comparison period                  |
| `event_date`    |                          No | string                   | ISO 8601 date or date-time if known                     |
| `zones`         |                          No | array                    | Named GeoJSON polygon objects                           |
| `indicators`    |                          No | array of strings         | Requested supported indicators                          |
| `language`      |                          No | string                   | BCP 47 language tag; default `en`                       |

Exactly one of `location` and `site_id` is required. Unknown fields are rejected
with a `422` response. The request model and JSON schema are authoritative
implementations of this contract.

Example:

```json
{
  "question_id": "q_dev_001",
  "site_id": "dev_site_001",
  "question": "Was a river barrier removed near this location after 2019?",
  "radius_m": 1500,
  "language": "en"
}
```

## 7. Canonical evidence contract

Every evidence object must contain all of the following fields:

| Field              | Type             | Rules                                                     |
| ------------------ | ---------------- | --------------------------------------------------------- |
| `evidence_id`      | string           | Stable unique identifier within the answer                |
| `provider`         | string           | Data provider                                             |
| `collection`       | string           | Collection or dataset name                                |
| `scene_or_item_id` | string           | Exact scene or item identifier                            |
| `capture_date`     | string           | ISO 8601 date or date-time                                |
| `bands`            | array of strings | Bands or derived products used                            |
| `role`             | string           | For example `before`, `after`, `context`, or `validation` |
| `licence`          | string           | SPDX identifier or exact licence name                     |
| `attribution`      | string           | Required attribution text                                 |

Unknown evidence fields are rejected.

## 8. Canonical answer contract

`POST /ask` returns a JSON object with the following fields:

| Field                              |    Required | Type             | Rules                                  |
| ---------------------------------- | ----------: | ---------------- | -------------------------------------- |
| `question_id`                      |         Yes | string           | Matches the request                    |
| `question`                         |         Yes | string           | Original natural-language request      |
| `answer`                           |         Yes | string           | Plain-language answer                  |
| `geometry`                         |         Yes | object           | Final GeoJSON geometry used            |
| `analysis_type`                    |         Yes | string           | Supported analysis identifier          |
| `periods`                          |         Yes | object           | Before/after or other explicit periods |
| `values`                           |         Yes | object           | Computed values keyed by indicator     |
| `units`                            |         Yes | object           | Units keyed by value                   |
| `uncertainty`                      |         Yes | object           | Numeric or categorical uncertainty     |
| `confidence`                       |         Yes | string           | `low`, `medium`, or `high`             |
| `caveats`                          |         Yes | array of strings | Explicit limitations and conflicts     |
| `evidence`                         |         Yes | array            | Canonical evidence objects             |
| `needs_review`                     |         Yes | boolean          | Required review flag                   |
| `barrier_status`                   | Conditional | string           | `Present`, `Absent`, or `Uncertain`    |
| `removal_window`                   | Conditional | object           | Accepted observation window            |
| `connected_reaches`                | Conditional | object           | Upstream/downstream GeoJSON            |
| `upstream_downstream_measurements` | Conditional | object           | Comparable measurements                |
| `flood_comparison`                 | Conditional | object           | Flood extent comparison                |

River-removal answers require `barrier_status`, `removal_window`,
`connected_reaches`, `upstream_downstream_measurements`, and
`flood_comparison`. Unknown answer fields are rejected.

Example:

```json
{
  "question_id": "q_dev_001",
  "question": "Was a river barrier removed near this location after 2019?",
  "answer": "Synthetic format example only.",
  "geometry": {
    "type": "Point",
    "coordinates": [5.01, 50.01]
  },
  "analysis_type": "river_barrier_removal",
  "periods": {
    "before": { "start": "2018-01-01", "end": "2019-12-31" },
    "after": { "start": "2020-01-01", "end": "2025-12-31" }
  },
  "values": {},
  "units": {},
  "uncertainty": {},
  "confidence": "low",
  "caveats": ["Synthetic format example only."],
  "evidence": [],
  "needs_review": true
}
```

## 9. API and viewer

The minimum API is:

- `POST /sites`
- `GET /sites/{id}/indicators`
- `POST /ask`
- `GET /sites/{id}/evidence`
- `GET /health`

The viewer must support:

- site entry;
- before/after comparison;
- indicator display;
- evidence inspection;
- question answering.

## 10. Data sources and processing

Permitted and expected sources include:

- Sentinel-2 L2A;
- Sentinel-1 GRD/RTC;
- Landsat 5-9;
- Copernicus DEM and EU-Hydro;
- OpenStreetMap and history;
- national barrier/removal inventories;
- aerial imagery, OpenAerialMap, and Mapillary;
- ERA5, GloFAS, and gauge records.

Participants must document sources, licences, attribution, formulas,
thresholds, credentials, and known failure cases. Credentials must be read
from environment variables and must never be committed or included in
submission archives.

## 11. Performance and portability

The submission must:

- run with `docker compose up`;
- operate on 4 vCPU and 16 GB RAM without a GPU;
- complete a cold two-period question within 3 minutes;
- complete a cached result within 15 seconds;
- use open-source geospatial libraries;
- avoid hard-coded answers, location-specific branches, and fixed period
  frames.

## 12. Benchmark plan

The organizer will provide a versioned question-and-evidence benchmark rather
than bulk raw imagery.

| Split             | Sites | Questions | Ground truth | Purpose              |
| ----------------- | ----: | --------: | ------------ | -------------------- |
| Development       |    25 |     60-75 | Shared       | Build and calibrate  |
| Public validation |    10 |     20-30 | Withheld     | Check generalization |
| Private test      | 40-50 |   100-120 | Withheld     | Final scoring        |

The starter pack's 2 sites and 3 questions are development-format fixtures
only and do not satisfy these counts.

### 12.1 Mandatory European coverage

- 4 development locations;
- 2 public-validation locations;
- 6 private-test locations;
- at least three European countries, regions, or river basins;
- varied barrier types, river sizes, imagery conditions, and removal years;
- seasonally comparable observations and, where possible, at least three
  usable scenes per period;
- connected upstream and downstream geometries;
- reviewed removal timing;
- negative and uncertain controls.

### 12.2 Benchmark composition

| Category                              | Minimum coverage                         |
| ------------------------------------- | ---------------------------------------- |
| River barrier, dam, or weir removal   | 12 total locations across splits         |
| Structure appearance/removal          | Positive and unchanged controls          |
| Water expansion/contraction           | MNDWI and area questions                 |
| Flood events                          | Sentinel-1 and permanent-water exclusion |
| Fire, vegetation, and built-up change | Representative cases                     |
| No meaningful change                  | At least 20% of questions                |
| Insufficient evidence                 | At least 10% of questions                |
| Unknown site and period               | At least 50% of private questions        |

## 13. Benchmark records and quality control

Site records contain:

- stable neutral `site_id`;
- geometry;
- radius;
- country or region;
- available period;
- named zones;
- question identifiers.

Question records contain:

- natural-language text;
- analysis type;
- periods;
- expected unit;
- required output fields.

Development answers contain:

- reference values or classes;
- accepted ranges;
- tolerance;
- method;
- scene count;
- confidence;
- evidence dates.

Evidence records contain all fields in section 7.

The organizer must:

- select comparable observations;
- calculate reference outputs;
- review against independent evidence;
- have a second reviewer verify every label;
- adjudicate disagreements above 10% area or one month timing;
- record uncertainty, provenance, licences, version, and checksums.

## 14. Ground-truth tolerances

| Output                    | Initial tolerance                  |
| ------------------------- | ---------------------------------- |
| Area                      | +/-15%                             |
| Spectral index            | +/-0.05                            |
| Presence / removal status | Exact class                        |
| Timing                    | Inside accepted observation window |
| Percentage change         | +/-10 percentage points            |
| Confidence                | Same or adjacent band              |

## 15. Deliverables

Submissions must include:

- complete source code and repository history;
- Docker Compose configuration;
- API and web viewer;
- automated tests for calculations, schemas, and unknown-site handling;
- results for all supplied development questions;
- COG, GeoJSON, PNG, and JSONL outputs;
- a method note of no more than four pages;
- a demonstration video of no more than five minutes;
- a README covering setup, providers, environment variables, resources,
  runtime, and licences;
- a licence entry for every dataset, model, library, and service.

## 16. Submission packaging

Submit one ZIP through the challenge page.

The archive must:

- include the organizer benchmark data required for live verification;
- include the complete repository and all submission outputs;
- contain `compose.yaml` at the ZIP root or one directory below the root;
- reject a compose file located deeper than one directory below the root;
- contain no credentials, private API keys, generated scan reports, caches,
  bytecode, virtual environments, downloaded satellite scenes, or
  credential files;
- contain no files that modify organizer-controlled scan configuration.

The preferred layout is:

```text
submission.zip
  compose.yaml
  README.md
  src/
  data/
  outputs/
  method-note.pdf
  demo-video-link.txt
```

A single top-level wrapper directory is permitted only if `compose.yaml` is
still at most one directory below the ZIP root.

The verifier must validate the archive before starting live verification.
The verifier must not require organizers to supply benchmark data separately.

## 17. Security scanning

Organizer workflows are authoritative. Submission-provided
`.semgrepignore`, `trivy.yaml`, and equivalent files must not widen the
organizer's exclusions or disable scans.

Scans must cover participant-authored:

- source code;
- configuration;
- dependencies;
- Dockerfiles;
- manifests;
- documentation containing executable examples or secrets.

The organizer must not exclude `data/`, `sites/`, `examples/`, or `docs/`
solely because a submission adds an ignore rule. Trusted external
configuration and pinned tool versions must be used.

## 18. Evaluation and scoring

| Criterion                           |  Points | Focus                                            |
| ----------------------------------- | ------: | ------------------------------------------------ |
| Presence, removal, and timing       |      20 | Structure/barrier status and supported timing    |
| Indicator and hydrological accuracy |      20 | Water, flood, and other measurements             |
| Answer quality                      |      15 | Values, units, periods, evidence, and refusals   |
| Calibration                         |       5 | Confidence and `needs_review` behavior           |
| Evidence and clarity                |      15 | Traceability, imagery, and caveats               |
| Engineering quality                 |      15 | Runtime, APIs, tests, security, and portability  |
| Generality and method               |      10 | Unseen sites and periods without per-site tuning |
| **Total**                           | **100** |                                                  |

A submission that does not build, cannot reproduce results, hard-codes
benchmark answers, or reports values without traceable observations may
receive a score of zero.

## 19. Launch gate

The challenge may move from `DRAFT` to `READY` only when:

- the full benchmark and validation list are available;
- benchmark counts and European coverage meet section 12;
- all schemas implement this specification;
- the scaffold accepts the canonical request contract;
- validation and live-verification packaging tests pass;
- organizer-controlled security scans are verified;
- all scoring weights total 100;
- the release checksums and version are published.

## 20. Success definition

A successful solution is a general analytical pipeline, not a predefined map
demo or location-specific answer set. It must retrieve observations for unseen
reasonable requests, measure change, identify uncertainty, distinguish
correlation from causation, and provide evidence another reviewer can verify.
