import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function ConvergenceChart({ evals, coverage }: { evals: number[]; coverage: number[] }) {
  const data = evals.map((e, i) => ({ evals: Math.round(e), coverage: Number(coverage[i].toFixed(3)) }));
  const lo = Math.max(0, Math.floor(Math.min(...coverage.filter((c) => c > 0), 100) - 2));
  return (
    <div className="h-52 w-full">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 8, right: 12, bottom: 18, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="evals" tick={{ fontSize: 11 }} tickFormatter={(v: number) => (v >= 1000 ? `${(v / 1000).toLocaleString("id-ID", { maximumFractionDigits: 1 })}rb` : String(Math.round(v)))}
            label={{ value: "Evaluasi fitness", position: "insideBottom", offset: -10, fontSize: 11 }} />
          <YAxis domain={[lo, 100]} tick={{ fontSize: 11 }} tickFormatter={(v: number) => `${v}%`} width={42} />
          <Tooltip formatter={(v: number) => [`${v.toLocaleString("id-ID")}%`, "Cakupan terbaik"]}
            labelFormatter={(l: number) => `${l.toLocaleString("id-ID")} evaluasi`} />
          <Line type="monotone" dataKey="coverage" stroke="#2563eb" strokeWidth={2} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
