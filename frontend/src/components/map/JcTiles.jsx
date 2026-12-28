import { useState } from "react";
import { TileLayer } from "react-leaflet";

// Fonds clairs sans clé, sans filtre CSS (l'ancien assombrissement en direct faisait saccader le zoom)
const ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/";
const STYLES = {
  plan: { label: "Plan", url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' },
  minimal: { label: "Minimal", url: `${ESRI}World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}`, labels: `${ESRI}World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}`,
    attribution: "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap", maxZoom: 16 },
};
const KEY = "jc-map-style";

export const useMapStyle = () => {
  const [style, setStyle] = useState(() => (STYLES[localStorage.getItem(KEY)] ? localStorage.getItem(KEY) : "plan"));
  const choose = (s) => { localStorage.setItem(KEY, s); setStyle(s); };
  return [style, choose];
};

export const JcTiles = ({ style }) => {
  const st = STYLES[style];
  const common = { maxNativeZoom: st.maxZoom || 19, maxZoom: 19, keepBuffer: 4, updateWhenZooming: false };
  return (
    <>
      <TileLayer key={style} url={st.url} attribution={st.attribution} {...common} />
      {st.labels && <TileLayer key={`${style}-labels`} url={st.labels} {...common} />}
    </>
  );
};

export const MapStyleToggle = ({ style, onChange, pos = "top-3 right-3" }) => (
  <div className={`absolute ${pos} z-[1000] flex rounded-full bg-white/90 shadow p-0.5 text-xs`} data-testid="map-style-toggle">
    {Object.entries(STYLES).map(([k, v]) => (
      <button key={k} type="button" onClick={() => onChange(k)} data-testid={`map-style-${k}`}
        className={`px-3 py-1 rounded-full font-medium transition-colors ${style === k ? "bg-purple-600 text-white" : "text-gray-700 hover:bg-gray-100"}`}>
        {v.label}
      </button>
    ))}
  </div>
);
