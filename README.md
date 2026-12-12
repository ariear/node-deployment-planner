# Node Deployment Planner

Alat bantu awal perancangan penempatan node sensor dan sink WSN untuk peringatan dini karhutla di lahan gambut
(Hybrid GA = GA + Greedy Local Search + repair konektivitas berbasis MST).

## Struktur

```
backend/
  app/
    main.py                  FastAPI + CORS (env CORS_ORIGINS, default localhost:5173)
    models.py                skema pydantic (validasi input)
    ga/
      grid.py                grid 21x21, DIST/covT/comm boolean, BFS, GridProjector (EPSG:32749 <-> 4326)
      evaluator.py           coverage, connectivity, Evaluator (anggaran, solusi valid terbaik, riwayat)
      operators.py           turnamen, crossover 1 titik, mutasi ganti-gen, perbaikan duplikat
      repair.py              repair_mst
      local_search.py        Greedy Local Search (Lamarckian)
      hybrid_ga.py           run_hybrid_ga (+ derive_seeds)
    services/jobs.py         JobManager (ThreadPoolExecutor), pembatalan lewat threading.Event
    services/result.py       penyusun hasil (sensor, sink, tautan, terpantau/hole, metrik, riwayat)
    routers/jobs.py          /api/jobs ...
    routers/layers.py        /api/layers/peat, /hotspots, /peat/intersects
    routers/grid.py          /api/grid (pratinjau 441 titik)
  scripts/prepare_peat.py    shapefile -> data/peat.geojson (EPSG:4326, disederhanakan)
  scripts/import_hotspots.py CSV/GeoJSON ekspor SiPongi -> data/hotspots.geojson
  data/hotspots.geojson      SAMPEL DUMMY (metadata.is_sample = true)
  tests/                     pytest (31 test)
frontend/                    React + Vite + TypeScript + react-leaflet + Recharts + Tailwind
  src/App.tsx                tata letak, state area/layer/parameter
  src/api.ts                 klien REST + SSE (fallback polling)
  src/hooks/useOptimizer.ts  siklus job: mulai, progress live, batal, hasil
  src/components/            MapView, ParamPanel, MetricsPanel, ConvergenceChart
  src/export.ts              ekspor GeoJSON dan CSV
docker-compose.yml
```

## Menjalankan backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000             # dokumentasi interaktif: http://localhost:8000/docs
pytest -q                                             # 31 test, ~25 detik
```

## Menjalankan frontend

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173 ; /api diteruskan ke backend di :8000 (proxy Vite)
npm run build        # build produksi ke frontend/dist
```

## API

| Endpoint                                            | Keterangan                                                                                                 |
| --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `POST /api/jobs`                                  | body `{center:{lat,lon}, n, rc, rs, budget, seed?, p_ls, k_cand, l_max, pop_size}` -> `{job_id}` (202) |
| `GET /api/jobs/{id}`                              | `status`, `evals`, `budget`, `progress`, `best_coverage`, `seed`                               |
| `GET /api/jobs/{id}/events`                       | SSE: event `progress` tiap 0,3 dtk, `end` saat selesai                                                 |
| `GET /api/jobs/{id}/result`                       | sensors, sink, links, covered/uncovered points, metrics, history, grid                                     |
| `DELETE /api/jobs/{id}`                           | batalkan                                                                                                   |
| `GET /api/layers/peat?bbox=` / `hotspots?bbox=` | GeoJSON per bbox `min_lon,min_lat,max_lon,max_lat`; `metadata.available/is_sample/message`             |
| `GET /api/grid?lat=&lon=`                         | pratinjau 441 titik + sudut kotak (dihitung dengan pyproj)                                                 |
| `GET /api/layers/peat/intersects?lat=&lon=`       | apakah kotak terpilih beririsan dengan gambut (`null` jika data belum ada)                               |

Validasi: `1 <= n < 441`, `rc, rs > 0`, `1.000 <= budget <= 200.000`.

Koordinat hasil: `x, y` = meter lokal dari sudut barat daya kotak (0-1000); `easting, northing` = UTM 49S (EPSG:32749);
`lat, lon` = WGS84. Seed selalu dicatat di hasil (acak bila tidak diisi) sehingga eksekusi bisa diulang.

## Data layer

- **Polygon Gambut:** Data gambuat didapat dari Kementrian Pertanian tahun 2012.
- **Titik api :** Data titik api didapat dari situs SiPongi milik Kementrian Kehutanan.
- Kedua layer hanya informasi visual dan tidak masuk fungsi fitness.
