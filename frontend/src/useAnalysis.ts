import { useRef, useEffect, useState } from "react";
import {
  api,
  type Row,
  type Evidence,
  type Report,
  type MapArea,
  type Site,
} from "./api";
export function useAnalysis() {
  const [location, locate] = useState(""),
    [question, ask] = useState(""),
    [radius, setRadius] = useState(""),
    [before, setBefore] = useState(""),
    [after, setAfter] = useState("");
  const [saved, save] = useState(false),
    [reports, setReports] = useState<Report[]>([]);
  const [example, setExample] = useState<{
    location: string;
    radius_m: number;
    question: string;
  }>();
  useEffect(() => {
    const controller = new AbortController();
    api<Report[]>("/reports", controller.signal)
      .then(setReports)
      .catch(() => setReports([]));
    api<{ location: string; radius_m: number; question: string }>(
      "/example",
      controller.signal,
    )
      .then(setExample)
      .catch(() => setExample(undefined));
    return () => controller.abort();
  }, []);
  function loadExample() {
    if (!example) return;
    pick(example.location);
    setRadius(String(example.radius_m));
    setBefore("");
    setAfter("");
    ask(example.question);
  }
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
      // Only accept the matching run if another analyst updates the site concurrently.
      const route = "/sites/" + encodeURIComponent(resolved.site_id);
      const query = "?question_id=" + encodeURIComponent(result.question_id);
      try {
        const [rows, evidence] = await Promise.all([
          api<Row[]>(route + "/indicators" + query, controller.signal),
          api<Evidence[]>(route + "/evidence" + query, controller.signal),
        ]);
        const values = { ...result.values };
        for (const row of rows) values[row.name] = row;
        setAnswer({ ...result, values, evidence });
      } catch (error) {
        if (controller.signal.aborted) throw error;
        setAnswer(result);
      }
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
            : e instanceof TypeError
              ? "Cannot reach GeoSense. Check the local service and retry."
              : (e as Error).message,
      );
    } finally {
      activeRequest.current = null;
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
    example,
    loadExample,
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
