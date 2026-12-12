"""Ubah shapefile gambut (Kementan 2012 / WRI) menjadi data/peat.geojson (EPSG:4326, disederhanakan).

Contoh:
  python scripts/prepare_peat.py path/ke/peat.shp --bbox 109.6 -3.3 110.7 -2.2 --tolerance 0.0001
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import box


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shapefile")
    ap.add_argument("-o", "--output", default=str(Path(__file__).resolve().parents[1] / "data" / "peat.geojson"))
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("MIN_LON", "MIN_LAT", "MAX_LON", "MAX_LAT"),
                    help="potong ke area ini (derajat, EPSG:4326)")
    ap.add_argument("--tolerance", type=float, default=0.0001, help="toleransi simplifikasi (derajat, ~11 m)")
    ap.add_argument("--keep", nargs="*", default=[], help="kolom atribut yang dipertahankan")
    a = ap.parse_args()

    gdf = gpd.read_file(a.shapefile)
    if gdf.crs is None:
        raise SystemExit("Shapefile tidak punya CRS; tetapkan dulu (mis. dengan ogr2ogr -a_srs).")
    gdf = gdf.to_crs(4326)
    if a.bbox:
        gdf = gpd.clip(gdf, box(*a.bbox))
    gdf["geometry"] = gdf.geometry.make_valid().simplify(a.tolerance, preserve_topology=True)
    gdf = gdf[~gdf.geometry.is_empty & gdf.geometry.notna()]
    gdf = gdf[[c for c in a.keep if c in gdf.columns] + ["geometry"]]
    gj = json.loads(gdf.to_json(drop_id=True))
    gj["metadata"] = {"is_sample": False, "source": Path(a.shapefile).name,
                      "message": "Polygon lahan gambut (sumber: Kementan 2012 / WRI, disederhanakan)."}
    Path(a.output).write_text(json.dumps(gj), encoding="utf-8")
    print(f"Tersimpan: {a.output} ({len(gdf)} fitur)")


if __name__ == "__main__":
    main()
