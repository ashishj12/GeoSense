import { useRef, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "./style.css";
import type { Geometry } from "geojson";

type Site = {
  radius_m: number;
  site_id: string;
  geometry: Geometry;
  ring: Geometry;
  zones: { geometry: Geometry; name: string }[];
};
type Row = {
  name: string;
  before: number;
  after: number;
  difference: number;
  uncertainty: number;
  unit: string;
  scene_count: number[];
  artifacts: Record<string, string>;
  dates: string[][];
  status: string;
};
type Evidence = {
  provider: string;
  collection: string;
  scene_or_item_id: string;
  capture_date: string;
  role: string;
  bands: string[];
  licence: string;
  attribution: string;
  evidence_id: string;
};
type Report = Answer & {
  question_id: string;
  question: string;
  geometry: Geometry;
  values: Record<string, Row>;
  evidence: Evidence[];
};
type Answer = {
  answer: string;
  confidence: string;
  needs_review: boolean;
  caveats: string[];
  barrier_status?: string;
  connected_reaches?: Record<string, Geometry>;
  removal_window?: object;
  upstream_downstream_measurements?: object;
  flood_comparison?: object;
};
async function api<T>(
  path: string,
  signal: AbortSignal,
  data?: object,
): Promise<T> {
  const r = await fetch(path, {
    signal,
    ...(data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {}),
  });
  const value = await r.json();
  if (!r.ok) throw Error(value.detail || "Request failed. Try again.");
  return value;
}
function MapView({
  site,
  answer,
  pick,
}: {
  site?: Site;
  answer?: Answer;
  pick: (s: string) => void;
}) {
  const map = useRef<L.Map | null>(null);
  const draw = useRef<L.FeatureGroup | null>(null);
  const choose = useRef(pick);
  choose.current = pick;
  const [center, setCenter] = useState("");
  const [detail, setDetail] = useState(false);
  useEffect(() => {
    const m = L.map("map", {
      worldCopyJump: true,
      zoomAnimation: false,
      fadeAnimation: false,
      attributionControl: false,
      minZoom: 1,
    }).setView([29, 12], 2);
    map.current = m;
    const grid = L.layerGroup().addTo(m);
    let coast: L.GeoJSON | undefined;
    const redraw = () => {
      const c = m.getCenter().wrap();
      setCenter(c.lat.toFixed(4) + ", " + c.lng.toFixed(4));
      const close = m.getZoom() > 5;
      setDetail(close);
      if (coast) {
        if (close) coast.remove();
        else coast.addTo(m);
      }
      grid.clearLayers();
      const b = m.getBounds(),
        step = 10 ** Math.floor(Math.log10((b.getEast() - b.getWest()) / 3));
      const line = (points: L.LatLngExpression[]) =>
        L.polyline(points, {
          color: "#739998",
          weight: 1,
          opacity: 0.25,
          interactive: false,
        }).addTo(grid);
      for (
        let x = Math.ceil(b.getWest() / step) * step;
        x < b.getEast();
        x += step
      )
        line([
          [b.getSouth(), x],
          [b.getNorth(), x],
        ]);
      for (
        let y = Math.ceil(b.getSouth() / step) * step;
        y < b.getNorth();
        y += step
      )
        line([
          [y, b.getWest()],
          [y, b.getEast()],
        ]);
    };
    m.on("moveend", redraw);
    m.on("click", (e) => {
      const p = e.latlng.wrap();
      choose.current(p.lat.toFixed(6) + ", " + p.lng.toFixed(6));
    });
    L.control.scale({ imperial: false }).addTo(m);
    draw.current = L.featureGroup().addTo(m);
    fetch("/land.geojson")
      .then((r) => r.json())
      .then((data) => {
        coast = L.geoJSON(data, {
          interactive: false,
          style: {
            weight: 1,
            color: "#85a49d",
            fillColor: "#f9faf4",
            fillOpacity: 1,
          },
        });
        redraw();
      });
    redraw();
    const resize = new ResizeObserver(() => {
      m.invalidateSize();
      if (draw.current?.getBounds().isValid()) fit();
    });
    resize.observe(m.getContainer());
    return () => {
      resize.disconnect();
      m.remove();
    };
  }, []);
  function fit() {
    const bounds = draw.current?.getBounds();
    if (bounds?.isValid())
      map.current?.fitBounds(bounds, {
        paddingTopLeft: [48, 40],
        paddingBottomRight: [48, 88],
        animate: false,
      });
    else map.current?.setView([29, 12], 2);
  }
  useEffect(() => {
    const layer = draw.current!;
    layer.clearLayers();
    if (!site) return;
    const add = (geo: Geometry, color: string, dashArray?: string) =>
      L.geoJSON(geo, {
        interactive: false,
        style: { color, weight: 2, fillOpacity: 0.13, dashArray },
      }).addTo(layer);
    if (site.ring) add(site.ring, "#52636a", "5 5");
    add(site.geometry, "#17665d");
    site.zones.forEach((z) => add(z.geometry, "#946200"));
    for (const side of ["upstream", "downstream"]) {
      const g = answer?.connected_reaches?.[side];
      if (g)
        add(
          g,
          side === "upstream" ? "#385298" : "#007ca4",
          side === "upstream" ? "7 3" : undefined,
        );
    }
    fit();
  }, [site, answer]);
  return (
    <section className="mapbox" aria-label="Study area map">
      <div
        id="map"
        aria-label="Select a point or enter coordinates in the form"
      />
      <button className="fit" onClick={fit}>
        {site ? "Fit area" : "World view"}
      </button>
      <div className="legend">
        {site ? (
          <>
            <i /> Study area {site.ring ? "　┄ 250 m ring" : ""}{" "}
            {site.zones.length > 0 && " · Gold zones"}{" "}
            {answer?.connected_reaches?.upstream &&
              " · Dashed upstream, solid downstream"}
          </>
        ) : (
          "Select a point on the map"
        )}
      </div>
      <div className="coords">
        {center}　·　
        {detail ? "Local grid · No basemap" : "Natural Earth · Leaflet"}
      </div>
    </section>
  );
}
function Comparison({ rows }: { rows: Row[] }) {
  const [name, select] = useState(rows[0].name);
  const row = rows.find((r) => r.name === name) || rows[0];
  return (
    <section>
      <h2>Observation comparison</h2>
      <label>
        Layer{" "}
        <select value={row.name} onChange={(e) => select(e.target.value)}>
          {rows.map((r) => (
            <option key={r.name}>{r.name}</option>
          ))}
        </select>
      </label>
      <div className="pair">
        {["before", "after"].map((key, i) => (
          <figure key={key}>
            <figcaption>
              {i ? "After" : "Before"} · {row.dates[i].join(", ")}
            </figcaption>
            {row.artifacts?.[key] ? (
              <img
                alt={row.name + " " + key + " chip unavailable"}
                src={"/artifacts/" + row.artifacts[key]}
              />
            ) : (
              "Not available"
            )}
          </figure>
        ))}
      </div>
      <p>
        Blue indicates{" "}
        {row.unit === "ha" ? "classified pixels" : "higher index values"}.
        Transparent pixels lack common observations.
      </p>
      {Object.entries(row.artifacts || {}).map(([key, id]) => (
        <a key={key} href={"/artifacts/" + id} download>
          {key} ↓
        </a>
      ))}
    </section>
  );
}
function Measures({ rows }: { rows: Row[] }) {
  return (
    <div className="table">
      <table>
        <thead>
          <tr>
            {[
              "Indicator",
              "Before",
              "After",
              "Change",
              "Unit",
              "Sensitivity ±",
              "Dates used",
            ].map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.name}>
              <th>{r.name}</th>
              {[
                r.before,
                r.after,
                r.difference,
                r.unit,
                r.uncertainty,
                r.scene_count.join(" / "),
              ].map((v, i) => (
                <td
                  key={i}
                  data-label={
                    [
                      "Before",
                      "After",
                      "Change",
                      "Unit",
                      "Sensitivity ±",
                      "Dates used",
                    ][i]
                  }
                >
                  {typeof v === "number" ? Number(v.toPrecision(4)) : v}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function River({ answer }: { answer: Answer }) {
  const window = answer.removal_window as {
    earliest?: string;
    latest?: string;
    reason?: string;
  };
  const data = answer.upstream_downstream_measurements as Record<
    string,
    Record<string, Row>
  >;
  return (
    <>
      <p>
        {window?.earliest
          ? window.earliest + " to " + window.latest
          : window?.reason}
      </p>
      {["upstream", "downstream"].map((side) => (
        <section key={side}>
          <strong>{side}</strong>
          {data?.[side] ? (
            <Measures
              rows={Object.entries(data[side])
                .filter(([, r]) => r.unit)
                .map(([name, r]) => ({ ...r, name }))}
            />
          ) : (
            <p>Not available</p>
          )}
        </section>
      ))}
      <details>
        <summary>River measurements and sources</summary>
        <pre>
          {JSON.stringify(
            {
              removal: answer.removal_window,
              reaches: data,
              flood: answer.flood_comparison,
            },
            null,
            2,
          )}
        </pre>
      </details>
    </>
  );
}
function Results({
  a,
  rows,
  evidence,
}: {
  a: Answer;
  rows: Row[];
  evidence: Evidence[];
}) {
  return (
    <article>
      <h2 tabIndex={-1}>Analysis result</h2>
      <strong className={a.needs_review ? "review" : ""}>
        {a.needs_review ? "Review needed · " : ""}
        {a.confidence} confidence
      </strong>
      {rows.length > 0 && <Measures rows={rows} />}
      <p>{a.answer}</p>
      {!rows.length && <p>Measurements and comparison chips unavailable.</p>}
      {a.barrier_status && (
        <details>
          <summary>Barrier · {a.barrier_status}</summary>
          <River answer={a} />
        </details>
      )}
      {rows.length > 0 && <Comparison rows={rows} />}
      <details>
        <summary>Evidence ({evidence.length})</summary>
        {evidence.length === 0
          ? "No source records retrieved."
          : evidence.map((e) => (
              <p key={e.evidence_id}>
                <b>
                  {e.collection} · {e.role}
                </b>
                <br />
                {e.provider} · {e.capture_date}
                <br />
                {e.scene_or_item_id}
                <br />
                {e.bands.join(", ")} · {e.licence} · {e.attribution}
              </p>
            ))}
      </details>
    </article>
  );
}
function Workspace() {
  const [location, locate] = useState(""),
    [question, ask] = useState(""),
    [radius, setRadius] = useState(""),
    [before, setBefore] = useState(""),
    [after, setAfter] = useState("");
  const [saved, save] = useState(false),
    [reports, setReports] = useState<Report[]>([]);
  useEffect(() => {
    fetch("/reports")
      .then((r) => r.json())
      .then(setReports)
      .catch(() => setReports([]));
  }, []);
  const [site, setSite] = useState<Site>(),
    [answer, setAnswer] = useState<Answer>(),
    [rows, setRows] = useState<Row[]>([]),
    [evidence, setEvidence] = useState<Evidence[]>([]);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [stage, status] = useState("");
  const ctrl = useRef<AbortController | null>(null);
  function pick(s: string) {
    if (!busy) {
      save(false);
      locate(s);
      setAnswer(undefined);
      setSite(undefined);
      setError("");
      status("");
    }
  }
  async function run(preview: boolean) {
    if (busy) return;
    const c = new AbortController();
    ctrl.current = c;
    const timeout = setTimeout(() => c.abort("timeout"), 180000);
    save(false);
    setBusy(true);
    setError("");
    setAnswer(undefined);
    status("Resolving location…");
    try {
      const l = location.trim();
      const body = {
        ...(/^[\w-]+$/.test(l)
          ? { site_id: l }
          : { location: /^[{[]/.test(l) ? JSON.parse(l) : l }),
        radius_m: radius ? Number(radius) : undefined,
        period_before: before || undefined,
        period_after: after || undefined,
        question: question || undefined,
      };
      const s = await api<Site>("/sites", c.signal, body);
      setSite(s);
      if (preview) {
        status("Area ready · " + s.radius_m + " m point radius");
        return;
      }
      status("Checking observations and comparing periods…");
      const a = await api<Answer>("/ask", c.signal, body);
      setAnswer(a);
      setRows([]);
      setEvidence([]);
      const path = "/sites/" + encodeURIComponent(s.site_id);
      const [r, e] = await Promise.all([
        api<Row[]>(path + "/indicators", c.signal),
        api<Evidence[]>(path + "/evidence", c.signal),
      ]);
      setRows(r);
      setEvidence(e);
      document
        .querySelector<HTMLElement>("article h2")
        ?.focus({ preventScroll: true });
      status(a.needs_review ? "Analysis needs review" : "Analysis complete");
    } catch (e) {
      status("");
      setError(
        c.signal.aborted
          ? c.signal.reason === "timeout"
            ? "Request timed out. Retry with a smaller area."
            : "Stopped waiting. Server work may continue."
          : e instanceof SyntaxError
            ? "Check your GeoJSON."
            : (e as Error).message,
      );
    } finally {
      clearTimeout(timeout);
      setBusy(false);
    }
  }
  return (
    <>
      <header>
        <strong>GeoSense</strong>
        <span>Satellite change analysis</span>
        <button onClick={() => document.querySelector("dialog")?.showModal()}>
          Help
        </button>
      </header>
      <dialog>
        <h2>Using GeoSense</h2>
        <p>
          Enter latitude, longitude or paste WKT or GeoJSON in longitude-first
          order. Use a manifest ID such as dev_site_001 to load a registered
          location. Preview the area before running a question.
        </p>
        <p>
          Use “latest” for the last 45 days versus a year earlier. Cloud cover
          and satellite revisits limit freshness. Sensitivity is an estimate,
          not a confidence interval. Map detail uses a local grid without
          external tiles.
        </p>
        <button onClick={() => document.querySelector("dialog")?.close()}>
          Close
        </button>
      </dialog>
      <main>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run(false);
          }}
        >
          <fieldset disabled={busy}>
            <h1>Study area</h1>
            <label>
              Location or site ID
              <input
                required
                value={location}
                onChange={(e) => pick(e.target.value)}
                placeholder="Latitude, longitude"
              />
            </label>
            <small>Coordinates, GeoJSON or WKT</small>
            <div className="radius">
              <label>
                Radius (m)
                <input
                  type="number"
                  placeholder="Default"
                  min="50"
                  max="5000"
                  value={radius}
                  onChange={(e) => {
                    setRadius(e.target.value);
                    pick(location);
                  }}
                />
              </label>
              <button
                disabled={!location}
                type="button"
                onClick={() => run(true)}
              >
                Preview area
              </button>
            </div>
            <details>
              <summary>Comparison periods</summary>
              <small>Year or YYYY-MM-DD/YYYY-MM-DD</small>
              <label>
                Before
                <input
                  value={before}
                  onChange={(e) => setBefore(e.target.value)}
                />
              </label>
              <label>
                After
                <input
                  value={after}
                  onChange={(e) => setAfter(e.target.value)}
                />
              </label>
            </details>
            <label htmlFor="question">Question</label>
            <textarea
              id="question"
              required
              minLength={5}
              maxLength={2000}
              rows={4}
              value={question}
              onChange={(e) => {
                ask(e.target.value);
                setAnswer(undefined);
                status("");
              }}
              placeholder="How has water area changed since 2020?"
            />
            <button
              type="button"
              className="example"
              onClick={() => {
                pick("45.01, 10.01");
                setRadius("1000");
                setBefore("");
                setAfter("");
                ask("Has water extent changed here since 2020?");
              }}
            >
              Load water example
            </button>
            <button className="primary">Run analysis</button>
            {reports.length > 0 && (
              <details>
                <summary>Saved development runs</summary>
                <small>Recorded outputs · no live request</small>
                {reports.map((item) => (
                  <button
                    key={item.question_id}
                    type="button"
                    className="report"
                    onClick={() => {
                      setSite({
                        geometry: item.geometry,
                        zones: [],
                      } as unknown as Site);
                      setAnswer(item);
                      setRows(
                        Object.entries(item.values)
                          .filter(([, r]) => r.unit)
                          .map(([name, r]) => ({ ...r, name })),
                      );
                      setEvidence(item.evidence);
                      save(true);
                      setError("");
                      status("Saved run · " + item.question_id);
                    }}
                  >
                    {item.question}
                  </button>
                ))}
              </details>
            )}
          </fieldset>
          {busy && (
            <button type="button" onClick={() => ctrl.current?.abort()}>
              Stop waiting
            </button>
          )}
          <p role="status">{stage}</p>
          {error && <p role="alert">{error}</p>}
        </form>
        <div className="work">
          <MapView site={site} answer={answer} pick={pick} />
          {saved && answer && (
            <div className="saved">
              Recorded development result · Live form inputs do not apply
            </div>
          )}
          {answer && <Results a={answer} rows={rows} evidence={evidence} />}
        </div>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<Workspace />);
