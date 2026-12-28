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
