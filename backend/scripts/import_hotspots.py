"""Impor titik api dari file ekspor SiPongi (CSV atau GeoJSON) ke data/hotspots.geojson.

Tidak memanggil API apa pun; hanya membaca file yang Anda unduh/ekspor sendiri.
CSV: kolom latitude/longitude dikenali otomatis (lat, latitude, lon, lng, longitude, long).
Contoh:
  python scripts/import_hotspots.py ekspor_sipongi.csv
  python scripts/import_hotspots.py ekspor.geojson --bbox 109.6 -3.3 110.7 -2.2
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

LAT = ("lat", "latitude", "y")
LON = ("lon", "lng", "long", "longitude", "x")


def from_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096); f.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        rows = list(csv.DictReader(f, dialect=dialect))
    if not rows:
        return []
    keys = {k.lower().strip(): k for k in rows[0]}
    lat_k = next((keys[k] for k in LAT if k in keys), None)
    lon_k = next((keys[k] for k in LON if k in keys), None)
    if not (lat_k and lon_k):
        raise SystemExit(f"Kolom lat/lon tidak ditemukan. Kolom tersedia: {list(rows[0])}")
    feats = []
    for r in rows:
        try:
            lat, lon = float(str(r[lat_k]).replace(",", ".")), float(str(r[lon_k]).replace(",", "."))
        except ValueError:
            continue
        props = {k: v for k, v in r.items() if k not in (lat_k, lon_k)}
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
                      "properties": props})
    return feats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output", default=str(Path(__file__).resolve().parents[1] / "data" / "hotspots.geojson"))
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("MIN_LON", "MIN_LAT", "MAX_LON", "MAX_LAT"))
    a = ap.parse_args()

    src = Path(a.input)
    if src.suffix.lower() in (".geojson", ".json"):
        feats = [f for f in json.loads(src.read_text(encoding="utf-8")).get("features", [])
                 if f.get("geometry", {}) and f["geometry"].get("type") == "Point"]
    else:
        feats = from_csv(src)
    if a.bbox:
        x0, y0, x1, y1 = a.bbox
        feats = [f for f in feats if x0 <= f["geometry"]["coordinates"][0] <= x1
                 and y0 <= f["geometry"]["coordinates"][1] <= y1]
    gj = {"type": "FeatureCollection",
          "metadata": {"is_sample": False, "source": src.name,
                       "message": "Titik api (impor dari file ekspor)."},
          "features": feats}
    Path(a.output).write_text(json.dumps(gj), encoding="utf-8")
    print(f"Tersimpan: {a.output} ({len(feats)} titik)")


if __name__ == "__main__":
    main()
