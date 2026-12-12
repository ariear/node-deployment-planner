import { useCallback, useEffect, useRef, useState } from "react";
import { cancelJob, createJob, getResult, streamJob } from "../api";
import type { JobResult, JobStatus, LatLon, Params } from "../types";

/** Mengelola siklus satu job optimasi: mulai, progress live, batal, hasil. */
export function useOptimizer() {
  const [status, setStatus] = useState<JobStatus | null>(null);
  const [result, setResult] = useState<JobResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const closeRef = useRef<(() => void) | null>(null);
  const jobRef = useRef<string | null>(null);

  useEffect(() => () => closeRef.current?.(), []);

  const start = useCallback(async (center: LatLon, params: Params) => {
    closeRef.current?.();
    setError(null); setResult(null); setStatus(null); setBusy(true);
    try {
      const { job_id } = await createJob(center, params);
      jobRef.current = job_id;
      closeRef.current = streamJob(job_id, setStatus, async (s) => {
        setStatus(s);
        try {
          if (s.status === "failed") setError(s.error ?? "Optimasi gagal");
          else setResult(await getResult(job_id));
        } catch (e) { setError((e as Error).message); }
        setBusy(false);
      });
    } catch (e) {
      setError((e as Error).message); setBusy(false);
    }
  }, []);

  const cancel = useCallback(async () => {
    if (jobRef.current) { try { await cancelJob(jobRef.current); } catch (e) { setError((e as Error).message); } }
  }, []);

  const reset = useCallback(() => { setResult(null); setStatus(null); setError(null); }, []);

  return { status, result, error, busy, start, cancel, reset };
}
