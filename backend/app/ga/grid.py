"""Grid 21x21, matriks jarak/cakupan/komunikasi, BFS, dan proyeksi koordinat.

Koordinat lokal grid dalam meter, titik asal di sudut barat daya kotak (0..1000).
Indeks grid = baris * 21 + kolom (x berubah paling cepat), sama dengan notebook.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from pyproj import Transformer

GRID_N = 21
GRID_STEP = 50.0
M = GRID_N * GRID_N                      # 441 titik
BOX_SIZE = (GRID_N - 1) * GRID_STEP      # 1000 m
UTM_EPSG = 32749                         # UTM 49S
WGS84_EPSG = 4326

_xs, _ys = np.meshgrid(np.arange(GRID_N) * GRID_STEP, np.arange(GRID_N) * GRID_STEP)
COORDS = np.column_stack([_xs.ravel(), _ys.ravel()]).astype(float)          # (441, 2)
DIST = np.sqrt(((COORDS[:, None, :] - COORDS[None, :, :]) ** 2).sum(-1))    # (441, 441)


@dataclass(frozen=True)
class Ctx:
    """Konteks satu skenario: n sensor, radius komunikasi rc, radius pengamatan rs."""
    n: int
    rc: float
    rs: float
    M: int
    dist: np.ndarray
    covT: np.ndarray    # covT[p, g] = True jika titik p mengamati titik g
    comm: np.ndarray    # comm[p, q] = True jika p dan q dapat berkomunikasi langsung


@lru_cache(maxsize=64)
def get_ctx(n: int, rc: float, rs: float = 100.0) -> Ctx:
    """Ctx ter-cache per (n, rc, rs); matriks dihitung dari DIST yang dibuat sekali."""
    return Ctx(n, rc, rs, M, DIST, DIST <= rs, DIST <= rc)


def reach_from(A: np.ndarray, root: int) -> np.ndarray:
    """BFS pada matriks adjacency boolean; mask simpul yang terjangkau dari root."""
    visited = np.zeros(A.shape[0], dtype=bool)
    visited[root] = True
    frontier = visited.copy()
    while True:
        new = A[frontier].any(axis=0) & ~visited
        if not new.any():
            return visited
        visited |= new
        frontier = new


class GridProjector:
    """Konversi antara koordinat lokal grid (m), UTM 49S, dan WGS84 untuk satu pusat kotak."""

    def __init__(self, lat: float, lon: float) -> None:
        self._to_utm = Transformer.from_crs(WGS84_EPSG, UTM_EPSG, always_xy=True)
        self._to_wgs = Transformer.from_crs(UTM_EPSG, WGS84_EPSG, always_xy=True)
        self.center_lat, self.center_lon = lat, lon
        self.cx, self.cy = self._to_utm.transform(lon, lat)

    def local_to_utm(self, xy: np.ndarray) -> np.ndarray:
        xy = np.asarray(xy, dtype=float)
        return xy - BOX_SIZE / 2 + np.array([self.cx, self.cy])

    def utm_to_local(self, en: np.ndarray) -> np.ndarray:
        en = np.asarray(en, dtype=float)
        return en - np.array([self.cx, self.cy]) + BOX_SIZE / 2

    def local_to_latlon(self, xy: np.ndarray) -> np.ndarray:
        """(k,2) lokal -> (k,2) [lat, lon]."""
        utm = self.local_to_utm(np.atleast_2d(xy))
        lon, lat = self._to_wgs.transform(utm[:, 0], utm[:, 1])
        return np.column_stack([lat, lon])

    def latlon_to_local(self, latlon: np.ndarray) -> np.ndarray:
        ll = np.atleast_2d(np.asarray(latlon, dtype=float))
        e, n = self._to_utm.transform(ll[:, 1], ll[:, 0])
        return self.utm_to_local(np.column_stack([e, n]))

    def bbox_latlon(self) -> tuple[float, float, float, float]:
        """(min_lon, min_lat, max_lon, max_lat) kotak 1.000 x 1.000 m."""
        corners = self.local_to_latlon(np.array([[0, 0], [BOX_SIZE, BOX_SIZE],
                                                 [0, BOX_SIZE], [BOX_SIZE, 0]]))
        return (corners[:, 1].min(), corners[:, 0].min(), corners[:, 1].max(), corners[:, 0].max())
