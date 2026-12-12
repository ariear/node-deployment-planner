"""Endpoint job optimasi: buat, status/SSE, hasil, batal."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ..models import JobCreated, JobRequest, JobStatus
from ..services.jobs import TERMINAL, Job, manager

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _status(job: Job) -> JobStatus:
    return JobStatus(job_id=job.id, status=job.status, evals=job.evals, budget=job.budget,
                     progress=min(1.0, job.evals / job.budget), best_coverage=job.best_coverage,
                     error=job.error, seed=job.seed)


def _get(job_id: str) -> Job:
    job = manager.get(job_id)
    if job is None:
        raise HTTPException(404, "Job tidak ditemukan")
    return job


@router.post("", response_model=JobCreated, status_code=202)
def create_job(req: JobRequest) -> JobCreated:
    return JobCreated(job_id=manager.submit(req).id)


@router.get("/{job_id}", response_model=JobStatus)
def job_status(job_id: str) -> JobStatus:
    return _status(_get(job_id))


@router.get("/{job_id}/events")
async def job_events(job_id: str) -> StreamingResponse:
    """Server-Sent Events: event `progress` berkala, lalu `end` saat job selesai."""
    job = _get(job_id)

    async def gen():
        while True:
            st = _status(job)
            yield f"event: progress\ndata: {st.model_dump_json()}\n\n"
            if job.status in TERMINAL:
                yield f"event: end\ndata: {json.dumps({'status': job.status})}\n\n"
                return
            await asyncio.sleep(0.3)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/{job_id}/result")
def job_result(job_id: str) -> dict:
    job = _get(job_id)
    if job.result is None:
        if job.status == "failed":
            raise HTTPException(500, job.error or "Job gagal")
        raise HTTPException(409, f"Hasil belum tersedia (status: {job.status})")
    return {"status": job.status, **job.result}


@router.delete("/{job_id}", response_model=JobStatus)
def cancel_job(job_id: str) -> JobStatus:
    _get(job_id)
    return _status(manager.cancel(job_id))
