import { useRef, useEffect, useState } from "react";
import { api, type Report, type MapArea, type Site } from "./api";
export function useAnalysis() {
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
  const [site, setSite] = useState<MapArea>(),
    [answer, setAnswer] = useState<Report>();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [stage, status] = useState("");
  const activeRequest = useRef<AbortController | null>(null);
  function reset() {
    save(false);
    setAnswer(undefined);
    setSite(undefined);
    setError("");
    status("");
  }
  function pick(value: string) {
    if (!busy) {
      locate(value);
      reset();
    }
  }
  async function run(preview: boolean) {
    if (busy) return;
    const controller = new AbortController();
    activeRequest.current = controller;
    const timeout = setTimeout(() => controller.abort("timeout"), 180000);
    reset();
    setBusy(true);
    status("Resolving location…");
    try {
      const input = location.trim();
      const body = {
        ...(/^[\w-]+$/.test(input)
          ? { site_id: input }
          : { location: /^[{[]/.test(input) ? JSON.parse(input) : input }),
        radius_m: radius ? Number(radius) : undefined,
        period_before: before || undefined,
        period_after: after || undefined,
        question: question || undefined,
      };
      const resolved = await api<Site>("/sites", controller.signal, body);
      setSite(resolved);
      if (preview) {
        status("Area ready · " + resolved.radius_m + " m point radius");
        return;
      }
      status("Checking observations and comparing periods…");

      const result = await api<Report>("/ask", controller.signal, body);
      setAnswer(result);
      status(
        result.needs_review ? "Analysis needs review" : "Analysis complete",
      );
    } catch (e) {
      status("");
      setError(
        controller.signal.aborted
          ? controller.signal.reason === "timeout"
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

  function showReport(report: Report) {
    setSite({ geometry: report.geometry, zones: [] });
    setAnswer(report);
    save(true);
    setError("");
    status("Saved run \u00b7 " + report.question_id);
  }
  function stopWaiting() {
    activeRequest.current?.abort();
  }
  return {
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
  };
}
