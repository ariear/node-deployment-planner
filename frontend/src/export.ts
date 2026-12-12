import type { JobResult } from "./types";

function download(name: string, mime: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type: mime }));
  const a = document.createElement("a");
  a.href = url; a.download = name; a.click();
  URL.revokeObjectURL(url);
}

const stamp = () => new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");

/** GeoJSON: sensor, sink, dan tautan komunikasi (EPSG:4326). */
export function exportGeoJSON(r: JobResult) {
  const pt = (n: JobResult["sink"], role: string): GeoJSON.Feature => ({
    type: "Feature", geometry: { type: "Point", coordinates: [n.lon, n.lat] },
    properties: { peran: role, indeks_grid: n.index, x_m: n.x, y_m: n.y },
  });
  const fc: GeoJSON.FeatureCollection = {
    type: "FeatureCollection",
    features: [
      ...r.sensors.map((s) => pt(s, "sensor")),
      pt(r.sink, "sink"),
      ...r.links.map((l): GeoJSON.Feature => ({
        type: "Feature",
        geometry: { type: "LineString", coordinates: [[l.a_lon, l.a_lat], [l.b_lon, l.b_lat]] },
        properties: { peran: "tautan", panjang_m: Math.round(l.length * 10) / 10 },
      })),
    ],
  };
  download(`wsn-karhutla-${stamp()}.geojson`, "application/geo+json", JSON.stringify(fc));
}

/** CSV koordinat node: lat, lon, x, y, peran (x,y = meter lokal dari sudut barat daya kotak). */
export function exportCSV(r: JobResult) {
  const rows = [...r.sensors.map((s) => [s, "sensor"] as const), [r.sink, "sink"] as const];
  const lines = ["lat,lon,x,y,peran", ...rows.map(([n, role]) => `${n.lat.toFixed(7)},${n.lon.toFixed(7)},${n.x},${n.y},${role}`)];
  download(`wsn-karhutla-node-${stamp()}.csv`, "text/csv", lines.join("\n") + "\n");
}
