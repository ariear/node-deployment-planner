import type { GridPreview, JobResult, JobStatus, LatLon, LayerData, Params } from "./types";

const BASE: string = import.meta.env.VITE_API_URL ?? "";

async function handle<T>(res: Response): Promise<T> {
  if (res.ok) return res.json() as Promise<T>;
  let msg = `Permintaan gagal (${res.status})`;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") msg = body.detail;
    else if (Array.isArray(body.detail))
      msg = body.detail.map((d: { loc?: string[]; msg: string }) => `${d.loc?.slice(1).join(".") ?? ""}: ${d.msg}`).join("; ");
  } catch { /* abaikan */ }
  throw new Error(msg);
}

const get = <T,>(path: string) => fetch(BASE + path).then((r) => handle<T>(r));

export const createJob = (center: LatLon, p: Params) =>
  fetch(BASE + "/api/jobs", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ center, ...p }),
  }).then((r) => handle<{ job_id: string }>(r));

export const getStatus = (id: string) => get<JobStatus>(`/api/jobs/${id}`);
export const getResult = (id: string) => get<JobResult>(`/api/jobs/${id}/result`);
export const cancelJob = (id: string) => fetch(BASE + `/api/jobs/${id}`, { method: "DELETE" }).then((r) => handle<JobStatus>(r));
export const getGrid = (c: LatLon) => get<GridPreview>(`/api/grid?lat=${c.lat}&lon=${c.lon}`);
export const getPeat = (bbox: string) => get<LayerData>(`/api/layers/peat?bbox=${bbox}`);
export const getHotspots = (bbox: string) => get<LayerData>(`/api/layers/hotspots?bbox=${bbox}`);
export const peatIntersects = (c: LatLon) =>
  get<{ available: boolean; intersects: boolean | null }>(`/api/layers/peat/intersects?lat=${c.lat}&lon=${c.lon}`);

const TERMINAL = ["done", "cancelled", "failed"];

/** Ikuti progress lewat SSE; jika koneksi gagal, beralih ke polling. Mengembalikan fungsi penutup. */
export function streamJob(id: string, onStatus: (s: JobStatus) => void, onEnd: (s: JobStatus) => void): () => void {
  let closed = false;
  let es: EventSource | null = null;
  let timer: number | undefined;
  let last: JobStatus | null = null;

  const finish = (s: JobStatus) => { if (!closed) { close(); onEnd(s); } };
  const close = () => { closed = true; es?.close(); if (timer) window.clearInterval(timer); };
  const poll = () => {
    timer = window.setInterval(async () => {
      try { const s = await getStatus(id); onStatus(s); if (TERMINAL.includes(s.status)) finish(s); } catch { /* coba lagi */ }
    }, 1000);
  };

  try {
    es = new EventSource(BASE + `/api/jobs/${id}/events`);
    es.addEventListener("progress", (e) => { last = JSON.parse((e as MessageEvent).data); onStatus(last!); });
    es.addEventListener("end", () => { if (last) finish(last); else getStatus(id).then(finish); });
    es.onerror = () => { es?.close(); es = null; if (!closed && !timer) poll(); };
  } catch { poll(); }
  return close;
}
