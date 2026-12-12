"""Entry point FastAPI: uvicorn app.main:app --reload"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import grid, jobs, layers
from .services.jobs import manager


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    manager.shutdown()


app = FastAPI(title="WSN Karhutla Planner API", version="1.0.0", lifespan=lifespan)

origins = [o.strip() for o in os.environ.get(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

app.include_router(jobs.router)
app.include_router(layers.router)
app.include_router(grid.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}
