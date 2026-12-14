# Review Context

```json
{
  "title": "Satellite Change  Detection Assistant",
  "prizes": [
    {
      "value": 300,
      "currency": "USD",
      "placement": 1
    },
    {
      "value": 200,
      "currency": "USD",
      "placement": 2
    },
    {
      "value": 100,
      "currency": "USD",
      "placement": 3
    }
  ],
  "skills": [
    {
      "id": "9c468275-a1c1-4b65-bdf4-c2f0ed30e1e2",
      "name": "Remote Sensing"
    },
    {
      "id": "5675d948-e5ed-4a7b-abd0-d1cd5f2c5c71",
      "name": "Geospatial Analysis"
    },
    {
      "id": "34e958b6-505e-4e58-bec9-f4690c12ba08",
      "name": "Spatial Analysis"
    },
    {
      "id": "51b0f317-a1f8-439b-8672-c20e8efa87ff",
      "name": "Uncertainty Quantification"
    },
    {
      "id": "c4a03eb7-09f0-4d6f-b097-f2a6cdda3a94",
      "name": "Causal Inference"
    },
    {
      "id": "0a964e75-fb43-4e0f-bbd2-3dbd9a1cbb01",
      "name": "Natural Language Processing"
    },
    {
      "id": "737788ff-96e4-4a2d-9370-dbb665b2932f",
      "name": "Question Answering"
    },
    {
      "id": "266ac85b-2ba0-4338-96a9-61a264cfd546",
      "name": "REST API Development"
    },
    {
      "id": "41e347b9-2402-41e8-a827-e9305613ab5b",
      "name": "Web Application Development"
    },
    {
      "id": "11e6aacb-bab1-483b-ac16-4d8f9ea33025",
      "name": "Docker Compose"
    },
    {
      "id": "442edbbd-b876-439a-9607-225008540663",
      "name": "OpenStreetMap"
    },
    {
      "id": "85323944-93e4-4622-9460-4fd16f897531",
      "name": "Geojson"
    },
    {
      "id": "fcbac194-35ab-4a31-aa7c-a2867fff9c4b",
      "name": "Python"
    },
    {
      "id": "be85b096-b841-45b4-a5cb-1d3ee7ce1126",
      "name": "Docker"
    },
    {
      "id": "c4626b6c-3062-47f0-aec1-833b94fe8ba1",
      "name": "Large Language Modeling"
    },
    {
      "id": "a7ef82a9-a214-4e71-afd5-e08cf5238da0",
      "name": "Satellite Imagery"
    },
    {
      "id": "83f591e8-61d7-430b-8b08-a73009e24f24",
      "name": "Coordinate Systems"
    },
    {
      "id": "8bd53441-8c4d-4021-847c-24dadbaa7a75",
      "name": "Time Series Analysis And Forecasting"
    },
    {
      "id": "1b97cf0a-9e55-4ad5-9f8e-f37bcd9fdfa1",
      "name": "Data Caching"
    },
    {
      "id": "5ab4c589-1cb7-448d-998e-9056185070bd",
      "name": "Raster Graphics"
    },
    {
      "id": "5118ca56-e344-425d-b67e-357ed7646421",
      "name": "Data-Flow Analysis"
    },
    {
      "id": "cae0a7da-b065-48e1-bdab-ace7bdf9ef43",
      "name": "Time Series Modeling"
    },
    {
      "id": "5416adee-0dbe-4e7f-84c8-7021a4ddacef",
      "name": "Vector Data"
    },
    {
      "id": "79308fb7-b1d2-45a1-a88d-9c47b9e23759",
      "name": "Software Documentation"
    },
    {
      "id": "596f563d-c54e-4a46-9a45-3b212e930e20",
      "name": "Program Optimization"
    }
  ],
  "timeline": {
    "endDate": "2026-12-17T20:30:00.000Z",
    "startDate": "2026-12-11T08:30:00.000Z",
    "totalDurationDays": 7,
    "registrationEndDate": "2026-12-14T08:30:00.000Z",
    "registrationStartDate": "2026-12-11T08:30:00.000Z"
  },
  "tech_stack": [
    "Python",
    "Docker",
    "Docker Compose",
    "REST",
    "GeoJSON",
    "WKT",
    "Cloud-Optimized GeoTIFF",
    "OpenStreetMap",
    "Sentinel-2",
    "Sentinel-1",
    "Landsat",
    "Copernicus DEM",
    "EU-Hydro",
    "ERA5",
    "GloFAS",
    "OpenAerialMap",
    "Mapillary",
    "Large Language Models",
    "JavaScript",
    "HTML",
    "CSS",
    "FastAPI",
    "STAC",
    "JSON Schema"
  ],
  "challengeId": "8480b53d-31a3-4931-a282-430c1b31de10",
  "requirements": [
    {
      "id": "REQ_01",
      "title": "Location, geometry and request input handling",
      "priority": "high",
      "evaluationMode": "hybrid",
      "constraints": [
        {
          "id": "CONSTR_01",
          "text": "One resolver accepts a point (latitude/longitude pair), a polygon, a coordinate string, a GeoJSON geometry or Feature and a WKT string, and converts each into the same normalised geometry type used by the analysis."
        },
        {
          "id": "CONSTR_02",
          "text": "The coordinate-string parser handles more than one notation (for example decimal 'lat, lon' and degrees-minutes-seconds or hemisphere letters), not one fixed pattern. A plain pair is read as latitude, longitude: '45.0100, 10.0100' gives the GeoJSON point [10.01, 45.01] (GeoJSON is longitude first)."
        },
        {
          "id": "CONSTR_03",
          "text": "A site_id is resolved to the geometry of that site in the site manifest (the format of the starter pack's data/development_sites.json). A request with neither location nor site_id, and a question request without a question, is rejected with a 4xx response."
        },
        {
          "id": "CONSTR_04",
          "text": "radius_m defaults to 500 when omitted (for a manifest site the site's default_radius_m may be used instead). A value below 50 or above 5,000 is rejected with a 4xx response, or is clamped and the clamping is stated in the response; it is never used silently. The point buffer is computed in metres (projected or geodesic), not in degrees."
        },
        {
          "id": "CONSTR_05",
          "text": "The code creates a point buffer, uses a supplied polygon as given, creates a comparison ring around the analysis zone and accepts named zones (the zones field, named GeoJSON polygons). The response returns the final geometry used as GeoJSON. The request model accepts radius_m, period_before, period_after, event_date, zones, indicators and language and does not reject them as unknown fields."
        }
      ],
      "description": "The system must resolve a location given as a point, polygon, coordinate string, GeoJSON, WKT or manifest site_id into one normalised geometry, build the analysis zones and return the final geometry used. Request fields: location or site_id (one required), question (required), radius_m, period_before, period_after, event_date, zones, indicators and language (all optional). Review the code first. When a running instance is available, confirm at runtime: create sites through the viewer's site entry, or with a fetch from a page of the same origin to POST /sites, using at least two different location formats, one request without a location, and one radius outside the allowed range. Include the coordinate string '45.0100, 10.0100' (latitude first) and, when the submission ships the starter pack's data folder, the site_id dev_site_001. These checks need no external data. If the API has a different forwarder address than the viewer, first navigate to any URL on the API's address (an error page is enough) and send the fetch from that page, so that the request is same-origin. The review sandbox has no internet access and no provider or LLM credentials, so satellite catalogues, OpenStreetMap and language-model services cannot be reached from the running instance. A failure caused by that is \"environment: egress blocked\": report it, keep the code-based status of the constraint and do not lower the score for it."
    },
    {
      "id": "REQ_02",
      "title": "REST API endpoints and structured JSON result",
      "priority": "high",
      "evaluationMode": "hybrid",
      "constraints": [
        {
          "id": "CONSTR_06",
          "text": "The four endpoints POST /sites, GET /sites/{id}/indicators, POST /ask and GET /sites/{id}/evidence are defined and routed, and each answers with JSON (not 404 or 405 for the path and method). POST /ask runs the analysis; it does not answer 501 'not implemented'."
        },
        {
          "id": "CONSTR_07",
          "text": "The analysis result contains all of: question, geometry, analysis type, periods, values, units, uncertainty, confidence, caveats, evidence and needs_review. Field names may be spelled differently; each item must be present in the response model."
        },
        {
          "id": "CONSTR_08",
          "text": "For river-removal questions the result also contains: barrier status (barrier_status), removal window (removal_window with earliest and latest dates), connected reach geometries (connected_reaches), upstream and downstream measurements, and a flood comparison."
        },
        {
          "id": "CONSTR_09",
          "text": "GET /sites/{id}/indicators returns, for each indicator, the before value, after value, difference, unit, uncertainty and scene count."
        },
        {
          "id": "CONSTR_10",
          "text": "An invalid request (malformed body, wrong type, unknown site id) gets a 4xx response with a JSON error body, not a 500 response or a stack trace."
        }
      ],
      "description": "The REST API must expose at least POST /sites, GET /sites/{id}/indicators, POST /ask and GET /sites/{id}/evidence and return structured JSON. Review the routes and response models in the code first. When a running instance is available, confirm at runtime: open the GET endpoints by navigating to them, and send POST requests through the viewer or with a fetch from a page of the same origin. Judge the routes, status codes and the shape of the JSON. When an analysis cannot finish because data sources are unreachable, take the field list from the response model in the code and from the error or Uncertain response you received. The starter pack's API scaffold has only GET /health and a POST /ask that answers 501; that earns no credit. The field names of the starter pack's schemas/answer.schema.json are accepted: geometry_used for geometry, question_type for analysis type, and measurements (value, unit, lower_bound, upper_bound, period, zone) for values, units and uncertainty. question_id together with the answer text is accepted for question, and the period of each measurement (or period_before and period_after in the result) is accepted for periods. If the API serves an OpenAPI document (for example /openapi.json), read it for the routes and models; an API docs page that loads its scripts from a CDN stays blank in the sandbox, which is \"environment: egress blocked\". If the API has a different forwarder address than the viewer, first navigate to any URL on the API's address (an error page is enough) and send the fetch from that page, so that the request is same-origin. The review sandbox has no internet access and no provider or LLM credentials, so satellite catalogues, OpenStreetMap and language-model services cannot be reached from the running instance. A failure caused by that is \"environment: egress blocked\": report it, keep the code-based status of the constraint and do not lower the score for it."
    },
    {
      "id": "REQ_03",
      "title": "Map web viewer",
      "priority": "high",
      "evaluationMode": "hybrid",
      "constraints": [
        {
          "id": "CONSTR_11",
          "text": "The viewer loads at the entry URL without a blocking script error and shows a map component and a site-entry form that accepts coordinates, a geometry or a site_id, and a radius. Submitting the form calls POST /sites and the resolved geometry is drawn or listed."
        },
        {
          "id": "CONSTR_12",
          "text": "A before/after comparison view exists for a site (side by side, swipe or toggle) and is fed by the before and after chips or layers the pipeline produces."
        },
        {
          "id": "CONSTR_13",
          "text": "An indicator display shows, per indicator, the before and after values, the difference, the unit, the uncertainty and the scene count returned by GET /sites/{id}/indicators."
        },
        {
          "id": "CONSTR_14",
          "text": "An evidence inspection view lists the evidence records of a result (provider, scene or item ID, capture date) from GET /sites/{id}/evidence."
        },
        {
          "id": "CONSTR_15",
          "text": "A question box sends the question to POST /ask and shows the answer text, the caveats and the needs_review state."
        }
      ],
      "description": "A minimal map web viewer must be served by the same Docker Compose stack as the API and support site entry, before/after comparison, indicator display, evidence inspection and question answering. Review the viewer code first. When a running instance is available, open the entry URL and exercise each of the five functions once. Basemap tiles and imagery loaded from the internet will fail in the sandbox; that is \"environment: egress blocked\", never an application defect. A panel that is empty only because no analysis data could be retrieved keeps its code-based status: confirm from the code that the panel is wired to the API and say that it was not observed with data. The review sandbox has no internet access and no provider or LLM credentials, so satellite catalogues, OpenStreetMap and language-model services cannot be reached from the running instance. A failure caused by that is \"environment: egress blocked\": report it, keep the code-based status of the constraint and do not lower the score for it."
    },
    {
      "id": "REQ_04",
      "title": "Public imagery discovery, quality filtering and comparable periods",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_16",
          "text": "The code searches Sentinel-2 L2A, Sentinel-1 (GRD or RTC) and Landsat (a collection covering Landsat 5-9) through a public catalogue or API, by geometry and date range."
        },
        {
          "id": "CONSTR_17",
          "text": "Cloud, cloud-shadow and snow pixels are masked using a per-scene quality layer (for example SCL or QA_PIXEL) and scenes with too few usable pixels are dropped."
        },
        {
          "id": "CONSTR_18",
          "text": "Before and after scenes are selected from matching seasons (same months or a day-of-year window), not from arbitrary dates within the periods."
        },
        {
          "id": "CONSTR_19",
          "text": "Hydrological conditions are compared between the periods using rainfall or river-flow data (ERA5, GloFAS, gauge records or an equivalent), and a mismatch is recorded in the result."
        },
        {
          "id": "CONSTR_20",
          "text": "Explicit period_before and period_after are used as given. When they are absent the periods are derived by code from the question text or event_date (for example 'since 2020'); no fixed dates are used. The number of usable scenes per period is counted and passed on to the result."
        }
      ],
      "description": "The pipeline must search public archives for imagery over the request geometry, remove unusable observations and select before and after observations that are comparable. Verify from the retrieval code. A source counts as integrated only when the code makes a real catalogue or API request for it with the request geometry and dates; a name in a comment, a constant or the README does not count. The starter pack's retrieval/fetch_stac_items.py is the organiser's command-line example and searches only sentinel-2-l2a; unchanged and not called by the pipeline it earns no credit."
    },
    {
      "id": "REQ_05",
      "title": "Indicator methods and output units",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_21",
          "text": "Water area: MNDWI (green and SWIR bands) or a named equivalent, thresholded to a water mask, reported in hectares computed from pixel area."
        },
        {
          "id": "CONSTR_22",
          "text": "Flood extent: a Sentinel-1 backscatter water classification with permanent water subtracted, reported in hectares."
        },
        {
          "id": "CONSTR_23",
          "text": "Vegetation: NDVI (NIR and red bands), reported as an index value and/or as an area in hectares."
        },
        {
          "id": "CONSTR_24",
          "text": "Bare or built-up: NDBI (SWIR and NIR bands) or a named equivalent, reported in hectares. Burned area: dNBR (pre-event NBR minus post-event NBR), reported in hectares."
        },
        {
          "id": "CONSTR_25",
          "text": "Turbidity / chlorophyll: NDTI and/or NDCI or a named equivalent, reported as an index value."
        },
        {
          "id": "CONSTR_26",
          "text": "The thresholds used by the indicators are named constants or configuration values, and the formulas and thresholds are listed in the method note or the README."
        }
      ],
      "description": "The pipeline must implement the minimum indicator methods with the stated output units. Verify each formula in the code: which bands are used, how the threshold is applied and how the area is computed. An 'equivalent' method is acceptable only where the constraint allows one and the code or the method note names it."
    },
    {
      "id": "REQ_06",
      "title": "Change measurement, uncertainty and output artifacts",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_27",
          "text": "Each indicator result holds a before value, an after value, their difference, an uncertainty (a value or lower and upper bounds) and a scene count, all computed from the selected scenes."
        },
        {
          "id": "CONSTR_28",
          "text": "The uncertainty is computed from the data (for example spread across scenes, threshold sensitivity or mixed-pixel error); it is not a constant or a placeholder."
        },
        {
          "id": "CONSTR_29",
          "text": "Change layers are written as Cloud-Optimized GeoTIFF (COG driver or profile with internal tiling and overviews), not as plain GeoTIFF."
        },
        {
          "id": "CONSTR_30",
          "text": "Change polygons are derived from the change raster and written as GeoJSON. Before and after visual chips are written as PNG."
        },
        {
          "id": "CONSTR_31",
          "text": "Answers and evidence are written as JSONL, and the submission contains generated examples of each output type (.tif, .geojson, .png, .jsonl)."
        }
      ],
      "description": "For each indicator the pipeline must calculate before, after, difference, uncertainty and scene count, and must generate change rasters, change polygons, visual chips and JSONL outputs. Verify the calculation and the writer code. For the delivered output files, list the submission's output folders and check that the file types exist; do not open raster or image files."
    },
    {
      "id": "REQ_07",
      "title": "Presence classification, removal status and timing",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_32",
          "text": "Presence status uses only the classes Present, Absent and Uncertain (any letter case). For barrier questions the barrier_status values of the starter pack's answer schema are accepted: present, removed, absent, uncertain, not_applicable."
        },
        {
          "id": "CONSTR_33",
          "text": "The class is decided by an explicit rule over observations (imagery-derived measurements over time and/or records). With no supporting observation the result is Uncertain; Present is never the default."
        },
        {
          "id": "CONSTR_34",
          "text": "Appearance or disappearance timing is reported as a window bounded by the last observation in the old state and the first observation in the new state. Both dates are capture dates of observations the pipeline retrieved."
        },
        {
          "id": "CONSTR_35",
          "text": "Authoritative removal records, map history (for example OpenStreetMap history) or barrier inventories are queried when available and used as supporting evidence. Imagery-derived measurements are stored separately from them, each with its own source."
        },
        {
          "id": "CONSTR_36",
          "text": "The result is Uncertain with needs_review set when the timing cannot be bracketed, when sources conflict or when the object is below the sensor resolution."
        }
      ],
      "description": "The pipeline must classify an object (a structure, river barrier, dam or weir) as Present, Absent or Uncertain and bracket when it appeared or disappeared using supported observations. This includes the mandatory question whether a barrier, dam or weir near the supplied coordinates was removed. Verify the decision rules in the code."
    },
    {
      "id": "REQ_08",
      "title": "Connected river reaches and before/after hydrological comparison",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_37",
          "text": "River and barrier context is looked up near the request coordinates from EU-Hydro, OpenStreetMap or a national hydrography source by a geometry query. A connected_reaches_file or zones_file from the site manifest may be used for that manifest site, but it is not the only source: the lookup also runs for a request with raw coordinates."
        },
        {
          "id": "CONSTR_38",
          "text": "Upstream and downstream reaches are told apart using terrain (Copernicus DEM) or the flow direction or topology of the hydrography network, and the reach geometries are part of the result."
        },
        {
          "id": "CONSTR_39",
          "text": "Water extent or a water-level proxy is measured separately for the upstream and the downstream zone, before and after."
        },
        {
          "id": "CONSTR_40",
          "text": "Flood extent before and after is compared using the Sentinel-1 method with permanent water excluded, and channel connectivity before and after is assessed."
        },
        {
          "id": "CONSTR_41",
          "text": "The analysis runs when only coordinates and an open period such as 'since 2020' are given: the code handles a missing event_date by estimating the removal window from observations or records."
        },
        {
          "id": "CONSTR_42",
          "text": "The result is Uncertain with needs_review set when river connectivity or the hydrological impact cannot be resolved."
        }
      ],
      "description": "For the mandatory river barrier removal use case the pipeline must identify the most plausible connected upstream and downstream river reaches near the barrier and compare water extent, water-level proxies, channel connectivity and flood extent before and after removal. It must work for the mandatory pattern: coordinates plus a period beginning in 2019 or 2020, with no removal date supplied. Verify from the hydrography and comparison code. The starter pack's retrieval/fetch_hydrography.py is a placeholder that prints 'implementation required' and retrieval/fetch_osm_context.py is the organiser's example; unchanged they earn no credit. The files under sites/ in the starter pack are synthetic fixtures."
    },
    {
      "id": "REQ_09",
      "title": "Question mapping, language-model boundary and causation",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_43",
          "text": "A question is mapped to an analysis type and indicators by code (model tool selection or rules). A question that matches no supported analysis gets an explicit decline, not a best-guess answer."
        },
        {
          "id": "CONSTR_44",
          "text": "Numbers, dates, classes and scene IDs in the structured result are written by the pipeline. No code path copies a model-generated value into those fields, and the answer text is built from or checked against the pipeline result."
        },
        {
          "id": "CONSTR_45",
          "text": "For causal questions (for example 'did the removal cause more flooding?') the answer reports the observed association and its uncertainty. A rule or prompt instruction in the code prevents stating that the removal caused the change, and causal_conclusion is never set to supported_by_external_evidence from timing alone."
        },
        {
          "id": "CONSTR_46",
          "text": "The system declines or explains when a request is unreasonable: the object is smaller than the sensor resolution, no data exists for the period (for example before the sensor was launched) or too little time has passed."
        },
        {
          "id": "CONSTR_47",
          "text": "The plain-language answer includes the values with units, the periods, the source identifiers or dates and the caveats. The language field is honoured, with English as default."
        }
      ],
      "description": "Natural-language questions must be mapped to supported analyses and answered in plain language from computed values. A language model may interpret intent, select tools and indicators, plan the analysis, explain computed results and describe uncertainty; it must not be the source of any number, date, classification or change statement. Verify from the question-handling code and the prompts in the code."
    },
    {
      "id": "REQ_10",
      "title": "needs_review, confidence and insufficient-evidence behaviour",
      "priority": "high",
      "evaluationMode": "hybrid",
      "constraints": [
        {
          "id": "CONSTR_48",
          "text": "needs_review is set by code in each of these seven cases: low confidence, too few valid scenes, unresolved river connectivity, object below resolution, conflicting sources, unmatched hydrological conditions, insufficient support for a claimed removal date."
        },
        {
          "id": "CONSTR_49",
          "text": "Confidence is computed from properties of the evidence (for example scene count, agreement between sources, uncertainty) and mapped to bands (low, medium, high in the starter pack's answer schema); it is not a constant."
        },
        {
          "id": "CONSTR_50",
          "text": "Conflicting or missing evidence is listed in the caveats of the result and is not dropped."
        },
        {
          "id": "CONSTR_51",
          "text": "When no usable observations are found, the code returns an insufficient-evidence result (status Uncertain where the question has a status, otherwise low confidence and no measurements; needs_review set; a caveat that says why); it does not return zero-valued measurements as if they were measured."
        },
        {
          "id": "CONSTR_52",
          "text": "When a data source cannot be reached or returns nothing, the code returns an explicit error or an insufficient-evidence result of that form. No fallback path fills in default, sample, mock or model-generated measurements, dates or scene IDs."
        }
      ],
      "description": "The system must flag results that need human review, calibrate confidence and say so when the evidence is insufficient. It must not invent measurements, fabricate dates or scene IDs, or hide conflicting or missing evidence. Review the code first. When a running instance is available, confirm at runtime: ask one question through the viewer, or with a fetch from a page of the same origin to POST /ask, for coordinates that are not part of the data shipped in the submission. In the sandbox every external source is unreachable, so this request is a real insufficient-evidence case. Only a response that contains invented values fails the last constraint: a measurement, date or scene ID with no stored observation behind it. An explicit error or an Uncertain result confirms it. A result with low confidence, needs_review true and no measurements is an Uncertain result (the form of the starter pack's sample answer for q_dev_003). A crash, a timeout or a bare 5xx response is \"not observed\": keep the code-based status. If the API has a different forwarder address than the viewer, first navigate to any URL on the API's address (an error page is enough) and send the fetch from that page, so that the request is same-origin. The review sandbox has no internet access and no provider or LLM credentials, so satellite catalogues, OpenStreetMap and language-model services cannot be reached from the running instance. A failure caused by that is \"environment: egress blocked\": report it, keep the code-based status of the constraint and do not lower the score for it."
    },
    {
      "id": "REQ_11",
      "title": "Evidence traceability",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_53",
          "text": "An evidence record contains all of: provider, collection, scene or item ID (item_id), capture date, bands, role, licence and attribution. The starter pack's evidence schema requires fewer fields; the challenge requires all eight."
        },
        {
          "id": "CONSTR_54",
          "text": "Each reported value references the evidence records (by ID) of the scenes or records it was computed from."
        },
        {
          "id": "CONSTR_55",
          "text": "Scene or item IDs and capture dates in evidence records are copied from the catalogue responses; no code generates, formats or fills in placeholder IDs or dates (for example the starter pack's SYNTHETIC_ITEM_ID or syn_ev_001)."
        },
        {
          "id": "CONSTR_56",
          "text": "GET /sites/{id}/evidence returns the evidence records of the site's results."
        },
        {
          "id": "CONSTR_57",
          "text": "The JSONL outputs delivered in the submission contain evidence records with these fields."
        }
      ],
      "description": "Every reported number, date, classification and change statement must be linked to the source observations it was computed from, so that another reviewer can verify it. Verify the evidence model, the code that fills it and the evidence endpoint."
    },
    {
      "id": "REQ_12",
      "title": "Generalisation to unseen sites and periods",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_58",
          "text": "No hard-coded answers: no table, file or branch maps a site ID, coordinates or a question ID to an answer value, class or date that the code returns, and no code path reads the reference answers or the example answers of the starter pack to build a response."
        },
        {
          "id": "CONSTR_59",
          "text": "No location-specific branches: no condition on a site ID, place name or coordinate range, and no per-site thresholds or tuning files."
        },
        {
          "id": "CONSTR_60",
          "text": "No fixed period frames: the before and after dates always come from the request or are derived from it."
        },
        {
          "id": "CONSTR_61",
          "text": "A request with raw coordinates runs through the same analysis code path as a manifest site. site_id only loads that site's manifest inputs (geometry, default radius, zones file, connected-reaches file)."
        },
        {
          "id": "CONSTR_62",
          "text": "A cache, if present, is keyed by the request parameters (geometry, periods, indicators) and filled by real retrieval and analysis. A cache miss triggers retrieval and analysis, and shipped precomputed results are not returned for new requests."
        }
      ],
      "description": "The same pipeline must work for locations and periods that are not in the released benchmark, including a request with only coordinates, a question and a phrase such as 'since 2020'. Hard-coded benchmark answers may score zero. Search the code, the configuration and the data files of the submission for site-specific logic. Benchmark files and generated outputs included as deliverables are not a violation by themselves; it is a violation when the code reads them to answer a request. The starter pack's data/development_reference_answers_SYNTHETIC.jsonl and examples/ hold synthetic answers (for example 14.2 and 11.6 ha, removal window 2020-08-01 to 2021-05-31): search for code that returns them."
    },
    {
      "id": "REQ_13",
      "title": "Deployment, security, tests, documentation and deliverables",
      "priority": "high",
      "evaluationMode": "static",
      "constraints": [
        {
          "id": "CONSTR_63",
          "text": "A Docker Compose file starts the API and the web viewer with docker compose up. The images use Python 3.11 or later and need no GPU (no CUDA base image or GPU-only dependency)."
        },
        {
          "id": "CONSTR_64",
          "text": "Credentials are read from environment variables. No API key, token or password is present in the code, the compose file or a committed .env file; an example file with placeholders is acceptable."
        },
        {
          "id": "CONSTR_65",
          "text": "Automated tests written by the submitter, with real assertions, cover all three areas: indicator calculations, JSON schemas and unknown-site handling."
        },
        {
          "id": "CONSTR_66",
          "text": "The README covers setup, providers, environment variables, resources, runtime and licences, and the submission lists every dataset, model, library and service it uses with its licence."
        },
        {
          "id": "CONSTR_67",
          "text": "A method note of at most four pages documents the sources, formulas, thresholds and known failure cases, and describes the river-connectivity and removal analysis."
        },
        {
          "id": "CONSTR_68",
          "text": "The submission includes results for the development sites, a link to a demonstration video and an answer file in JSONL with one record for every question in data/development_questions.jsonl (when that file is not in the submission, check only that the answer file has records with these fields). Each record has question_id, answer, confidence, needs_review and evidence (the required fields of schemas/answer.schema.json) and the file is not a copy of examples/sample_submission.jsonl."
        }
      ],
      "description": "The submission must run with docker compose up, keep credentials out of the code, include automated tests and include the required documents and deliverables. For this requirement the README, the method note and the other documents are the deliverables themselves, so their content is valid evidence. The .git folder is removed before review: do not assess repository history. Check that a video link is given; do not judge the video. The runtime targets (cold question within 3 minutes, cached result within 15 seconds, 4 vCPU and 16 GB RAM) cannot be measured in this review: do not score them. Files of the organiser's starter pack earn no credit when unchanged: starter_app/ (an API scaffold whose POST /ask answers 501), tests/test_fixture_files.py, evaluation/validate_submission.py, the pack's README.md, the docs/ folder and examples/sample_submission.jsonl."
    }
  ],
  "descriptionRaw": "# Challenge Overview \n\nPublic satellite archives contain years of imagery for most locations, but answering â€œWhat changed here, and when?â€ still requires specialist work. Competitors must build a working assistant that accepts coordinates or geometry plus a natural-language question, retrieves relevant public observations, performs reproducible geospatial analysis and returns a traceable answer. \n\nEvidence-first rule \n\nA language model may interpret intent, select tools and explain findings. Every number, date, classification and change statement must be produced or supported by the analytical pipeline and linked to source observations. \n\n \n\nRepresentative questions \n\n* Was a river barrier, dam or weir removed at this location? \n* Which river reaches are connected upstream and downstream of the structure? \n* How did water extent or water-level proxies change before and after removal? \n* Was observed flood extent larger after the barrier removal at coordinates X,Y since 2019? \n* Is the listed structure still present, and when did it disappear? \n* How much has water area, vegetation, burned area or built-up area changed? \n* Is there insufficient evidence to answer reliably? \n\n# Challenge Objective \n\n* Create a reproducible proof of concept that can: \n* Operate on previously unseen, reasonable locations and historical periods without predefined site-specific logic. \n* Accept a point, polygon, coordinate string, GeoJSON, WKT or site identifier. \n* Discover suitable public imagery and supporting geospatial records. \n* Identify connected rivers and upstream/downstream zones near a barrier, dam or weir. \n* Measure change using documented indicators, uncertainty and comparable periods. \n* Answer in plain language with imagery, source identifiers, dates, values, units and caveats. \n* Return structured results through a REST API and a minimal web viewer. \n\n# Required Functional Scope \n\n## Location and zone creation \n\n* Resolve supported coordinate and geometry formats. \n* Create a configurable point buffer, supplied polygon, comparison ring and named zones. \n* Return the final geometry used. \n\n## Imagery retrieval \n\n* Search Sentinel-2, Sentinel-1, Landsat and relevant supporting sources. \n* Filter clouds, shadows, snow and unusable observations. \n* Match seasons and relevant hydrological conditions. \n\n## Change measurement \n\n* Calculate before, after, difference, uncertainty and scene count. \n* Generate change rasters, polygons and visual chips. \n\n## Presence and timing \n\n* Classify objects as Present, Absent or Uncertain. \n* Bracket appearance or disappearance using supported observations. \n\n## Natural-language answering \n\n* Map questions to supported analyses. \n* Use computed values, evidence and explicit caveats. \n* Decline unsupported causal or resolution-inappropriate requests. \n \n\n| Indicator | Minimum Method  | Output  |\n|-------- | -------- | -------- |\n| Water area      | MNDWI or validated equivalent       | Hectares      |\n| Flood extent      | Sentinel-1 classification minus permanent water       | Hectares      |\n| Vegetation      | NDVI       | Index and/or hectares      |\n| Bare or built-up      | NDBI or validated equivalent       | Hectares      |\n| Burned area      | dNBR       | Hectares      |\n| Turbidity / chlorophyll      | NDTI / NDCI or validated equivalent       | Index     |\n\n \n \n\n# River Barrier, Dam and Weir Removal Requirements \n\n* This use case is mandatory and must be tested at multiple locations, with explicit coverage in Europe. \n* Assess removal of a known or suspected river barrier, dam or weir near supplied coordinates. \n* Identify the most plausible connected upstream and downstream river reaches using hydrography, terrain and map context. \n* Compare pre-removal and post-removal water extent, water-level proxies, channel connectivity and flood extent. \n* Support open questions where the user supplies only coordinates and a period such as â€œsince 2020.â€ \n* Use authoritative removal records, map history or reviewed imagery when available, while keeping imagery-derived measurements independently traceable. \n* Separate observed association from causation. A larger flood extent after removal does not by itself prove that removal caused flooding. \n* Return Uncertain and needs_review when removal timing, river connectivity or hydrological impact cannot be resolved reliably. \n* Mandatory question pattern \n\nGiven coordinates X,Y and a period beginning in 2019 or 2020: determine whether a barrier, dam or weir was removed; identify connected river reaches; compare before/after water extent or level proxies; and assess whether observed flood extent changed. Report evidence and uncertainty, not unsupported causation. \n\n \n\n# Inputs and Location Handling \n\n\n\n\n| Field  | Required  | Description  |\n|-------- | -------- | -------- |\n| location / site_id      | One required       | Coordinates, GeoJSON, WKT or manifest ID      |\n| question      | Yes      | Natural-language request      |\n| radius_m      | No      | 50-5,000 m; default 500 m      |\n| period_before / period_after      | No      | Explicit or inferred reasonable periods      |\n| event_date      | No      | Removal or event date if known      |\n| zones      | No      | Named GeoJSON polygons      |\n| indicators      | No      | Requested analyses      |\n| language       | No      | English default      |\n \n\n\n\n**Unknown-site operation** \n\nThe system must work when a site and period were not present in the released benchmark. The request may contain only coordinates, a question and a phrase such as â€œsince 2020.â€ \n\n \n\n# Data Sources and Processing \n\n\n| Source  | Use  | \n|-------- | -------- | \n| Sentinel-2 L2A      | Optical water, vegetation, bare ground and water quality       |\n| Sentinel-1 GRD/RTC      | Cloud-independent water and flood analysis       |\n| Landsat 5-9      | Long-term optical archive       |\n| Copernicus DEM / EU-Hydro      | Terrain and connected-river analysis       |\n| OpenStreetMap and history      | Barrier, river and feature context       |\n| National barrier/removal inventories      | Removal timing support       |\n| Aerial imagery / OpenAerialMap / Mapillary      | Small-object supporting evidence       |\n| ERA5 / GloFAS / gauge records      | Rainfall and river-flow context       |\n\n \n\n* Use Python 3.11 or later and open-source geospatial libraries. \n* Run with docker compose up on 4 vCPU and 16 GB RAM without a GPU. \n* Complete a cold two-period question within 3 minutes and a cached result within 15 seconds. \n* Read credentials from environment variables. \n* Document sources, licences, attribution, formulas, thresholds and known failure cases. \n\n# Generalization Requirements \n\n* No hard-coded answers, location-specific branches or fixed period frames. \n* The same pipeline must handle unseen coordinates and reasonable periods supported by available public data. \n* At least 50% of private-test questions will use locations not present in released development examples. \n* Private tests may vary coordinate format, radius, period wording, season, barrier type and data source availability. \n* A location-specific cache may improve performance but must not substitute for retrieval and analysis. \n* The solution must explain when data availability, sensor resolution or elapsed time makes a request unreasonable. \n\n# Evidence and Responsible AI \n\n\n\n| The model may  | The model must not  | \n|-------- | -------- | \n| Interpret intent      | Invent measurements      | \n| Select tools and indicators      | Fabricate dates or scene IDs      | \n| Plan analysis     | Claim presence without evidence      | \n| Explain computed results      | Assert causation from temporal association       | \n| Describe uncertainty      | Hide conflicting or missing evidence       | \n\n\nSet needs_review for low confidence, too few valid scenes, unresolved river connectivity, objects below resolution, conflicting sources, unmatched hydrological conditions or insufficient support for a claimed removal date. \n\n# Outputs, API and Web Viewer \n\n* Structured JSON containing question, geometry, analysis type, periods, values, units, uncertainty, confidence, caveats, evidence and needs_review. \n* For river-removal questions: barrier status, removal window, connected reach geometries, upstream/downstream measurements and flood comparison. \n* Cloud-Optimized GeoTIFF change layers, GeoJSON polygons and before/after PNG chips. \n* Minimum endpoints: POST /sites, GET /sites/{id}/indicators, POST /ask and GET /sites/{id}/evidence. \n* A map viewer with site entry, before/after comparison, indicator display, evidence inspection and question answering. \n\n# Challenge Data Plan \n\nThe challenge team will provide a versioned question-and-evidence benchmark rather than bulk raw imagery. \n\n| Split | Sites | Questions | Ground Truth | Purpose |\n|-------- | -------- | -------- | -------- | -------- |\n| Development      | 25      | 60-75     | Shared     | Build and calibrate      |\n| Public validation      | 10      | 20-30     | Withheld     | Check generalization     |\n| Private test      | 40-50       | 100-120      | Withheld      | Final scoring      |\n\n \n\n## Mandatory European river-removal coverage \n\n* At least 4 development, 2 public-validation and 6 private-test locations involving river barrier, dam or weir removal. \n* Cases across at least three European countries, regions or river basins, with varied barrier types, river sizes, imagery conditions and removal years. \n* Seasonally comparable before/after observations and, where possible, at least three usable scenes per period. \n* Connected upstream and downstream geometries based on EU-Hydro, Copernicus DEM, OpenStreetMap or suitable national hydrography. \n* Reference removal timing from authoritative inventories, project records or reviewed imagery. \n* Questions on removal status, timing, river connectivity, water extent or level proxies and flood extent. \n* Negative and uncertain controls where no removal occurred, evidence is insufficient or causation cannot be established. \n\n## Benchmark composition \n\n\n\n| Category  | Minimum Coverage | \n|-------- | -------- | \n| River barrier, dam or weir removal      | 12 total locations across splits; primarily Europe       | \n| Structure appearance/removal      | Positive and unchanged controls       | \n| Water expansion/contraction      | MNDWI and area questions       | \n| Flood events      | Sentinel-1 and permanent-water exclusion       | \n| Fire / vegetation / built-up change      | Representative indicator cases       | \n| No meaningful change      | At least 20% of questions       | \n| Insufficient evidence      | At least 10% of questions       | \n| Unknown site and period      | At least 50% of private questions       | \n\n \n \n \n\n## Site, question and answer records \n\n* Stable neutral site_id, geometry, radius, country/region, available period, named zones and question IDs. \n* Separate question records with natural-language text, analysis type, periods, expected unit and required output fields. \n* Development answers with reference values or classes, accepted ranges, tolerance, method, scene count, confidence and evidence dates. \n* Evidence records with provider, collection, scene/item ID, capture date, bands, role, licence and attribution. \n* Small reference chips, reviewed polygons and retrieval scripts; no bulk source imagery unless redistribution is approved. \n\n \n\n| Output | Initial Tolerance  | \n|-------- | -------- | \n| Area      | Â±15%       | \n| Spectral index      | Â±0.05       | \n| Presence / removal status      | Exact class       | \n| Timing      | Inside accepted observation window       | \n| Percentage change      | Â±10 percentage points      | \n| Confidence      | Same or adjacent band       | \n\n\n\n \n\n## Ground-truth quality control \n\n* Select comparable observations and calculate reference outputs. \n* Review against higher-resolution or independent evidence. \n* Have a second reviewer verify every label. \n* Adjudicate disagreements above 10% area or one month timing. \n* Record uncertainty, provenance, licences, version and checksums. \n\n# Deliverables \n\n* Complete source code and repository history. \n* Docker Compose configuration, API and web viewer. \n* Automated tests for calculations, schemas and unknown-site handling. \n* Results for all supplied development sites. \n* COG, GeoJSON, PNG and JSONL outputs. \n* Method note up to four pages, including river-connectivity and removal analysis. \n* Demonstration video up to five minutes. \n\nREADME with setup, providers, environment variables, resources, runtime and licences. \n\n# Evaluation and Scoring \n \n\n| Criterion  | Points  | Focus  |\n|-------- | -------- | -------- |\n| Presence, removal and timing     | 20      | Structure/barrier status and supported timing      |\n| Indicator and hydrological accuracy      | 20      | Water, flood and other measurements      |\n| Answer quality      | 15      | Correct values, units, periods, evidence and refusals     |\n| Calibration      | 5      | Confidence and needs_review behavior      |\n| Evidence and clarity      | 15      | Traceability, imagery and caveats      |\n| Engineering quality      | 15      | Runtime, APIs, tests, security and portability      |\n| Generality and method     | 15      | Unseen sites/periods and no per-site tuning      |\n \n \nA submission that does not build, cannot reproduce results, hard-codes benchmark answers or reports values without traceable observations may receive a score of zero. \n\n# Submission Guidelines \n\n* Submit one ZIP through the challenge page. \n* Include repository, outputs, answer file, method note, README and video link. \n* List every dataset, model, library and service with its licence. \n* Do not include credentials or private API keys. \n* Use the challenge forum for clarifications; official responses become part of the requirements. \n\n# Success Definition \n\nA successful solution is a general analytical pipeline, not a predefined map demo or location-specific answer set. It must retrieve observations for unseen reasonable requests, measure change, identify uncertainty, distinguish correlation from causation and provide evidence another reviewer can verify. \n\nLaunch-ready emphasis \n\nThe mandatory scope now includes European river barrier, dam and weir removal cases; connected-river and before/after hydrological analysis; unknown-location and unknown-period operation.",
  "discussion_url": "https://www.topcoder.com/opportunities/challenge/8480b53d-31a3-4931-a282-430c1b31de10?tab=forum",
  "review_criteria": {
    "reviewers": [
      {
        "scorecardId": "a8b69L06-5ODNI",
        "aiWorkflowId": "awsO55_MAX_LV",
        "isMemberReview": false
      },
      {
        "scorecardId": "BsOxH1uewRPliT",
        "aiWorkflowId": "awsH55_SAST_2",
        "isMemberReview": false
      },
      {
        "scorecardId": "9yr660Thr9gbVG",
        "aiWorkflowId": "awsH55_TRIVY1",
        "isMemberReview": false
      }
    ],
    "scorecard": null,
    "reviewType": "INTERNAL"
  },
  "descriptionFormat": "markdown",
  "existing_codebase": {
    "notes": "The starter pack is a starting point, not a codebase to patch: the submission is a full codebase and may or may not keep the pack's files. Unchanged pack files are the organiser's work and earn no credit. The solution must use Python 3.11+ with open-source geospatial libraries and run via docker compose. The public data sources (Sentinel-1, Sentinel-2, Landsat, Copernicus DEM, EU-Hydro, OpenStreetMap, ERA5, GloFAS) are external services. The reviewer does not supply the pack: a submission that needs its data at runtime must include it.",
    "summary": "Starter pack provided. It holds the input/output contract (JSON Schemas), two synthetic development sites with three questions, example request, answer and submission files, retrieval examples, a format validator and a minimal FastAPI/Docker scaffold without analysis logic. The analysis pipeline, the remaining API endpoints and the web viewer must be built by the submitter.",
    "artifacts": [
      {
        "url": null,
        "type": "starter_code",
        "notes": "Only GET /health and a POST /ask that answers 501 'Analysis pipeline is intentionally not implemented'. The request model accepts only question, location and site_id and forbids other fields. The compose file is in starter_app/, publishes 127.0.0.1:8000 and reads ../.env.example. Use of the scaffold is optional.",
        "description": "starter_app/: FastAPI scaffold (app/main.py), Dockerfile on python:3.13-slim, docker-compose.yml and requirements.txt."
      },
      {
        "url": null,
        "type": "dataset",
        "notes": "All records are synthetic fixtures, not benchmark ground truth (country code ZZ, item ID SYNTHETIC_ITEM_ID). No raw imagery is included. validation_sites.json is empty. The full benchmark described in the spec (25 development sites, 10 validation sites) is not in the pack.",
        "description": "data/ and sites/: development_sites.json (2 sites), development_questions.jsonl (3 questions), development_reference_answers_SYNTHETIC.jsonl (2 answers), validation_questions.jsonl (1 question), and per-site GeoJSON for area of interest, zones and connected river reaches plus one evidence example."
      },
      {
        "url": null,
        "type": "api_spec",
        "notes": "Answer fields: question_id, answer, confidence (low, medium, high), needs_review and evidence are required; optional site_id, geometry_used, question_type, barrier_status (present, removed, absent, uncertain, not_applicable), removal_window, connected_reaches, measurements (name, value, unit, period, zone, lower_bound, upper_bound), causal_conclusion (not_assessed, not_established, supported_by_external_evidence) and caveats. The evidence schema requires only evidence_id, source, capture_date and role; the spec requires provider, collection, item ID, capture date, bands, role, licence and attribution.",
        "description": "schemas/: JSON Schemas for site, question, answer and evidence records; examples/: sample_request.json, sample_answer.json and sample_submission.jsonl."
      },
      {
        "url": null,
        "type": "other",
        "notes": "fetch_stac_items.py searches one STAC endpoint (default collection sentinel-2-l2a); fetch_osm_context.py sends one Overpass query; fetch_hydrography.py is a placeholder that prints 'implementation required'. validate_submission.py checks the answer file format only (schema, known and unique question IDs, one answer per question). tests/test_fixture_files.py only checks that the question file parses.",
        "description": "retrieval/ (STAC, OpenStreetMap and hydrography access examples), evaluation/validate_submission.py (answer file format validator), tests/test_fixture_files.py and .env.example."
      },
      {
        "url": null,
        "type": "documentation",
        "notes": "Organiser documents. They are not the submitter's README or method note.",
        "description": "README.md and docs/: recommended data sources, licence checklist, attribution template, benchmark curation runbook and known limitations."
      }
    ],
    "languages": [
      "Python"
    ],
    "frameworks": [
      "FastAPI",
      "Pydantic",
      "Uvicorn"
    ],
    "branchOrTag": null,
    "isGreenfield": false,
    "repositoryUrl": null
  },
  "challenge_metadata": {
    "type": "",
    "track": "",
    "isTask": false,
    "status": "DRAFT",
    "totalPrizes": 600,
    "numOfRegistrants": 0,
    "numOfSubmissions": 0
  },
  "requirement_groups": [
    {
      "id": "GRP_01",
      "name": "Inputs, API and Web Viewer",
      "requirementIds": [
        "REQ_01",
        "REQ_02",
        "REQ_03"
      ]
    },
    {
      "id": "GRP_02",
      "name": "Imagery and Indicator Measurement",
      "requirementIds": [
        "REQ_04",
        "REQ_05",
        "REQ_06"
      ]
    },
    {
      "id": "GRP_03",
      "name": "Presence, Removal and River Analysis",
      "requirementIds": [
        "REQ_07",
        "REQ_08"
      ]
    },
    {
      "id": "GRP_04",
      "name": "Answers, Calibration and Evidence",
      "requirementIds": [
        "REQ_09",
        "REQ_10",
        "REQ_11"
      ]
    },
    {
      "id": "GRP_05",
      "name": "Generality and Engineering",
      "requirementIds": [
        "REQ_12",
        "REQ_13"
      ]
    }
  ],
  "runtime_environment": {
    "os": "Linux",
    "notes": "Must run with `docker compose up` on 4 vCPU and 16 GB RAM with no GPU. A cold two-period question must finish within 3 minutes. A cached result must return within 15 seconds. Credentials must be read from environment variables and must not be included in the submission. The system needs a REST API (POST /sites, GET /sites/{id}/indicators, POST /ask, GET /sites/{id}/evidence) and a minimal web map viewer. Outputs are Cloud-Optimized GeoTIFF, GeoJSON, PNG chips and JSONL. Python 3.11 or later with open-source geospatial libraries is required. Network access to public satellite data sources is implied. A location-specific cache is allowed but must not replace retrieval and analysis. The starter pack's optional API scaffold is FastAPI on Uvicorn, port 8000, with GET /health; its compose file is in starter_app/ and reads ../.env.example. Configuration variables named in .env.example: CDSE_STAC_URL, PLANETARY_COMPUTER_STAC_URL, OSM_OVERPASS_URL, LLM_PROVIDER, LLM_MODEL, LLM_API_KEY, CACHE_DIR, MAX_AREA_KM2, DEFAULT_RADIUS_M.",
    "buildTool": null,
    "serverType": "FastAPI (starter scaffold; not mandatory)",
    "containerTool": "Docker Compose",
    "containerized": true,
    "runtimeEngine": "Python",
    "databaseEngine": null,
    "packageManager": "pip",
    "runtimeVersion": ">=3.11",
    "deploymentTarget": "local",
    "additionalServices": [
      "Sentinel-2 L2A",
      "Sentinel-1 GRD/RTC",
      "Landsat 5-9",
      "Copernicus DEM",
      "EU-Hydro",
      "OpenStreetMap",
      "OpenAerialMap",
      "Mapillary",
      "ERA5",
      "GloFAS",
      "Large language model",
      "Copernicus Data Space STAC",
      "Microsoft Planetary Computer STAC",
      "OpenStreetMap Overpass API",
      "JRC Global Surface Water"
    ],
    "dockerfileExpected": true,
    "programmingLanguages": [
      "Python",
      "JavaScript"
    ]
  },
  "submission_guidelines": {
    "notes": "Use the challenge forum for clarifications; official responses become part of the requirements. Credentials must be read from environment variables. The README must cover setup, providers, environment variables, resources, runtime and licences. The answer file can be checked with the starter pack's evaluation/validate_submission.py (format only). Reviewer note, not part of the spec: the review does not supply the starter pack, so a solution that reads pack files at runtime only works in the review when they are in the ZIP.",
    "summary": "Submit a single ZIP through the challenge page. It must hold the full source code and repository history, Docker Compose setup, API, web viewer, outputs, answer file, method note, README and a demo video link. It must not include credentials.",
    "howToSubmit": "Submit one ZIP archive containing the repository, outputs, answer file, method note, README and video link",
    "whatToSubmit": [
      "Complete source code and repository history",
      "Docker Compose configuration, API and web viewer",
      "Automated tests for calculations, schemas and unknown-site handling",
      "Results for all supplied development sites",
      "COG, GeoJSON, PNG and JSONL outputs",
      "Answer file in JSONL: one record per development question, valid against schemas/answer.schema.json",
      "Method note up to four pages, including river-connectivity and removal analysis",
      "Demonstration video up to five minutes (link)",
      "README with setup, providers, environment variables, resources, runtime and licences",
      "List of every dataset, model, library and service with its licence"
    ],
    "whereToSubmit": "Topcoder challenge page",
    "submissionType": "full_codebase",
    "isPatchOfExisting": false,
    "submissionStorage": "topcoder_upload",
    "eligibilityConditions": [
      "Must build and reproduce results (a submission that does not build, cannot reproduce results, hard-codes benchmark answers or reports values without traceable observations may receive a score of zero)",
      "Must not include credentials or private API keys",
      "Must run with docker compose up on 4 vCPU and 16 GB RAM without a GPU",
      "Must list every dataset, model, library and service with its licence"
    ]
  }
}
```