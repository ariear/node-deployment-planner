"""Greedy Local Search (Lamarckian) untuk keturunan terpilih."""
from __future__ import annotations

import numpy as np

from .evaluator import Evaluator, coverage
from .grid import Ctx


def local_search(chrom: np.ndarray, ctx: Ctx, ev: Evaluator, rng: np.random.Generator,
                 k_cand: int = 10, l_max: int = 3) -> bool:
    """Ubah chrom in-place. True jika cakupan akhir lebih tinggi dari awal.

    Sensor berkontribusi unik terkecil dipindah ke salah satu K titik kosong dengan tambahan
    cakupan terbesar; tiap kandidat dievaluasi penuh (1 evaluasi). Sink tidak dipindahkan.
    """
    M = ctx.M
    cov0 = cur = coverage(ctx, chrom)
    for _ in range(l_max):
        if ev.exhausted:
            break
        sensors = chrom[:-1]
        covs = ctx.covT[sensors]
        cnt = covs.sum(axis=0)
        contrib = (covs & (cnt == 1)).sum(axis=1)
        j = rng.choice(np.flatnonzero(contrib == contrib.min()))
        covered_wo = (cnt - covs[j].astype(int)) > 0
        free = np.ones(M, dtype=bool)
        free[chrom] = False
        fidx = np.flatnonzero(free)
        gain = (ctx.covT[fidx] & ~covered_wo).sum(axis=1)
        top = fidx[np.argsort(-gain, kind="stable")[:k_cand]]
        best = None
        for q in top:
            if ev.exhausted:
                break
            trial = chrom.copy()
            trial[j] = q
            cv, vl = ev.evaluate(trial)
            if vl and (best is None or cv > best[0]):
                best = (cv, q)
        if best is None or best[0] <= cur + 1e-12:
            break
        chrom[j] = best[1]
        cur = best[0]
    return cur > cov0 + 1e-12
