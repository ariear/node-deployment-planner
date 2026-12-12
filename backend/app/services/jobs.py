"""Job manager: menjalankan optimasi di thread pool sehingga event loop tidak terblokir."""
from __future__ import annotations

import secrets
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Optional

from ..ga.grid import GridProjector
from ..ga.hybrid_ga import GAParams, run_hybrid_ga
from ..models import JobRequest
from .result import build_result

TERMINAL = {"done", "cancelled", "failed"}
MAX_JOBS = 50


@dataclass
class Job:
    id: str
    request: JobRequest
    seed: int
    status: str = "queued"
    evals: int = 0
    best_coverage: float = 0.0
    error: Optional[str] = None
    result: Optional[dict] = None
    created: float = field(default_factory=time.time)
    cancel_event: threading.Event = field(default_factory=threading.Event)

    @property
    def budget(self) -> int:
        return self.request.budget


class JobManager:
    def __init__(self, max_workers: int = 2) -> None:
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="ga")
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()

    def submit(self, req: JobRequest) -> Job:
        # Seed selalu tercatat (acak jika tidak diberikan) agar hasil bisa diulang.
        seed = req.seed if req.seed is not None else secrets.randbits(32)
        job = Job(id=uuid.uuid4().hex[:12], request=req, seed=seed)
        with self._lock:
            self._gc()
            self._jobs[job.id] = job
        self._pool.submit(self._run, job)
        return job

    def get(self, job_id: str) -> Optional[Job]:
        return self._jobs.get(job_id)

    def cancel(self, job_id: str) -> Optional[Job]:
        job = self._jobs.get(job_id)
        if job and job.status not in TERMINAL:
            job.cancel_event.set()
            if job.status == "queued":
                job.status = "cancelled"
        return job

    def shutdown(self) -> None:
        for j in self._jobs.values():
            j.cancel_event.set()
        self._pool.shutdown(wait=False, cancel_futures=True)

    def _gc(self) -> None:
        if len(self._jobs) < MAX_JOBS:
            return
        done = sorted((j for j in self._jobs.values() if j.status in TERMINAL), key=lambda j: j.created)
        for j in done[: len(self._jobs) - MAX_JOBS + 1]:
            self._jobs.pop(j.id, None)

    def _run(self, job: Job) -> None:
        if job.status == "cancelled":
            return
        job.status = "running"
        r = job.request
        try:
            params = GAParams(n=r.n, rc=r.rc, rs=r.rs, budget=r.budget, seed=job.seed,
                              p_ls=r.p_ls, k_cand=r.k_cand, l_max=r.l_max, pop_size=r.pop_size)

            def on_progress(count: int, best: float) -> None:
                job.evals, job.best_coverage = count, best

            res = run_hybrid_ga(params, on_progress=on_progress, cancel_event=job.cancel_event)
            proj = GridProjector(r.center.lat, r.center.lon)
            job.result = build_result(res, params, proj, job.seed)
            job.evals, job.best_coverage = res["evals"], res["coverage"]
            job.status = "cancelled" if res["cancelled"] else "done"
        except Exception as exc:  # noqa: BLE001 - dilaporkan ke klien lewat status job
            job.error, job.status = str(exc), "failed"


manager = JobManager()
