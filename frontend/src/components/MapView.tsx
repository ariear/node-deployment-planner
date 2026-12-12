import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { Circle, CircleMarker, GeoJSON, MapContainer, Marker, Polygon, Polyline, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import type { GridPreview, JobResult, LatLon, LayerData } from "../types";

export type Basemap = "esri" | "osm";

const BASEMAPS: Record<Basemap, { url: string; attribution: string }> = {
  esri: {
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community",
  },
  osm: { url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png", attribution: "&copy; OpenStreetMap contributors" },
};

const mk = (html: string, size: number) =>
  L.divIcon({ html, className: "wsn-icon", iconSize: [size, size], iconAnchor: [size / 2, size / 2] });

const sensorIcon = mk('<svg width="20" height="20" viewBox="0 0 20 20"><polygon points="10,2 18,17 2,17" fill="#2563eb" stroke="#fff" stroke-width="1.5"/></svg>', 20);
const sinkIcon = mk('<svg width="30" height="30" viewBox="0 0 30 30"><polygon points="15,2 18.5,11 28,11.5 20.5,17.5 23,27 15,21.5 7,27 9.5,17.5 2,11.5 11.5,11" fill="#facc15" stroke="#1e293b" stroke-width="1.5"/></svg>', 30);
const holeIcon = mk('<svg width="12" height="12" viewBox="0 0 12 12"><path d="M2 2L10 10M10 2L2 10" stroke="#dc2626" stroke-width="2.2" stroke-linecap="round"/></svg>', 12);
const pinIcon = mk('<svg width="26" height="26" viewBox="0 0 26 26"><circle cx="13" cy="13" r="5" fill="none" stroke="#fff" stroke-width="2.5"/><circle cx="13" cy="13" r="5" fill="none" stroke="#0f172a" stroke-width="1"/><path d="M13 1v6M13 19v6M1 13h6M19 13h6" stroke="#fff" stroke-width="2.5"/><path d="M13 1v6M13 19v6M1 13h6M19 13h6" stroke="#0f172a" stroke-width="1"/></svg>', 26);

function Events({ onPick, locked, onBounds }: { onPick: (c: LatLon) => void; locked: boolean; onBounds: (b: string) => void }) {
  const map = useMap();
  const report = () => { const b = map.getBounds(); onBounds(`${b.getWest()},${b.getSouth()},${b.getEast()},${b.getNorth()}`); };
  useEffect(report, []); // eslint-disable-line react-hooks/exhaustive-deps
  useMapEvents({
    click: (e) => { if (!locked) onPick({ lat: e.latlng.lat, lon: e.latlng.lng }); },
    moveend: report,
  });
  return null;
}

interface Props {
  center: LatLon; onPick: (c: LatLon) => void; locked: boolean;
  grid: GridPreview | null; result: JobResult | null;
  basemap: Basemap; peat: LayerData | null; hotspots: LayerData | null;
  showPeat: boolean; showHotspots: boolean; onBounds: (b: string) => void; layerVersion: number;
}

export default function MapView(p: Props) {
  const r = p.result;
  const boxPoly = r ? [[r.grid.bbox[1], r.grid.bbox[0]], [r.grid.bbox[1], r.grid.bbox[2]], [r.grid.bbox[3], r.grid.bbox[2]], [r.grid.bbox[3], r.grid.bbox[0]]] as [number, number][] : null;
  const bm = BASEMAPS[p.basemap];

  return (
    <div className="relative h-full w-full">
      <MapContainer center={[p.center.lat, p.center.lon]} zoom={15} maxZoom={19} preferCanvas className="h-full w-full">
        <TileLayer key={p.basemap} url={bm.url} attribution={bm.attribution} maxZoom={19} />
        <Events onPick={p.onPick} locked={p.locked} onBounds={p.onBounds} />

        {p.showPeat && p.peat && p.peat.features.length > 0 && (
          <GeoJSON key={`peat-${p.layerVersion}`} data={p.peat as GeoJSON.FeatureCollection}
            style={{ color: "#b45309", weight: 1, fillColor: "#f59e0b", fillOpacity: 0.25 }} interactive={false} />
        )}
        {p.showHotspots && p.hotspots?.features.map((f, i) => {
          const [lon, lat] = (f.geometry as GeoJSON.Point).coordinates;
          return (
            <CircleMarker key={`hs-${p.layerVersion}-${i}`} center={[lat, lon]} radius={6}
              pathOptions={{ color: "#fff", weight: 1.5, fillColor: "#ea580c", fillOpacity: 0.95 }}>
              <Tooltip>{p.hotspots?.metadata.is_sample ? "Titik api (SAMPEL)" : "Titik api"}</Tooltip>
            </CircleMarker>
          );
        })}

        {/* Kotak area + pratinjau grid (sebelum ada hasil) */}
        {p.grid && !r && (
          <>
            <Polygon positions={p.grid.corners} pathOptions={{ color: "#38bdf8", weight: 2, fillOpacity: 0.05, dashArray: "6 4" }} interactive={false} />
            {p.grid.points.map((pt, i) => (
              <CircleMarker key={i} center={pt} radius={2} pathOptions={{ stroke: false, fillColor: "#e2e8f0", fillOpacity: 0.9 }} interactive={false} />
            ))}
          </>
        )}
        {!r && (
          <Marker position={[p.center.lat, p.center.lon]} icon={pinIcon} draggable={!p.locked}
            eventHandlers={{ dragend: (e) => { const ll = (e.target as L.Marker).getLatLng(); p.onPick({ lat: ll.lat, lon: ll.lng }); } }} />
        )}

        {/* Hasil */}
        {r && boxPoly && (
          <>
            <Polygon positions={boxPoly} pathOptions={{ color: "#38bdf8", weight: 2, fillOpacity: 0, dashArray: "6 4" }} interactive={false} />
            {r.sensors.map((s) => (
              <Circle key={`c-${s.index}`} center={[s.lat, s.lon]} radius={r.params.rs}
                pathOptions={{ stroke: false, fillColor: "#3b82f6", fillOpacity: 0.12 }} interactive={false} />
            ))}
            {r.links.map((l, i) => (
              <Polyline key={`l-${i}`} positions={[[l.a_lat, l.a_lon], [l.b_lat, l.b_lon]]}
                pathOptions={{ color: "#cbd5e1", weight: 1.6, opacity: 0.9 }} interactive={false} />
            ))}
            {r.covered_points.map((c) => (
              <CircleMarker key={`g-${c.index}`} center={[c.lat, c.lon]} radius={2.5}
                pathOptions={{ stroke: false, fillColor: "#22c55e", fillOpacity: 1 }} interactive={false} />
            ))}
            {r.uncovered_points.map((c) => (
              <Marker key={`h-${c.index}`} position={[c.lat, c.lon]} icon={holeIcon} interactive={false} />
            ))}
            {r.sensors.map((s) => (
              <Marker key={`s-${s.index}`} position={[s.lat, s.lon]} icon={sensorIcon}>
                <Tooltip>Sensor (grid {s.index}) · x={s.x} m, y={s.y} m</Tooltip>
              </Marker>
            ))}
            <Marker position={[r.sink.lat, r.sink.lon]} icon={sinkIcon} zIndexOffset={1000}>
              <Tooltip>Sink (grid {r.sink.index}) · x={r.sink.x} m, y={r.sink.y} m</Tooltip>
            </Marker>
          </>
        )}
      </MapContainer>

      <div className="pointer-events-none absolute bottom-6 left-2 z-[1000] rounded-md bg-white/90 px-2.5 py-2 text-[11px] leading-5 text-slate-700 shadow">
        {r ? (
          <>
            <div><span className="text-blue-600">▲</span> Sensor</div>
            <div><span className="text-yellow-500">★</span> Sink</div>
            <div><span className="text-slate-400">━</span> Tautan komunikasi</div>
            <div><span className="text-green-500">●</span> Titik terpantau</div>
            <div><span className="text-red-600">✕</span> Coverage hole</div>
          </>
        ) : (
          <div>Klik peta atau geser penanda untuk memilih pusat kotak 1.000 × 1.000 m</div>
        )}
      </div>
    </div>
  );
}
