import { MapView } from "./MapView";
import { Results } from "./Results";
import { useAnalysis } from "./useAnalysis";

export function Workspace() {
  const {
    location,
    question,
    radius,
    before,
    after,
    saved,
    reports,
    site,
    answer,
    busy,
    error,
    stage,
    pick,
    run,
    stopWaiting,
    showReport,
    setRadius,
    setBefore,
    setAfter,
    ask,
    reset,
  } = useAnalysis();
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
                  onChange={(e) => {
                    reset();
                    setBefore(e.target.value);
                  }}
                />
              </label>
              <label>
                After
                <input
                  value={after}
                  onChange={(e) => {
                    reset();
                    setAfter(e.target.value);
                  }}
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
                reset();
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
                    onClick={() => showReport(item)}
                  >
                    {item.question}
                  </button>
                ))}
              </details>
            )}
          </fieldset>
          {busy && (
            <button type="button" onClick={stopWaiting}>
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
          {answer && <Results answer={answer} />}
        </div>
      </main>
    </>
  );
}
