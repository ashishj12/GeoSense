# API and worked examples

The [health check](http://127.0.0.1:8000/health), [OpenAPI definition](http://127.0.0.1:8000/openapi.json) and [canonical schemas](../schemas/) describe the service. These examples use a POSIX shell.

```sh
curl -H 'Content-Type: application/json' -d '{"location":[45.01,10.01],"radius_m":1000}' http://127.0.0.1:8000/sites
curl -H 'Content-Type: application/json' -d '{"site_id":"dev_site_002","question":"Has water extent changed here since 2020?"}' http://127.0.0.1:8000/ask
curl http://127.0.0.1:8000/sites/dev_site_002/indicators
curl http://127.0.0.1:8000/sites/dev_site_002/evidence
```

## Inputs

Use one of `location` or `site_id`. Coordinate pairs take latitude first. GeoJSON and WKT use longitude first. Points default to 500 m or the manifest radius and accept 50–5,000 m. Supply `period_before` and `period_after` as years or ISO date ranges with shared calendar months. An event date selects adjacent years. Without dates, the default uses the last two complete years within the manifest end.

## Reading a response

An excerpt of `values.water` from a live development run, rounded for readability, illustrates why the absolute uncertainty matters.

```json
{"before":0.08,"after":0.6,"difference":0.52,"unit":"ha","uncertainty":0.82,"scene_count":[3,3],"status":"within sensitivity"}
```

The increase falls within sensitivity. Its direction remains unresolved. Keep the full response for a specific run. Both site GET routes return the latest result and accept `?question_id=` to reject stale reads. The response includes `X-Site-ID` and `X-Analysis-Cache`. GET `/artifacts/{name}` downloads a content-addressed file. GET `/reports` reads saved runs. GET `/example` returns a sample input only.

## Test data

The organizer supplied two site definitions and three development questions in data/. The starter includes templates and reference geometries in challenge/. A separate sites/ collection was unavailable. The inventory of reviewed records is separate from the development questions. Saved reports are read through /reports only. Live requests always resolve the supplied geometry and periods.

| Question | Input | What to inspect |
| --- | --- | --- |
| Was the dam removed since 2019? | 48.5786, -1.2336 with 1500 m radius | Vezins publication dates, reported work years, directed reaches and missing observations |
| Was a weir removed since 2020? | 52.844759, -1.617360 with 1300 m radius | Dove Cliff documentary evidence and river review flag |
| Compare vegetation and water between 2020 and 2024 | POINT (10.6065 45.5214) | Source dates and evidence IDs |
| What is the water temperature? | Any valid location | Unsupported request |

For a local PowerShell smoke test after startup, run

```powershell
$body = @{ location = @(45.01,10.01); question = 'Has water extent changed since 2020?' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType application/json -Body $body
```

## Named zones

For named zones, send an array of objects with name and geometry. Each polygon must lie inside the study area and have a unique name. Register with POST /sites and reuse the returned site_id. A one-off radius override does not replace the registered default.

## Request errors

A 409 means another analysis replaced the latest result for that site. A 429 means both worker slots are busy. Retry once a request finishes.
