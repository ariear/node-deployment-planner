"""Layer informasi (gambut, titik api). Hanya visual; TIDAK dipakai dalam fitness."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from shapely.geometry import Polygon, box, shape
from shapely.strtree import STRtree

from ..ga.grid import GridProjector

router = APIRouter(prefix="/api/layers", tags=["layers"])
DATA_DIR = Path(os.environ.get("WSN_DATA_DIR", Path(__file__).resolve().parents[2] / "data"))

_cache: dict[str, tuple[float, dict, list, Optional[STRtree]]] = {}
_lock = threading.Lock()


def _load(name: str) -> Optional[tuple[dict, list, Optional[STRtree]]]:
    """Muat GeoJSON (ter-cache per mtime). None jika file belum ada atau tidak valid."""
    path = DATA_DIR / name
    if not path.exists():
        return None
    mtime = path.stat().st_mtime
    with _lock:
        hit = _cache.get(name)
        if hit and hit[0] == mtime:
            return hit[1], hit[2], hit[3]
        try:
            gj = json.loads(path.read_text(encoding="utf-8"))
            feats = gj.get("features", [])
            geoms = [shape(f["geometry"]) if f.get("geometry") else None for f in feats]
        except Exception:  # noqa: BLE001
            return None
        tree = STRtree([g for g in geoms if g is not None]) if geoms else None
        _cache[name] = (mtime, gj, list(zip(feats, geoms)), tree)
        return gj, _cache[name][2], tree


def _parse_bbox(bbox: Optional[str]):
    if not bbox:
        return None
    try:
        a, b, c, d = (float(v) for v in bbox.split(","))
    except ValueError:
        raise HTTPException(422, "bbox harus 'min_lon,min_lat,max_lon,max_lat'")
    if not (a < c and b < d):
        raise HTTPException(422, "bbox tidak valid (min harus < max)")
    return box(a, b, c, d)


def _collection(name: str, bbox: Optional[str], label: str) -> dict:
    loaded = _load(name)
    if loaded is None:
        return {"type": "FeatureCollection", "features": [],
                "metadata": {"available": False, "is_sample": False, "count": 0,
                             "message": f"Data {label} belum tersedia. Letakkan file {name} di backend/data/ "
                                        f"(lihat README)."}}
    gj, pairs, _ = loaded
    area = _parse_bbox(bbox)
    feats = [f for f, g in pairs if g is not None and (area is None or g.intersects(area))]
    meta = dict(gj.get("metadata", {}))
    meta.update(available=True, count=len(feats))
    meta.setdefault("is_sample", False)
    return {"type": "FeatureCollection", "features": feats, "metadata": meta}


@router.get("/peat")
def peat(bbox: Optional[str] = Query(None, description="min_lon,min_lat,max_lon,max_lat")) -> dict:
    return _collection("peat.geojson", bbox, "polygon gambut")


@router.get("/hotspots")
def hotspots(bbox: Optional[str] = Query(None, description="min_lon,min_lat,max_lon,max_lat")) -> dict:
    return _collection("hotspots.geojson", bbox, "titik api")


@router.get("/peat/intersects")
def peat_intersects(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180)) -> dict:
    """Apakah kotak 1.000 x 1.000 m berpusat di (lat, lon) beririsan dengan polygon gambut?"""
    loaded = _load("peat.geojson")
    if loaded is None:
        return {"available": False, "intersects": None}
    _, pairs, tree = loaded
    pr = GridProjector(lat, lon)
    from ..ga.grid import BOX_SIZE
    import numpy as np
    corners = pr.local_to_latlon(np.array([[0, 0], [BOX_SIZE, 0], [BOX_SIZE, BOX_SIZE], [0, BOX_SIZE]]))
    area = Polygon([(c[1], c[0]) for c in corners])
    hit = tree is not None and len(tree.query(area, predicate="intersects")) > 0
    return {"available": True, "intersects": bool(hit)}
