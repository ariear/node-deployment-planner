import numpy as np
import pytest

from app.ga.evaluator import connectivity, coverage
from app.ga.grid import BOX_SIZE, COORDS, M, GridProjector, get_ctx
from app.ga.hybrid_ga import GAParams, run_hybrid_ga
from app.ga.operators import fix_duplicates
from app.ga.repair import repair_mst

CONFIGS = [(20, 100), (40, 150), (60, 200), (30, 150), (100, 100)]


def test_grid_shape():
    assert M == 441 and COORDS.shape == (441, 2)
    assert COORDS.max() == BOX_SIZE == 1000


@pytest.mark.parametrize("n,rc", CONFIGS)
def test_repair_mst_valid_and_no_duplicates(n, rc):
    ctx = get_ctx(n, rc, 100.0)
    rng = np.random.default_rng(0)
    for _ in range(30):
        c = rng.choice(M, n + 1, replace=False)
        assert repair_mst(c, ctx, rng)
        assert len(set(c.tolist())) == n + 1
        assert connectivity(ctx, c) == pytest.approx(100.0)


def test_fix_duplicates():
    rng = np.random.default_rng(1)
    c = np.array([5, 5, 7, 7, 7, 9])
    out = fix_duplicates(c, rng, M)
    assert len(set(out.tolist())) == len(out)


@pytest.mark.parametrize("budget", [1000, 1234, 2000])
def test_budget_not_exceeded(budget):
    r = run_hybrid_ga(GAParams(n=30, rc=150, budget=budget, seed=3, p_ls=0.5))
    assert r["evals"] <= budget + 1


def test_same_seed_identical():
    a = run_hybrid_ga(GAParams(n=30, rc=150, budget=1500, seed=42))
    b = run_hybrid_ga(GAParams(n=30, rc=150, budget=1500, seed=42))
    assert np.array_equal(a["best_chrom"], b["best_chrom"])
    assert a["history"] == b["history"] and a["generations"] == b["generations"]
    c = run_hybrid_ga(GAParams(n=30, rc=150, budget=1500, seed=43))
    assert not np.array_equal(a["best_chrom"], c["best_chrom"])


def test_sanity_n30():
    r = run_hybrid_ga(GAParams(n=30, rc=150, budget=2000, seed=1))
    ctx = get_ctx(30, 150, 100.0)
    ch = r["best_chrom"]
    assert connectivity(ctx, ch) == pytest.approx(100.0) and r["found_valid"]
    assert len(set(ch.tolist())) == 31
    assert 60 <= r["coverage"] <= 100
    assert r["history"] == sorted(r["history"])        # riwayat terbaik tidak turun


def test_cancel_stops_early():
    import threading
    ev = threading.Event()
    ev.set()
    r = run_hybrid_ga(GAParams(n=30, rc=150, budget=50_000, seed=1), cancel_event=ev)
    assert r["cancelled"] and r["evals"] < 50_000


@pytest.mark.parametrize("lat,lon", [(-2.72, 110.25), (-3.1, 109.9), (-1.0, 111.5)])
def test_projection_roundtrip(lat, lon):
    pr = GridProjector(lat, lon)
    ll = pr.local_to_latlon(COORDS)
    back = pr.latlon_to_local(ll)
    assert np.abs(back - COORDS).max() < 1e-3                    # < 1 mm
    mid = pr.local_to_latlon(np.array([[500.0, 500.0]]))[0]      # pusat kotak = titik pilihan
    assert mid[0] == pytest.approx(lat, abs=1e-8) and mid[1] == pytest.approx(lon, abs=1e-8)
    # spasi grid 50 m terjaga (faktor skala UTM ~0.9996 -> toleransi 0.1%)
    d = np.hypot(*(pr.local_to_utm(COORDS[1]) - pr.local_to_utm(COORDS[0])))
    assert d == pytest.approx(50.0, rel=1e-9)
