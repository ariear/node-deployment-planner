"""Operator GA: seleksi turnamen, crossover satu titik, mutasi ganti-gen, perbaikan duplikat."""
from __future__ import annotations

import numpy as np

PC, PM, ELITE, TOURN = 0.8, 0.01, 2, 2


def fix_duplicates(chrom: np.ndarray, rng: np.random.Generator, m: int) -> np.ndarray:
    """Titik grid yang berulang diganti titik yang belum terpakai."""
    _, first = np.unique(chrom, return_index=True)
    if len(first) == len(chrom):
        return chrom
    dup = np.ones(len(chrom), dtype=bool)
    dup[first] = False
    free = np.ones(m, dtype=bool)
    free[chrom[~dup]] = False
    chrom[dup] = rng.choice(np.flatnonzero(free), dup.sum(), replace=False)
    return chrom


def crossover(p1: np.ndarray, p2: np.ndarray, rng: np.random.Generator, pc: float = PC):
    """Satu titik dengan probabilitas pc; titik potong 1..n agar kedua induk berkontribusi."""
    if rng.random() < pc:
        k = rng.integers(1, len(p1))
        return np.concatenate((p1[:k], p2[k:])), np.concatenate((p2[:k], p1[k:]))
    return p1.copy(), p2.copy()


def mutate(chrom: np.ndarray, rng: np.random.Generator, m: int, pm: float = PM) -> np.ndarray:
    """Ganti-gen acak dengan probabilitas pm per gen."""
    mask = rng.random(len(chrom)) < pm
    if mask.any():
        chrom[mask] = rng.integers(0, m, mask.sum())
    return chrom


def tournament(score: np.ndarray, rng: np.random.Generator) -> int:
    """Turnamen ukuran 2; skor = cakupan + 1000 jika valid (valid diprioritaskan)."""
    i, j = rng.choice(len(score), 2, replace=False)
    return i if score[i] >= score[j] else j


def make_score(cov, valid):
    return cov + 1000.0 * valid
