import { useState, useEffect, useRef } from "react";
import type { Row, Answer, Report } from "./api";
function Comparison({ rows }: { rows: Row[] }) {
  const [showSignal, setShowSignal] = useState(true);
  const [name, select] = useState(rows[0].name);
  const row = rows.find((r) => r.name === name) || rows[0];
  const signal = showSignal && row.source_display;
  return (
    <section>
      <h2>Observation comparison</h2>
      {rows.length > 1 && (
        <label>
          Layer{" "}
          <select value={row.name} onChange={(e) => select(e.target.value)}>
            {rows.map((r) => (
              <option key={r.name}>{r.name}</option>
            ))}
          </select>
        </label>
      )}
      {row.source_display && (
        <label className="display-mode">
          Display
          <select
            aria-label="Display"
            value={signal ? "signal" : "analysis"}
            onChange={(event) => setShowSignal(event.target.value === "signal")}
          >
            <option value="signal">{row.source_display.band}</option>
            <option value="analysis">
              {row.name} {row.unit === "ha" ? "mask" : "index"}
            </option>
          </select>
        </label>
      )}
      <div className="pair">
        {["before", "after"].map((key, i) => (
          <figure key={key}>
            <figcaption>
              {i ? "After" : "Before"} · {row.dates[i].join(", ")}
            </figcaption>
            {row.artifacts?.[signal ? "signal_" + key : key] ? (
              <img
                alt={
                  (signal ? signal.band : row.name) +
                  " " +
                  key +
                  " comparison layer"
                }
                src={
                  "/artifacts/" + row.artifacts[signal ? "signal_" + key : key]
                }
              />
            ) : (
              "Not available"
            )}
          </figure>
        ))}
      </div>
      <p>
        Common coverage {(row.coverage * 100).toFixed(1)}% of the area.{" "}
        {row.support_ha !== undefined && row.common_pixels !== undefined && (
          <>
            {row.common_pixels.toLocaleString()} pixels (
            {row.support_ha.toFixed(2)} ha).{" "}
          </>
        )}
        Relative change{" "}
        {row.percent_change === null
          ? "undefined for a zero baseline"
          : row.percent_change.toFixed(1) + "%"}
        .
      </p>
      {signal ? (
        <p>
          Median {signal.band.toLowerCase()} on the comparison grid. Black
          represents {signal.minimum} and white represents {signal.maximum}.
          Transparent pixels lack common observations.
        </p>
      ) : (
        <p>
          Blue indicates{" "}
          {row.unit === "ha" ? "classified pixels" : "higher index values"}.
          Transparent pixels lack common observations.
        </p>
      )}
      {Object.entries(row.artifacts || {}).map(([key, id]) => (
        <a key={key} href={"/artifacts/" + id} download>
          {key.replace("_", " ")} ↓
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
  const { removal_window: window, upstream_downstream_measurements: data } =
    answer;
  return (
    <>
      <p>
        {window?.earliest
          ? "Evidence dates from " + window.earliest + " to " + window.latest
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
export function Results({ answer }: { answer: Report }) {
  const rows = Object.entries(answer.values)
    .filter(([, value]) => value.unit)
    .map(([name, value]) => ({ ...value, name }));
  const { evidence } = answer;
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus();
  }, [answer]);
  return (
    <article>
      <h2 ref={heading} tabIndex={-1}>
        Analysis result
      </h2>
      <strong className={answer.needs_review ? "review" : ""}>
        {answer.needs_review ? "Review needed · " : ""}
        {answer.confidence} confidence
      </strong>
      {rows.length > 0 && <Measures rows={rows} />}
      <p>{answer.answer.split(answer.caveats[0] || "\u0000")[0]}</p>
      {answer.caveats.length > 0 && (
        <ul className="caveats">
          {Array.from(new Set(answer.caveats)).map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      )}
      {!rows.length && <p>Measurements and comparison chips unavailable.</p>}
      {answer.barrier_status && (
        <details open={Boolean(answer.removal_window?.earliest)}>
          <summary>Barrier · {answer.barrier_status}</summary>
          <River answer={answer} />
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
                {e.role === "document publication" &&
                [
                  "https://www.gov.uk/",
                  "https://www.inrae.fr/",
                  "https://damremoval.eu/",
                ].some((prefix) => e.scene_or_item_id.startsWith(prefix)) ? (
                  <a
                    href={e.scene_or_item_id}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Open source document ({e.provider})
                  </a>
                ) : (
                  e.scene_or_item_id
                )}
                <br />
                {e.bands.join(", ")} · {e.licence} · {e.attribution}
              </p>
            ))}
      </details>
    </article>
  );
}
