"""Menyusun hasil akhir (sensor, sink, tautan, titik terpantau/hole, metrik, riwayat)."""
from __future__ import annotations

import numpy as np

from ..ga.grid import COORDS, DIST, GridProjector, get_ctx


def _pt(idx: int, role: str, proj: GridProjector, ll: np.ndarray) -> dict:
    x, y = COORDS[idx]
    e, n = proj.local_to_utm(COORDS[idx : idx + 1])[0]
    return dict(index=int(idx), role=role, lat=float(ll[idx, 0]), lon=float(ll[idx, 1]),
                x=float(x), y=float(y), easting=float(e), northing=float(n))


def build_result(res: dict, params, proj: GridProjector, seed: int) -> dict:
    ctx = get_ctx(params.n, params.rc, params.rs)
    chrom = np.asarray(res["best_chrom"])
    sens, sink = chrom[:-1], int(chrom[-1])
    ll = proj.local_to_latlon(COORDS)                      # (441, 2) lat, lon
    covered = ctx.covT[sens].any(axis=0)
    nodes = np.append(sens, sink)
    links = []
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            d = DIST[nodes[i], nodes[j]]
            if d <= params.rc:
                links.append(dict(a=int(nodes[i]), b=int(nodes[j]), length=float(d),
                                  a_lat=float(ll[nodes[i], 0]), a_lon=float(ll[nodes[i], 1]),
                                  b_lat=float(ll[nodes[j], 0]), b_lon=float(ll[nodes[j], 1])))
    ls_rate = 100.0 * res["ls_success"] / res["ls_calls"] if res["ls_calls"] else 0.0
    return dict(
        sensors=[_pt(i, "sensor", proj, ll) for i in sens],
        sink=_pt(sink, "sink", proj, ll),
        links=links,
        covered_points=[_pt(i, "terpantau", proj, ll) for i in np.flatnonzero(covered)],
        uncovered_points=[_pt(i, "coverage_hole", proj, ll) for i in np.flatnonzero(~covered)],
        metrics=dict(
            coverage=res["coverage"], connectivity=res["connectivity"],
            coverage_holes=int((~covered).sum()), generations=res["generations"],
            evals=res["evals"], budget=params.budget, time_seconds=res["time"],
            ls_calls=res["ls_calls"], ls_success=res["ls_success"], ls_success_rate=ls_rate,
            valid=bool(res["found_valid"] and res["connectivity"] >= 100 - 1e-9),
            cancelled=res["cancelled"], seed=seed,
        ),
        history=dict(evals=res["history_x"], coverage=res["history"]),
        grid=dict(center=dict(lat=proj.center_lat, lon=proj.center_lon),
                  bbox=list(proj.bbox_latlon()), epsg=32749),
        params=dict(n=params.n, rc=params.rc, rs=params.rs, budget=params.budget,
                    p_ls=params.p_ls, k_cand=params.k_cand, l_max=params.l_max,
                    pop_size=params.pop_size),
    )
