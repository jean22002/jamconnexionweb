import { useEffect, useRef, useState } from "react";
import { MUSIC_STYLES_LIST } from "../../data/music-styles";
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

export const VenueTextSearch = ({ value, onChange, resultCount, results = [], testId = "map-venue-search" }) => {
  const [focus, setFocus] = useState(false);
  return (
  <div>
    <div className="relative" onFocus={() => setFocus(true)} onBlur={() => setFocus(false)}>
      <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
      <input value={value} onChange={(e) => onChange(e.target.value)} placeholder="Rechercher un établissement (nom, ville, style)…" data-testid={testId}
        className="w-full h-10 pl-9 pr-9 rounded-md bg-black/20 border border-white/10 text-sm" />
      {value && <ClearBtn onClick={() => onChange("")} testId={`${testId}-clear`} label="Effacer la recherche" />}
      {focus && value.trim().length >= 2 && <SuggestList items={results.slice(0, 6)} testId={`${testId}-suggestions`}
        onPick={(v) => window.location.assign(`/venue/${v.id}`)}
        render={(v) => <>{v.profile_image ? <img src={v.profile_image} alt="" className="w-7 h-7 rounded-md object-cover flex-shrink-0" /> : <Music className="w-4 h-4 text-primary flex-shrink-0" />}
          <span className="min-w-0 flex-1"><span className="block font-medium truncate">{v.name}</span><span className="block text-xs text-muted-foreground truncate">{[v.city, v.postal_code].filter(Boolean).join(" ")}{v.distance_km != null ? ` · ${fmtKm(v.distance_km)}` : ""}</span></span>
          <span className="text-xs text-secondary">Voir →</span></>} />}
    </div>
    {value.trim() && (
      <p className={`mt-1.5 text-xs ${resultCount ? "text-secondary" : "text-destructive"}`} data-testid={`${testId}-result`}>
        {resultCount ? `${resultCount} établissement${resultCount > 1 ? "s" : ""} trouvé${resultCount > 1 ? "s" : ""} — affiché${resultCount > 1 ? "s" : ""} sur la carte` : "Aucun établissement trouvé"}
      </p>
    )}
  </div>
  );
};

// Recherche de ville avec bouton × pour annuler (retour au GPS ou à la vue France)
export const CitySearch = ({ value, onChange, onSearch, onClear, onPick, active, activeName, homeCity, homePostal, loading, testId = "search-city" }) => {
  const [focus, setFocus] = useState(false);
  const [sugg, setSugg] = useCitySuggestions(value, focus && !!onPick);
  const pick = (c) => { rememberCity(c); onPick(c); };
  return (
  <div>
  <div className="flex gap-2">
    <div className="relative flex-1" onFocus={() => setFocus(true)} onBlur={() => setFocus(false)}>
      <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
      <input value={value} onChange={(e) => onChange(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") onSearch(); }}
        placeholder="Rechercher une ville…" disabled={loading} data-testid={testId}
        className="w-full h-10 pl-9 pr-9 rounded-md bg-black/20 border border-white/10 text-sm" />
      {(value || active) && <ClearBtn onClick={() => { setSugg([]); onClear(); }} testId={`${testId}-clear`} label="Annuler la ville" />}
      {focus && <SuggestList items={sugg} testId={`${testId}-suggestions`} onPick={(c) => { setSugg([]); setFocus(false); pick(c); }}
        render={(c) => <><MapPin className="w-3.5 h-3.5 text-primary flex-shrink-0" /><span className="font-medium">{c.name}</span><span className="text-xs text-muted-foreground">{c.postal}{c.dept ? ` · ${c.dept}` : ""}</span></>} />}
    </div>
    <button type="button" onClick={onSearch} disabled={!value.trim() || loading} data-testid={`${testId}-btn`} aria-label="Rechercher la ville"
      className="h-10 px-4 rounded-md border border-white/20 disabled:opacity-40 hover:bg-white/10">
      {loading ? <span className="inline-block w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" /> : <Search className="w-4 h-4" />}
    </button>
  </div>
  {onPick && <RecentCities current={active ? activeName : null} onPick={pick} homeCity={homeCity} homePostal={homePostal} testId={`${testId}-recent`} />}
  </div>
  );
};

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

export const StyleFilterChips = ({ styles, selected, onChange }) => {
  const [open, setOpen] = useState(false);
  const list = open ? [...styles.main, ...styles.rest] : [...styles.main, ...styles.rest.filter((x) => selected.includes(x))];
  return (
  <div className="flex flex-wrap items-center gap-2" data-testid="map-style-filters">
    <span className="text-sm text-muted-foreground">🎵 Styles :</span>
    <button type="button" onClick={() => onChange([])} className={`px-3 py-1 rounded-full text-xs border ${selected.length ? "border-white/15" : "bg-primary text-white border-primary"}`} data-testid="map-style-all">Tous</button>
    {list.map((s) => (
      <button key={s} type="button" onClick={() => onChange(selected.includes(s) ? selected.filter((x) => x !== s) : [...selected, s])} data-testid={`map-style-${s}`}
        className={`px-3 py-1 rounded-full text-xs border transition-colors ${selected.includes(s) ? "bg-primary border-primary text-white" : "border-white/15 text-muted-foreground"}`}>{s}</button>
    ))}
    <MoreStylesBtn open={open} count={styles.rest.length} onToggle={() => setOpen(!open)} />
  </div>
  );
};

const norm = (st) => { const t = (st || "").trim(); return t.charAt(0).toUpperCase() + t.slice(1).toLowerCase(); };
export const normStyle = norm;
const POPULAR = ["Rock", "Pop rock", "Chanson française", "Blues", "Jazz", "Funk", "Reggae", "Métal", "Rap", "DJ set", "Salsa", "Country"];

// Tous les styles du site (liste du profil) ; ceux des lieux + les plus courants d'abord, le reste derrière « Voir tous les styles »
export const useStableStyles = (venues) => {
  const seen = useRef(new Set());
  (venues || []).forEach((v) => (v.music_styles || []).forEach((st) => norm(st) && seen.current.add(norm(st))));
  const main = new Set([...seen.current, ...POPULAR.map(norm)]);
  const sort = (arr) => [...arr].sort((a, b) => a.localeCompare(b, "fr"));
  const rest = MUSIC_STYLES_LIST.map(norm).filter((st) => !main.has(st));
  return { main: sort(main), rest: sort(new Set(rest)) };
};

export const useStyleExpand = () => useState(false);

export const MoreStylesBtn = ({ open, count, onToggle, testId = "map-styles-more" }) => count ? (
  <button type="button" onClick={onToggle} data-testid={testId} className="px-3 py-1 rounded-full text-xs text-secondary hover:underline">
    {open ? "Moins de styles" : `Voir tous les styles (+${count})`}
  </button>
) : null;

const fold = (x) => (x || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

// Suggestions de villes au fil de la frappe (API officielle geo.api.gouv.fr, sans clé)
export const useCitySuggestions = (q, enabled) => {
  const [list, setList] = useState([]);
  useEffect(() => {
    const term = (q || "").trim();
    if (!enabled || term.length < 2) { setList([]); return; }
    const ctl = new AbortController();
    const t = setTimeout(() => {
      fetch(`https://geo.api.gouv.fr/communes?nom=${encodeURIComponent(term)}&fields=nom,centre,codesPostaux,departement,population&boost=population&limit=20`, { signal: ctl.signal, credentials: "omit" })
        .then((r) => (r.ok ? r.json() : []))
        .then((d) => setList((d || []).filter((c) => c.centre)
          // les villes qui commencent par le texte tapé d'abord, puis les plus peuplées
          .sort((a, b) => (fold(b.nom).startsWith(fold(term)) - fold(a.nom).startsWith(fold(term))) || ((b.population || 0) - (a.population || 0)))
          .slice(0, 6).map((c) => ({
          name: c.nom, postal: c.codesPostaux?.[0] || "", dept: c.departement?.nom || "",
          latitude: c.centre.coordinates[1], longitude: c.centre.coordinates[0],
        }))))
        .catch(() => {});
    }, 250);
    return () => { clearTimeout(t); ctl.abort(); };
  }, [q, enabled]);
  return [list, setList];
};

export const SuggestList = ({ items, testId, render, onPick }) => items.length ? (
  <ul className="absolute left-0 right-0 top-full mt-1 z-[1100] rounded-xl border border-white/10 bg-[#14121c] shadow-2xl overflow-hidden" data-testid={testId}>
    {items.map((it, i) => (
      <li key={it.id || `${it.name}-${it.postal}-${i}`}>
        <button type="button" onMouseDown={(e) => { e.preventDefault(); onPick(it); }} data-testid={`${testId}-item-${i}`}
          className="w-full text-left px-3 py-2 text-sm hover:bg-white/10 flex items-center gap-2">{render(it)}</button>
      </li>
    ))}
  </ul>
) : null;

// Styles cochés mémorisés sur l'appareil
export const useSavedStyles = (key) => {
  const [val, setVal] = useState(() => { try { return JSON.parse(localStorage.getItem(key)) || []; } catch { return []; } });
  useEffect(() => { localStorage.setItem(key, JSON.stringify(val)); }, [key, val]);
  return [val, setVal];
};

// 3 dernières villes recherchées
const RECENT_KEY = "jc-recent-cities";
const readRecent = () => { try { return JSON.parse(localStorage.getItem(RECENT_KEY)) || []; } catch { return []; } };
export const rememberCity = (c) => {
  if (!c?.name || c.latitude == null) return;
  const item = { name: c.name, postal: c.postal || "", latitude: c.latitude, longitude: c.longitude };
  const list = [item, ...readRecent().filter((x) => x.name.toLowerCase() !== item.name.toLowerCase())].slice(0, 3);
  localStorage.setItem(RECENT_KEY, JSON.stringify(list));
  localStorage.setItem(LAST_KEY, JSON.stringify(item));
  window.dispatchEvent(new Event("jc-recent-cities"));
};
// Dernière ville consultée : la carte rouvre dessus ; oubliée quand on annule la ville ou qu'on recentre sur soi
const LAST_KEY = "jc-last-city";
export const getLastCity = () => { try { return JSON.parse(localStorage.getItem(LAST_KEY)); } catch { return null; } };
export const forgetLastCity = () => localStorage.removeItem(LAST_KEY);
const useRecentCities = () => {
  const [list, setList] = useState(readRecent);
  useEffect(() => {
    const on = () => setList(readRecent());
    window.addEventListener("jc-recent-cities", on);
    return () => window.removeEventListener("jc-recent-cities", on);
  }, []);
  return list;
};

// Ville du profil : coordonnées via geo.api.gouv.fr (code postal si connu)
const geocodeHome = async (city, postal) => {
  const qs = new URLSearchParams({ nom: city, fields: "nom,centre,codesPostaux,population", boost: "population", limit: "10" });
  if (postal) qs.set("codePostal", postal);
  const r = await fetch(`https://geo.api.gouv.fr/communes?${qs}`, { credentials: "omit" });
  const d = (r.ok ? await r.json() : []).filter((c) => c.centre);
  const c = d.find((x) => fold(x.nom) === fold(city)) || d[0];
  return c ? { name: c.nom, postal: postal || c.codesPostaux?.[0] || "", latitude: c.centre.coordinates[1], longitude: c.centre.coordinates[0] } : null;
};

export const RecentCities = ({ current, onPick, homeCity, homePostal, testId = "recent-cities" }) => {
  const [busy, setBusy] = useState(false);
  const isHome = (n) => homeCity && fold(n) === fold(homeCity);
  const list = useRecentCities().filter((c) => c.name !== current && !isHome(c.name));
  const showHome = homeCity && !(current && isHome(current));
  const goHome = async () => {
    setBusy(true);
    try { const c = await geocodeHome(homeCity.trim(), homePostal); if (c) onPick(c); } finally { setBusy(false); }
  };
  return list.length || showHome ? (
    <div className="flex flex-wrap items-center gap-2 mt-2" data-testid={testId}>
      <span className="text-xs text-muted-foreground">Récentes :</span>
      {showHome && (
        <button type="button" onClick={goHome} disabled={busy} data-testid={`${testId}-home`}
          className="px-3 py-1 rounded-full text-xs border border-primary/50 text-white hover:border-primary transition-colors disabled:opacity-50">
          🏠 Ma ville · {homeCity}
        </button>
      )}
      {list.map((c, i) => (
        <button key={c.name} type="button" onClick={() => onPick(c)} data-testid={`${testId}-${i}`}
          className="px-3 py-1 rounded-full text-xs border border-white/15 hover:border-primary hover:text-white text-muted-foreground transition-colors">
          🕘 {c.name}
        </button>
      ))}
    </div>
  ) : null;
};

// Remet d'un coup les filtres de la carte par défaut (affiché seulement si un filtre est actif)
export const ResetFiltersBtn = ({ active, onReset, testId = "map-reset-filters" }) => active ? (
  <div className="flex justify-end -mt-3 mb-6">
    <button type="button" onClick={onReset} data-testid={testId}
      className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full text-xs border border-white/20 text-muted-foreground hover:text-white hover:bg-white/10 transition-colors">
      <X className="w-3.5 h-3.5" /> Réinitialiser les filtres
    </button>
  </div>
) : null;
