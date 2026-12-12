import type { Metrics } from "../types";

const fmt = (v: number, d = 2) => v.toLocaleString("id-ID", { minimumFractionDigits: d, maximumFractionDigits: d });

function Card({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-md border border-slate-200 bg-white px-3 py-2">
      <div className="text-[11px] text-slate-500">{label}</div>
      <div className="text-lg font-semibold leading-tight text-slate-900">{value}</div>
      {sub && <div className="text-[11px] text-slate-500">{sub}</div>}
    </div>
  );
}

export default function MetricsPanel({ m }: { m: Metrics }) {
  return (
    <div className="space-y-2">
      {!m.valid && <div className="rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-800">Belum ada solusi valid (konektivitas &lt; 100%). Coba naikkan r_c, jumlah sensor, atau anggaran.</div>}
      {m.cancelled && <div className="rounded-md bg-slate-100 px-3 py-2 text-xs text-slate-700">Dibatalkan — menampilkan solusi valid terbaik sejauh ini.</div>}
      <div className="grid grid-cols-2 gap-2">
        <Card label="Cakupan" value={`${fmt(m.coverage)}%`} />
        <Card label="Konektivitas" value={`${fmt(m.connectivity, 0)}%`} sub={m.valid ? "valid" : "tidak valid"} />
        <Card label="Coverage hole" value={String(m.coverage_holes)} sub="titik grid" />
        <Card label="Generasi" value={m.generations.toLocaleString("id-ID")} />
        <Card label="Evaluasi terpakai" value={m.evals.toLocaleString("id-ID")} sub={`dari ${m.budget.toLocaleString("id-ID")}`} />
        <Card label="Waktu komputasi" value={`${fmt(m.time_seconds, 1)} dtk`} />
        <Card label="Keberhasilan local search" value={m.ls_calls ? `${fmt(m.ls_success_rate, 1)}%` : "–"}
          sub={`${m.ls_success} dari ${m.ls_calls} panggilan`} />
        <Card label="Seed" value={String(m.seed)} sub="gunakan lagi untuk mengulang" />
      </div>
    </div>
  );
}
