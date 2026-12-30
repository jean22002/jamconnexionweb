import { useEffect, useRef } from "react";
import { useMap, useMapEvents } from "react-leaflet";
import L from "leaflet";
import { Music, X, Search, ChevronDown, ChevronUp, MapPin } from "lucide-react";

// Carte interactive — mêmes règles que l'app mobile (spec Mobile → Web)
export const FRANCE_CENTER = [46.603354, 1.888334];

export const haversineKm = (a, b) => {
  const R = 6371, r = Math.PI / 180;
  const dLat = (b.latitude - a.latitude) * r, dLon = (b.longitude - a.longitude) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.latitude * r) * Math.cos(b.latitude * r) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
};

export const fmtKm = (km) => `${Number(km).toFixed(1).replace(".", ",")} km`;

const hasCoords = (v) => Number.isFinite(Number(v.latitude)) && Number.isFinite(Number(v.longitude)) && v.latitude !== null && v.longitude !== null;

// Filtres cumulés : texte (nom, ville, style) + rayon autour du point de référence ; distance ajoutée, tri par distance
export const filterVenues = (venues, { query = "", refPoint = null, radiusKm = 50 } = {}) => {
  const q = query.trim().toLowerCase();
  let list = (venues || []).filter(hasCoords);
  if (q) list = list.filter((v) => [v.name, v.city, ...(v.music_styles || [])].some((x) => (x || "").toLowerCase().includes(q)));
  if (!refPoint) return list;
  // Recherche par nom : on trouve l'établissement même hors du rayon
  return list
    .map((v) => ({ ...v, distance_km: haversineKm(refPoint, { latitude: Number(v.latitude), longitude: Number(v.longitude) }) }))
    .filter((v) => q || v.distance_km <= radiusKm)
    .sort((a, b) => a.distance_km - b.distance_km);
};

// Sans point de référence : cadrage sur tous les établissements
export const FitAll = ({ venues, enabled }) => {
  const map = useMap();
  const key = enabled ? venues.length : -1;
  useEffect(() => {
    if (!enabled) return;
    if (!venues.length) { map.setView(FRANCE_CENTER, 6); return; }
    map.fitBounds(L.latLngBounds(venues.map((v) => [Number(v.latitude), Number(v.longitude)])), { padding: [40, 40], maxZoom: 12 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, map]);
  return null;
};

// Toucher la carte hors d'un repère ferme la carte du bas
export const ClickCloser = ({ onClose }) => {
  useMapEvents({ click: onClose });
  return null;
};

// Toucher un repère : zoom sur l'établissement
export const MapRef = ({ mapRef }) => { mapRef.current = useMap(); return null; };
export const zoomToVenue = (mapRef, pos) => mapRef.current && mapRef.current.setView(pos, Math.max(mapRef.current.getZoom(), 14), { animate: true });

export const VenueBottomCard = ({ venue, onClose }) => (
  <div className="absolute bottom-3 left-3 right-3 z-[1001] flex items-center gap-3 p-3 rounded-2xl bg-background/95 border border-white/10 shadow-xl backdrop-blur" data-testid="map-venue-card">
    {venue.profile_image ? <img src={venue.profile_image} alt={venue.name} className="w-12 h-12 rounded-xl object-cover flex-shrink-0" />
      : <div className="w-12 h-12 rounded-xl bg-primary/20 flex items-center justify-center flex-shrink-0"><Music className="w-5 h-5 text-primary" /></div>}
    <div className="min-w-0 flex-1">
      <p className="font-semibold truncate" data-testid="map-venue-card-name">{venue.name}</p>
      <p className="text-xs text-muted-foreground truncate">📍 {[venue.city, venue.postal_code].filter(Boolean).join(" ")}{venue.distance_km != null ? ` · ${fmtKm(venue.distance_km)}` : ""}</p>
      {venue.music_styles?.length > 0 && <div className="flex gap-1 mt-1">{venue.music_styles.slice(0, 2).map((s) => <span key={s} className="text-[10px] px-2 py-0.5 rounded-full bg-primary/20 text-primary">{s}</span>)}</div>}
    </div>
    <a href={`/venue/${venue.id}`} onClick={(e) => { e.stopPropagation(); e.preventDefault(); window.location.assign(`/venue/${venue.id}`); }} className="px-3 py-1.5 rounded-full bg-primary text-white text-sm font-semibold" data-testid="map-venue-card-open">Voir</a>
    <button type="button" onClick={onClose} className="p-1 rounded-full hover:bg-white/10" aria-label="Fermer" data-testid="map-venue-card-close"><X className="w-4 h-4" /></button>
  </div>
);

const ClearBtn = ({ onClick, testId, label }) => (
  <button type="button" onClick={onClick} aria-label={label} data-testid={testId}
    className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded-full text-muted-foreground hover:text-white hover:bg-white/10"><X className="w-4 h-4" /></button>
);

export const VenueTextSearch = ({ value, onChange, resultCount, testId = "map-venue-search" }) => (
  <div>
    <div className="relative">
      <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
      <input value={value} onChange={(e) => onChange(e.target.value)} placeholder="Rechercher un établissement (nom, ville, style)…" data-testid={testId}
        className="w-full h-10 pl-9 pr-9 rounded-md bg-black/20 border border-white/10 text-sm" />
      {value && <ClearBtn onClick={() => onChange("")} testId={`${testId}-clear`} label="Effacer la recherche" />}
    </div>
    {value.trim() && (
      <p className={`mt-1.5 text-xs ${resultCount ? "text-secondary" : "text-destructive"}`} data-testid={`${testId}-result`}>
        {resultCount ? `${resultCount} établissement${resultCount > 1 ? "s" : ""} trouvé${resultCount > 1 ? "s" : ""} — affiché${resultCount > 1 ? "s" : ""} sur la carte` : "Aucun établissement trouvé"}
      </p>
    )}
  </div>
);

// Recherche de ville avec bouton × pour annuler (retour au GPS ou à la vue France)
export const CitySearch = ({ value, onChange, onSearch, onClear, active, loading, testId = "search-city" }) => (
  <div className="flex gap-2">
    <div className="relative flex-1">
      <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
      <input value={value} onChange={(e) => onChange(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") onSearch(); }}
        placeholder="Rechercher une ville…" disabled={loading} data-testid={testId}
        className="w-full h-10 pl-9 pr-9 rounded-md bg-black/20 border border-white/10 text-sm" />
      {(value || active) && <ClearBtn onClick={onClear} testId={`${testId}-clear`} label="Annuler la ville" />}
    </div>
    <button type="button" onClick={onSearch} disabled={!value.trim() || loading} data-testid={`${testId}-btn`} aria-label="Rechercher la ville"
      className="h-10 px-4 rounded-md border border-white/20 disabled:opacity-40 hover:bg-white/10">
      {loading ? <span className="inline-block w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" /> : <Search className="w-4 h-4" />}
    </button>
  </div>
);

export const CityNotFound = ({ show }) => show ? <p className="mt-2 text-sm text-destructive" data-testid="map-city-not-found">Ville non trouvée. Essayez un autre nom.</p> : null;

export const MapCollapseHeader = ({ title, count, open, onToggle }) => (
  <button type="button" onClick={onToggle} className="w-full glassmorphism rounded-xl p-4 mb-6 flex items-center justify-between" data-testid="map-collapse-toggle" aria-expanded={open}>
    <span className="flex items-center gap-3">
      <span className="w-10 h-10 rounded-full bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center"><MapPin className="w-5 h-5 text-white" /></span>
      <span className="text-left"><span className="block font-heading font-semibold text-lg">{title}</span>
        <span className="block text-xs text-muted-foreground" data-testid="map-header-count">{count} lieu{count > 1 ? "x" : ""}</span></span>
    </span>
    {open ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
  </button>
);

export const StyleFilterChips = ({ styles, selected, onChange }) => styles.length ? (
  <div className="flex flex-wrap items-center gap-2" data-testid="map-style-filters">
    <span className="text-sm text-muted-foreground">🎵 Styles :</span>
    <button type="button" onClick={() => onChange([])} className={`px-3 py-1 rounded-full text-xs border ${selected.length ? "border-white/15" : "bg-primary text-white border-primary"}`} data-testid="map-style-all">Tous</button>
    {styles.map((s) => (
      <button key={s} type="button" onClick={() => onChange(selected.includes(s) ? selected.filter((x) => x !== s) : [...selected, s])} data-testid={`map-style-${s}`}
        className={`px-3 py-1 rounded-full text-xs border transition-colors ${selected.includes(s) ? "bg-primary border-primary text-white" : "border-white/15 text-muted-foreground"}`}>{s}</button>
    ))}
  </div>
) : null;

// Liste de styles stable : ne rétrécit jamais et reste triée, pour que les boutons ne bougent pas
export const useStableStyles = (venues) => {
  const seen = useRef(new Set());
  (venues || []).forEach((v) => (v.music_styles || []).forEach((st) => {
    const n = st.trim().charAt(0).toUpperCase() + st.trim().slice(1).toLowerCase();
    if (n) seen.current.add(n);
  }));
  return [...seen.current].sort((a, b) => a.localeCompare(b, "fr"));
};
