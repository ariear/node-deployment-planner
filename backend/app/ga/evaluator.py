"""Fungsi cakupan/konektivitas dan Evaluator (penghitung anggaran + solusi valid terbaik)."""
from __future__ import annotations

import threading
from typing import Callable, Optional

import numpy as np

from .grid import Ctx, reach_from


def coverage(ctx: Ctx, chrom: np.ndarray) -> float:
    """Persentase titik pengamatan yang terpantau minimal satu sensor (sink tidak dihitung)."""
    return ctx.covT[chrom[:-1]].any(axis=0).mean() * 100.0


def connectivity(ctx: Ctx, chrom: np.ndarray) -> float:
    """Persentase sensor yang punya jalur ke sink (sink = gen terakhir)."""
    A = ctx.comm[np.ix_(chrom, chrom)]
    reached = reach_from(A, ctx.n)
    return reached[:-1].mean() * 100.0


class Evaluator:
    """Satu pemanggilan evaluate() = satu evaluasi fitness. Melacak solusi VALID terbaik.

    on_progress(count, best_cov) dipanggil kira-kira tiap budget/200 evaluasi.
    cancel_event (threading.Event) yang di-set membuat `exhausted` bernilai True.
    """

    def __init__(self, ctx: Ctx, budget: int, n_points: int = 200,
                 on_progress: Optional[Callable[[int, float], None]] = None,
                 cancel_event: Optional[threading.Event] = None) -> None:
        self.ctx, self.budget = ctx, budget
        self.count = 0
        self.best_cov, self.best_chrom = -1.0, None
        self.n_points = n_points
        self.step = budget / n_points
        self.next_rec = self.step
        self.history: list[float] = []
        self.on_progress = on_progress
        self.cancel_event = cancel_event
        self._progress_every = max(1, budget // n_points)

    @property
    def cancelled(self) -> bool:
        return self.cancel_event is not None and self.cancel_event.is_set()

    @property
    def exhausted(self) -> bool:
        return self.count >= self.budget or self.cancelled

    def evaluate(self, chrom: np.ndarray) -> tuple[float, bool]:
        """Mengembalikan (cakupan, valid)."""
        self.count += 1
        cov = coverage(self.ctx, chrom)
        valid = connectivity(self.ctx, chrom) >= 100.0 - 1e-9
        if valid and cov > self.best_cov:
            self.best_cov, self.best_chrom = cov, chrom.copy()
        while self.count >= self.next_rec and len(self.history) < self.n_points:
            self.history.append(max(self.best_cov, 0.0))
            self.next_rec += self.step
        if self.on_progress is not None and self.count % self._progress_every == 0:
            self.on_progress(self.count, max(self.best_cov, 0.0))
        return cov, valid
