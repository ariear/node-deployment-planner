import json
import time

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import layers

client = TestClient(app)
BODY = {"center": {"lat": -2.72, "lon": 110.22}, "n": 30, "rc": 150, "rs": 100,
        "budget": 2000, "seed": 5}


def _wait(job_id, timeout=60):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = client.get(f"/api/jobs/{job_id}").json()
        if st["status"] in ("done", "cancelled", "failed"):
            return st
        time.sleep(0.1)
    raise TimeoutError


def test_job_lifecycle_and_result():
    r = client.post("/api/jobs", json=BODY)
    assert r.status_code == 202
    jid = r.json()["job_id"]
    assert _wait(jid)["status"] == "done"
    res = client.get(f"/api/jobs/{jid}/result").json()
    m = res["metrics"]
    assert m["connectivity"] == 100 and m["valid"] and m["evals"] <= 2001
    assert len(res["sensors"]) == 30 and res["sink"]["role"] == "sink"
    assert len(res["covered_points"]) + len(res["uncovered_points"]) == 441
    assert m["coverage_holes"] == len(res["uncovered_points"])
    assert len(res["history"]["evals"]) == len(res["history"]["coverage"]) == 200
    # seed sama -> hasil sama
    jid2 = client.post("/api/jobs", json=BODY).json()["job_id"]
    _wait(jid2)
    res2 = client.get(f"/api/jobs/{jid2}/result").json()
    assert [s["index"] for s in res["sensors"]] == [s["index"] for s in res2["sensors"]]


def test_sse_events():
    jid = client.post("/api/jobs", json={**BODY, "seed": 6}).json()["job_id"]
    with client.stream("GET", f"/api/jobs/{jid}/events") as s:
        text = "".join(s.iter_text())
    assert "event: progress" in text and "event: end" in text


def test_cancel():
    jid = client.post("/api/jobs", json={**BODY, "budget": 200_000, "n": 60}).json()["job_id"]
    time.sleep(0.5)
    assert client.delete(f"/api/jobs/{jid}").status_code == 200
    st = _wait(jid)
    assert st["status"] == "cancelled" and st["evals"] < 200_000


@pytest.mark.parametrize("patch", [{"n": 441}, {"n": 0}, {"rc": 0}, {"rs": -1}, {"budget": 999},
                                   {"budget": 200_001}, {"p_ls": 1.5}])
def test_validation(patch):
    assert client.post("/api/jobs", json={**BODY, **patch}).status_code == 422


def test_unknown_job():
    assert client.get("/api/jobs/nope").status_code == 404
    assert client.get("/api/jobs/nope/result").status_code == 404


def test_layers_missing_and_present(tmp_path, monkeypatch):
    monkeypatch.setattr(layers, "DATA_DIR", tmp_path)
    r = client.get("/api/layers/peat").json()
    assert r["features"] == [] and r["metadata"]["available"] is False
    assert client.get("/api/layers/peat/intersects?lat=-2.72&lon=110.22").json()["intersects"] is None
    poly = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {},
            "geometry": {"type": "Polygon", "coordinates": [[[110.21, -2.73], [110.23, -2.73],
                         [110.23, -2.71], [110.21, -2.71], [110.21, -2.73]]]}}]}
    (tmp_path / "peat.geojson").write_text(json.dumps(poly))
    assert len(client.get("/api/layers/peat?bbox=110.2,-2.74,110.24,-2.70").json()["features"]) == 1
    assert client.get("/api/layers/peat?bbox=111,-2,111.1,-1.9").json()["features"] == []
    assert client.get("/api/layers/peat/intersects?lat=-2.72&lon=110.22").json() == {"available": True, "intersects": True}
    assert client.get("/api/layers/peat/intersects?lat=-2.0&lon=111.0").json()["intersects"] is False
    assert client.get("/api/layers/peat?bbox=bad").status_code == 422


def test_hotspots_sample_flag():
    r = client.get("/api/layers/hotspots").json()
    assert r["metadata"]["is_sample"] is True and r["metadata"]["count"] == len(r["features"]) > 0


def test_cors_header():
    r = client.options("/api/jobs", headers={"Origin": "http://localhost:5173",
                                             "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_grid_preview():
    r = client.get("/api/grid?lat=-2.72&lon=110.22").json()
    assert len(r["points"]) == 441 and len(r["corners"]) == 4
    assert r["points"][220] == pytest.approx([-2.72, 110.22], abs=1e-7)   # titik tengah = pusat
