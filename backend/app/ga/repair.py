"""Repair konektivitas berbasis MST (varian Hybrid)."""
from __future__ import annotations

import numpy as np
from scipy.sparse.csgraph import minimum_spanning_tree

from .evaluator import connectivity
from .grid import Ctx, reach_from


def repair_mst(chrom: np.ndarray, ctx: Ctx, rng=None) -> bool:
    """Ubah chrom in-place sampai semua sensor terhubung ke sink. True jika valid.

    1. MST sensor+sink (jarak Euclidean). 2. BFS dari sink pada graf komunikasi.
    3. Sisi MST terpendek yang melintasi pemisah sink/terputus: sensor di ujung terputus
       dipindah ke titik kosong terdekat dari posisi semula dalam rc dari ujung lainnya.
    4. Ulangi (maks. n+1 putaran).
    """
    n, M = ctx.n, ctx.M
    for _ in range(n + 1):
        D = ctx.dist[np.ix_(chrom, chrom)]
        reached = reach_from(D <= ctx.rc, n)
        if reached.all():
            return True
        T = minimum_spanning_tree(D).tocoo()
        cross = reached[T.row] != reached[T.col]
        e = np.argmin(np.where(cross, T.data, np.inf))
        a, b = T.row[e], T.col[e]
        u, v = (a, b) if reached[a] else (b, a)
        free = np.ones(M, dtype=bool)
        free[chrom] = False
        idx = np.flatnonzero(free & (ctx.dist[chrom[u]] <= ctx.rc))
        if len(idx) > 0:
            q = idx[np.argmin(ctx.dist[chrom[v], idx])]
        else:                                    # cadangan: titik kosong terdekat ke u
            idx = np.flatnonzero(free)
            q = idx[np.argmin(ctx.dist[chrom[u], idx])]
        chrom[v] = q
    return connectivity(ctx, chrom) >= 100.0 - 1e-9
