"""Pratinjau grid: 441 titik + sudut kotak 1.000 x 1.000 m untuk pusat yang dipilih."""
from __future__ import annotations

from fastapi import APIRouter, Query

from ..ga.grid import BOX_SIZE, COORDS, GridProjector
import numpy as np

router = APIRouter(prefix="/api/grid", tags=["grid"])


@router.get("")
def grid_preview(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180)) -> dict:
    pr = GridProjector(lat, lon)
    pts = pr.local_to_latlon(COORDS)
    corners = pr.local_to_latlon(np.array([[0, 0], [BOX_SIZE, 0], [BOX_SIZE, BOX_SIZE], [0, BOX_SIZE]]))
    return {"center": {"lat": lat, "lon": lon},
            "corners": [[float(a), float(b)] for a, b in corners],     # [lat, lon]
            "bbox": [float(v) for v in pr.bbox_latlon()],              # min_lon, min_lat, max_lon, max_lat
            "points": [[float(a), float(b)] for a, b in pts]}          # indeks = indeks grid
