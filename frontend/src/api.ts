import type { Geometry } from "geojson";

export type Site = {
  radius_m: number;
  site_id: string;
  geometry: Geometry;
  ring?: Geometry;
  zones: { geometry: Geometry; name: string }[];
};
export type MapArea = Pick<Site, "geometry" | "ring" | "zones">;
export type Row = {
  name: string;
  before: number;
  after: number;
  difference: number;
  uncertainty: number;
  unit: string;
  source_display?: { band: string; minimum: number; maximum: number };
  coverage: number;
  support_ha?: number;
  common_pixels?: number;
  percent_change: number | null;
  scene_count: number[];
  artifacts: Record<string, string>;
  dates: string[][];
  status: string;
};
export type Evidence = {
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
export type Report = Answer & {
  question_id: string;
  question: string;
  geometry: Geometry;
  values: Record<string, Row>;
  evidence: Evidence[];
};
export type Answer = {
  answer: string;
  confidence: string;
  needs_review: boolean;
  caveats: string[];
  barrier_status?: string;
  connected_reaches?: Record<string, Geometry>;
  removal_window?: {
    earliest: string | null;
    latest: string | null;
    reason?: string;
  };
  upstream_downstream_measurements?: Record<string, Record<string, Row>>;
  flood_comparison?: object;
};
export async function api<T>(
  path: string,
  signal: AbortSignal,
  data?: object,
): Promise<T> {
  const response = await fetch(path, {
    signal,
    ...(data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {}),
  });
  const value = await response.json();
  if (!response.ok) throw Error(value.detail || "Request failed. Try again.");
  return value;
}
