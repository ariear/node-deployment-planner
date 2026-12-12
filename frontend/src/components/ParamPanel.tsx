import { useState } from "react";
import { DEFAULT_PARAMS, type Params } from "../types";

export function validate(p: Params): string[] {
  const e: string[] = [];
  if (!Number.isInteger(p.n) || p.n < 5 || p.n > 100) e.push("Jumlah sensor harus bilangan bulat 5–100.");
  if (!(p.rc > 0)) e.push("Radius komunikasi harus > 0.");
  if (!(p.rs > 0)) e.push("Radius pengamatan harus > 0.");
  if (!Number.isInteger(p.budget) || p.budget < 1000 || p.budget > 200_000) e.push("Anggaran evaluasi harus 1.000–200.000.");
  if (p.seed !== null && (!Number.isInteger(p.seed) || p.seed < 0)) e.push("Seed harus bilangan bulat ≥ 0.");
  if (p.p_ls < 0 || p.p_ls > 1) e.push("p_ls harus 0–1.");
  if (!Number.isInteger(p.k_cand) || p.k_cand < 1) e.push("K kandidat harus bilangan bulat ≥ 1.");
  if (!Number.isInteger(p.l_max) || p.l_max < 1) e.push("L_max harus bilangan bulat ≥ 1.");
  if (!Number.isInteger(p.pop_size) || p.pop_size < 4) e.push("Populasi harus bilangan bulat ≥ 4.");
  return e;
}

interface Props { params: Params; onChange: (p: Params) => void; disabled: boolean }

function Field({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="text-xs font-medium text-slate-700">{label}</span>
      {children}
      {hint && <span className="block text-[11px] text-slate-500">{hint}</span>}
    </label>
  );
}

const input = "mt-1 w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-sm disabled:bg-slate-100 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500";

export default function ParamPanel({ params, onChange, disabled }: Props) {
  const [open, setOpen] = useState(false);
  const num = (k: keyof Params) => (e: React.ChangeEvent<HTMLInputElement>) =>
    onChange({ ...params, [k]: e.target.value === "" ? NaN : Number(e.target.value) });

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-3">
        <Field label="Jumlah sensor (n)" hint="5–100"><input className={input} type="number" min={5} max={100} value={Number.isNaN(params.n) ? "" : params.n} onChange={num("n")} disabled={disabled} /></Field>
        <Field label="Anggaran evaluasi" hint="1.000–200.000"><input className={input} type="number" step={1000} value={Number.isNaN(params.budget) ? "" : params.budget} onChange={num("budget")} disabled={disabled} /></Field>
        <Field label="Radius komunikasi r_c (m)"><input className={input} type="number" min={1} value={Number.isNaN(params.rc) ? "" : params.rc} onChange={num("rc")} disabled={disabled} /></Field>
        <Field label="Radius pengamatan r_s (m)"><input className={input} type="number" min={1} value={Number.isNaN(params.rs) ? "" : params.rs} onChange={num("rs")} disabled={disabled} /></Field>
      </div>
      <Field label="Seed (opsional)" hint="Kosongkan untuk acak. Seed yang sama menghasilkan hasil yang sama.">
        <input className={input} type="number" min={0} placeholder="acak" value={params.seed ?? ""} disabled={disabled}
          onChange={(e) => onChange({ ...params, seed: e.target.value === "" ? null : Number(e.target.value) })} />
      </Field>

      <div className="rounded-md border border-slate-200">
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}
          className="flex w-full items-center justify-between px-3 py-2 text-sm font-medium text-slate-700">
          Lanjutan <span className="text-slate-400">{open ? "▲" : "▼"}</span>
        </button>
        {open && (
          <div className="space-y-3 border-t border-slate-200 p-3">
            <div className="grid grid-cols-2 gap-3">
              <Field label="p_ls (prob. local search)"><input className={input} type="number" step={0.05} min={0} max={1} value={Number.isNaN(params.p_ls) ? "" : params.p_ls} onChange={num("p_ls")} disabled={disabled} /></Field>
              <Field label="K kandidat"><input className={input} type="number" min={1} value={Number.isNaN(params.k_cand) ? "" : params.k_cand} onChange={num("k_cand")} disabled={disabled} /></Field>
              <Field label="L_max (iterasi LS)"><input className={input} type="number" min={1} value={Number.isNaN(params.l_max) ? "" : params.l_max} onChange={num("l_max")} disabled={disabled} /></Field>
              <Field label="Ukuran populasi"><input className={input} type="number" min={4} value={Number.isNaN(params.pop_size) ? "" : params.pop_size} onChange={num("pop_size")} disabled={disabled} /></Field>
            </div>
            <p className="text-[11px] text-slate-500">Seleksi turnamen 2, Crossover 0,8, mutasi 0,01 per gen, dan elitisme 2.</p>
            <button type="button" className="text-xs text-blue-600 hover:underline disabled:opacity-50" disabled={disabled}
              onClick={() => onChange({ ...DEFAULT_PARAMS, n: params.n, rc: params.rc, rs: params.rs, budget: params.budget, seed: params.seed })}>
              Kembalikan nilai bawaan
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
