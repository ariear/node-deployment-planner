import { useEffect, useState } from "react";
import { getGrid, getHotspots, getPeat, peatIntersects } from "./api";
import ConvergenceChart from "./components/ConvergenceChart";
import MapView, { type Basemap } from "./components/MapView";
import MetricsPanel from "./components/MetricsPanel";
import ParamPanel, { validate } from "./components/ParamPanel";
import { exportCSV, exportGeoJSON } from "./export";
import { useOptimizer } from "./hooks/useOptimizer";
import { DEFAULT_PARAMS, type GridPreview, type LatLon, type LayerData, type Params } from "./types";

// Titik awal: Kecamatan Kendawangan, Kab. Ketapang, Kalbar (2°32'S 110°13'E)
const START: LatLon = { lat: -2.89727, lon: 110.70416 };

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="space-y-2"><h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</h2>{children}</section>;
}

export default function App() {
  const [center, setCenter] = useState<LatLon>(START);
  const [params, setParams] = useState<Params>(DEFAULT_PARAMS);
  const [basemap, setBasemap] = useState<Basemap>("esri");
  const [grid, setGrid] = useState<GridPreview | null>(null);
  const [showPeat, setShowPeat] = useState(true);
  const [showHot, setShowHot] = useState(true);
  const [bounds, setBounds] = useState<string | null>(null);
  const [peat, setPeat] = useState<LayerData | null>(null);
  const [hot, setHot] = useState<LayerData | null>(null);
  const [layerVersion, setLayerVersion] = useState(0);
  const [peatHit, setPeatHit] = useState<{ available: boolean; intersects: boolean | null } | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const opt = useOptimizer();

  const errors = validate(params);
  const running = opt.busy;

  // Pratinjau grid (di-debounce) dan pengecekan irisan gambut saat pusat berubah.
  useEffect(() => {
    const t = window.setTimeout(() => {
      getGrid(center).then((g) => { setGrid(g); setApiError(null); })
        .catch(() => setApiError("Tidak dapat terhubung ke backend. Pastikan server FastAPI berjalan di port 8000."));
      peatIntersects(center).then(setPeatHit).catch(() => setPeatHit(null));
    }, 250);
    return () => window.clearTimeout(t);
  }, [center]);

  // Layer informasi per area peta yang tampak (hanya visual, tidak masuk fitness).
  useEffect(() => {
    if (!bounds) return;
    const t = window.setTimeout(() => {
      if (showPeat) getPeat(bounds).then((d) => { setPeat(d); setLayerVersion((v) => v + 1); }).catch(() => setPeat(null));
      if (showHot) getHotspots(bounds).then((d) => { setHot(d); setLayerVersion((v) => v + 1); }).catch(() => setHot(null));
    }, 400);
    return () => window.clearTimeout(t);
  }, [bounds, showPeat, showHot]);

  const pick = (c: LatLon) => { if (!running) { setCenter(c); opt.reset(); } };
  const pct = Math.round((opt.status?.progress ?? 0) * 100);
  const live = opt.status?.best_coverage ?? 0;

  return (
    <div className="flex h-full flex-col">
      <header className="flex items-center justify-between bg-slate-900 px-4 py-2 text-white">
        <div className="font-semibold">Node Deployment Planner</div>
        <div className="hidden text-xs text-slate-300 sm:block">Alat bantu awal perancangan penempatan node sensor</div>
      </header>

      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <aside className="order-2 w-full space-y-5 overflow-y-auto border-slate-200 bg-slate-50 p-4 lg:order-1 lg:w-[400px] lg:shrink-0 lg:border-r">
          {apiError && <div className="rounded-md bg-red-50 px-3 py-2 text-xs text-red-700">{apiError}</div>}

          <Section title="Area">
            <p className="text-xs text-slate-600">Klik peta atau geser penanda untuk menempatkan kotak 1.000 × 1.000 m (grid 21 × 21 = 441 titik, jarak 50 m).</p>
            <div className="text-xs text-slate-700">Pusat: {center.lat.toFixed(5)}, {center.lon.toFixed(5)}</div>
            {peatHit?.available && peatHit.intersects === false && (
              <div className="rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-800">Area terpilih tidak beririsan dengan polygon lahan gambut. Optimasi tetap bisa dijalankan.</div>
            )}
            {peatHit && !peatHit.available && (
              <div className="text-[11px] text-slate-500">Data polygon gambut belum tersedia, jadi irisan area dengan gambut tidak dapat diperiksa.</div>
            )}
          </Section>

          <Section title="Peta dan layer">
            <div className="flex gap-2 text-xs">
              {(["esri", "osm"] as Basemap[]).map((b) => (
                <button key={b} onClick={() => setBasemap(b)}
                  className={`rounded-md border px-2.5 py-1 ${basemap === b ? "border-blue-600 bg-blue-600 text-white" : "border-slate-300 bg-white text-slate-700"}`}>
                  {b === "esri" ? "Citra satelit (Esri)" : "OpenStreetMap"}
                </button>
              ))}
            </div>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={showPeat} onChange={(e) => setShowPeat(e.target.checked)} /> Polygon lahan gambut</label>
            {showPeat && peat && !peat.metadata.available && <p className="text-[11px] text-slate-500">{peat.metadata.message}</p>}
            {showPeat && peat?.metadata.available && peat.features.length === 0 && <p className="text-[11px] text-slate-500">Tidak ada polygon gambut di tampilan peta saat ini.</p>}
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={showHot} onChange={(e) => setShowHot(e.target.checked)} /> Titik api
              {showHot && hot?.metadata.is_sample && <span className="rounded bg-orange-100 px-1.5 py-0.5 text-[10px] font-semibold text-orange-700">DATA SAMPEL</span>}
            </label>
            {showHot && hot && !hot.metadata.available && <p className="text-[11px] text-slate-500">{hot.metadata.message}</p>}
            {showHot && hot?.metadata.is_sample && <p className="text-[11px] text-orange-700">{hot.metadata.message}</p>}
          </Section>

          <Section title="Parameter">
            <ParamPanel params={params} onChange={setParams} disabled={running} />
            {errors.length > 0 && <ul className="list-disc space-y-0.5 pl-4 text-xs text-red-600">{errors.map((e) => <li key={e}>{e}</li>)}</ul>}
          </Section>

          <Section title="Optimasi">
            <div className="flex gap-2">
              <button disabled={running || errors.length > 0}
                onClick={() => opt.start(center, params)}
                className="flex-1 rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300">
                {running ? "Berjalan…" : "Jalankan Optimasi"}
              </button>
              {running && <button onClick={opt.cancel} className="rounded-md border border-red-300 bg-white px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50">Batal</button>}
            </div>
            {(running || opt.status) && (
              <div className="space-y-1" aria-live="polite">
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
                  <div className="h-full rounded-full bg-blue-600 transition-[width] duration-300" style={{ width: `${pct}%` }} />
                </div>
                <div className="flex justify-between text-xs text-slate-600">
                  <span>{pct}% · {(opt.status?.evals ?? 0).toLocaleString("id-ID")} / {params.budget.toLocaleString("id-ID")} evaluasi</span>
                  <span>Cakupan terbaik: <b>{live > 0 ? `${live.toFixed(2)}%` : "–"}</b></span>
                </div>
              </div>
            )}
            {opt.error && <div className="rounded-md bg-red-50 px-3 py-2 text-xs text-red-700">{opt.error}</div>}
          </Section>

          {opt.result && (
            <>
              <Section title="Metrik"><MetricsPanel m={opt.result.metrics} /></Section>
              <Section title="Konvergensi"><ConvergenceChart evals={opt.result.history.evals} coverage={opt.result.history.coverage} /></Section>
              <Section title="Ekspor">
                <div className="flex gap-2">
                  <button onClick={() => exportGeoJSON(opt.result!)} className="flex-1 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm hover:bg-slate-100">GeoJSON</button>
                  <button onClick={() => exportCSV(opt.result!)} className="flex-1 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm hover:bg-slate-100">CSV node</button>
                </div>
                {/* <p className="text-[11px] text-slate-500">CSV: lat, lon, x, y (meter dari sudut barat daya kotak), peran.</p> */}
              </Section>
            </>
          )}
        </aside>

        <main className="order-1 h-[55vh] min-h-[360px] flex-1 lg:order-2 lg:h-auto">
          <MapView center={center} onPick={pick} locked={running} grid={grid} result={opt.result}
            basemap={basemap} peat={peat} hotspots={hot} showPeat={showPeat} showHotspots={showHot}
            onBounds={setBounds} layerVersion={layerVersion} />
        </main>
      </div>
    </div>
  );
}
