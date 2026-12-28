import L from "leaflet";
import { useMemo, useState } from "react";
import { useMap, useMapEvents } from "react-leaflet";
// Comme sur l'app : pas de regroupement, les lieux aux mêmes coordonnées sont légèrement écartés en cercle.
export const spreadOverlapping = (venues, radius = 0.00035) => {
  const groups = {};
  venues.forEach((v) => {
    if (v.latitude == null || v.longitude == null) return;
    const k = `${Number(v.latitude).toFixed(4)},${Number(v.longitude).toFixed(4)}`;
    (groups[k] = groups[k] || []).push(v);
  });
  return Object.values(groups).flatMap((g) =>
    g.length === 1
      ? [{ ...g[0], _pos: [Number(g[0].latitude), Number(g[0].longitude)] }]
      : g.map((v, i) => {
          const a = (2 * Math.PI * i) / g.length;
          return { ...v, _pos: [Number(v.latitude) + radius * Math.sin(a), Number(v.longitude) + (radius * Math.cos(a)) / Math.cos((Number(v.latitude) * Math.PI) / 180)] };
        })
  );
};

export const PlacesCountBadge = ({ count }) => (
  <div className="absolute bottom-4 left-1/2 -translate-x-1/2 z-[1000] px-4 py-1.5 rounded-full bg-black/80 text-white text-sm font-semibold pointer-events-none" data-testid="map-places-count">
    {count} lieu{count > 1 ? "x" : ""}
  </div>
);

// Épingle fine type « totem » : petite tête ronde sur une tige, ancrée en bas
export const totemIcon = L.divIcon({
  className: "venue-totem-marker",
  html: `<div style="display:flex;flex-direction:column;align-items:center;filter:drop-shadow(0 2px 3px rgba(0,0,0,.45))">
    <div style="width:14px;height:14px;border-radius:50%;background:linear-gradient(135deg,#a855f7,#ec4899);border:2px solid #fff"></div>
    <div style="width:2px;height:12px;background:#7e22ce;margin-top:-1px"></div>
    <div style="width:6px;height:3px;border-radius:50%;background:rgba(236,72,153,.8)"></div>
  </div>`,
  iconSize: [16, 31],
  iconAnchor: [8, 31],
  popupAnchor: [0, -28],
  tooltipAnchor: [0, -24],
});

// Nom au survol seulement si le lieu est seul dans sa zone à ce niveau de zoom (sinon les noms se chevauchent)
export const useIsAlone = (pos, all, px = 40) => {
  const map = useMap();
  const [zoom, setZoom] = useState(map.getZoom());
  useMapEvents({ zoomend: () => setZoom(map.getZoom()) });
  return useMemo(() => {
    const p = map.project(pos, zoom);
    return !all.some((o) => o._pos !== pos && map.project(o._pos, zoom).distanceTo(p) < px);
  }, [map, pos, all, zoom, px]);
};
