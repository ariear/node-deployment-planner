"""Hybrid GA (GA + Greedy Local Search + repair MST). Port dari notebook `run_ga(variant="hybrid")`."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

from .evaluator import Evaluator, connectivity, coverage
from .grid import M, get_ctx
from .local_search import local_search
from .operators import ELITE, crossover, fix_duplicates, make_score, mutate, tournament
from .repair import repair_mst


@dataclass
class GAParams:
    n: int = 40
    rc: float = 150.0
    rs: float = 100.0
    budget: int = 100_000
    seed: Optional[int] = None
    p_ls: float = 0.1
    k_cand: int = 10
    l_max: int = 3
    pop_size: int = 100


def derive_seeds(seed: Optional[int]) -> tuple[int, int]:
    """(seed populasi awal, seed GA) dari satu seed; seed None -> acak (dicatat di hasil)."""
    ss = np.random.SeedSequence(seed)
    s = ss.generate_state(2)
    return int(s[0]), int(s[1])


def run_hybrid_ga(p: GAParams,
                  on_progress: Optional[Callable[[int, float], None]] = None,
                  cancel_event: Optional[threading.Event] = None) -> dict:
    """Jalankan Hybrid GA sampai anggaran evaluasi habis (atau dibatalkan)."""
    ctx = get_ctx(p.n, p.rc, p.rs)
    ev = Evaluator(ctx, p.budget, on_progress=on_progress, cancel_event=cancel_event)
    s_init, s_run = derive_seeds(p.seed)
    rng_init, rng = np.random.default_rng(s_init), np.random.default_rng(s_run)
    POP = p.pop_size
    t0 = time.perf_counter()

    pop = np.array([rng_init.choice(M, p.n + 1, replace=False) for _ in range(POP)])
    cov = np.zeros(POP)
    val = np.zeros(POP, dtype=bool)
    for i in range(POP):
        repair_mst(pop[i], ctx, rng)
        cov[i], val[i] = ev.evaluate(pop[i])
    score = make_score(cov, val)

    gens = ls_calls = ls_succ = 0
    while not ev.exhausted:
        order = np.argsort(-score)
        new_pop = [pop[i].copy() for i in order[:ELITE]]           # elitisme (tanpa local search)
        new_cov = [cov[i] for i in order[:ELITE]]
        new_val = [val[i] for i in order[:ELITE]]
        while len(new_pop) < POP and not ev.exhausted:
            p1, p2 = pop[tournament(score, rng)], pop[tournament(score, rng)]
            for child in crossover(p1, p2, rng):
                # Satu-satunya selisih dari notebook: berhenti bila anggaran habis di tengah
                # pasangan keturunan, agar overshoot anggaran <= 1 evaluasi.
                if len(new_pop) >= POP or ev.exhausted:
                    break
                child = fix_duplicates(mutate(child, rng, M), rng, M)
                repair_mst(child, ctx, rng)
                if rng.random() < p.p_ls:
                    ls_calls += 1
                    ls_succ += int(local_search(child, ctx, ev, rng, p.k_cand, p.l_max))
                c, v = ev.evaluate(child)
                new_pop.append(child)
                new_cov.append(c)
                new_val.append(v)
        if len(new_pop) == POP:
            pop, cov, val = np.array(new_pop), np.array(new_cov), np.array(new_val)
            score = make_score(cov, val)
            gens += 1
    elapsed = time.perf_counter() - t0

    best = ev.best_chrom if ev.best_chrom is not None else pop[np.argmax(score)]
    hist = np.array(ev.history)
    if len(hist) < ev.n_points:
        hist = np.concatenate([hist, np.full(ev.n_points - len(hist), hist[-1] if len(hist) else 0.0)])
    hist_x = np.linspace(p.budget / ev.n_points, p.budget, ev.n_points)
    return dict(
        coverage=float(coverage(ctx, best)), connectivity=float(connectivity(ctx, best)),
        time=elapsed, generations=int(gens), evals=int(ev.count), ls_calls=int(ls_calls),
        ls_success=int(ls_succ),
        history=[float(h) for h in hist], history_x=[float(x) for x in hist_x],
        best_chrom=best.copy(), cancelled=ev.cancelled, seed_init=s_init, seed_run=s_run,
        found_valid=ev.best_chrom is not None,
    )
