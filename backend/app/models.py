"""Skema request/response (pydantic)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class LatLon(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class JobRequest(BaseModel):
    center: LatLon
    n: int = Field(40, ge=1, lt=441, description="Jumlah sensor (UI membatasi 5-100)")
    rc: float = Field(150.0, gt=0, le=2000, description="Radius komunikasi (m)")
    rs: float = Field(100.0, gt=0, le=2000, description="Radius pengamatan (m)")
    budget: int = Field(100_000, ge=1_000, le=200_000)
    seed: Optional[int] = Field(None, ge=0, le=2**32 - 1)
    p_ls: float = Field(0.1, ge=0, le=1)
    k_cand: int = Field(10, ge=1, le=100)
    l_max: int = Field(3, ge=1, le=20)
    pop_size: int = Field(100, ge=4, le=500)

    @model_validator(mode="after")
    def _check(self) -> "JobRequest":
        if self.n + 1 > 441:
            raise ValueError("n + 1 sink tidak boleh melebihi 441 titik grid")
        return self


class JobCreated(BaseModel):
    job_id: str


class JobStatus(BaseModel):
    job_id: str
    status: Literal["queued", "running", "done", "cancelled", "failed"]
    evals: int
    budget: int
    progress: float                # 0..1
    best_coverage: float           # % (solusi valid terbaik saat ini)
    error: Optional[str] = None
    seed: int
