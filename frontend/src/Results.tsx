import { useState, useEffect, useRef } from "react";
import type { Row, Answer, Report } from "./api";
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
  const { removal_window: window, upstream_downstream_measurements: data } =
    answer;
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
      <p>{answer.answer}</p>
      {!rows.length && <p>Measurements and comparison chips unavailable.</p>}
      {answer.barrier_status && (
        <details>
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
                {e.scene_or_item_id}
                <br />
                {e.bands.join(", ")} · {e.licence} · {e.attribution}
              </p>
            ))}
      </details>
    </article>
  );
}
