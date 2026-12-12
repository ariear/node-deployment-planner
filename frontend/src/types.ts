export interface LatLon { lat: number; lon: number }

export interface Params {
  n: number; rc: number; rs: number; budget: number; seed: number | null;
  p_ls: number; k_cand: number; l_max: number; pop_size: number;
}

export const DEFAULT_PARAMS: Params = {
  n: 40, rc: 150, rs: 100, budget: 100_000, seed: null,
  p_ls: 0.1, k_cand: 10, l_max: 3, pop_size: 100,
};

export type JobState = "queued" | "running" | "done" | "cancelled" | "failed";

export interface JobStatus {
  job_id: string; status: JobState; evals: number; budget: number;
  progress: number; best_coverage: number; error: string | null; seed: number;
}

export interface NodePoint {
  index: number; role: string; lat: number; lon: number;
  x: number; y: number; easting: number; northing: number;
}

export interface Link { a: number; b: number; length: number; a_lat: number; a_lon: number; b_lat: number; b_lon: number }

export interface Metrics {
  coverage: number; connectivity: number; coverage_holes: number; generations: number;
  evals: number; budget: number; time_seconds: number; ls_calls: number; ls_success: number;
  ls_success_rate: number; valid: boolean; cancelled: boolean; seed: number;
}

export interface JobResult {
  status: JobState;
  sensors: NodePoint[]; sink: NodePoint; links: Link[];
  covered_points: NodePoint[]; uncovered_points: NodePoint[];
  metrics: Metrics;
  history: { evals: number[]; coverage: number[] };
  grid: { center: LatLon; bbox: number[]; epsg: number };
  params: Record<string, number>;
}

export interface GridPreview {
  center: LatLon; corners: [number, number][]; bbox: number[]; points: [number, number][];
}

export interface LayerMeta { available: boolean; is_sample: boolean; count: number; message?: string }
export interface LayerData { type: "FeatureCollection"; features: GeoJSON.Feature[]; metadata: LayerMeta }
