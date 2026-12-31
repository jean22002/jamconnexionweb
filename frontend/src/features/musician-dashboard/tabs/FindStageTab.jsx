import { SPECTACLE_GENRES, DJ_STYLES } from "../../venue-dashboard/tabs/SpecialKindFields";
import { attendanceLabel, paymentLabel } from "../../../utils/catering";
import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import axios from "axios";
import { Bell, BellOff, Calendar, Lock, MapPin, Music, Search, X } from "lucide-react";
import { Button } from "../../../components/ui/button";
import { toast } from "sonner";
import { Label } from "../../../components/ui/label";
import { Switch } from "../../../components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";
import { REGIONS_FRANCE, DEPARTEMENTS_FRANCE } from "../../../data/france-locations";
import { MUSIC_STYLES_LIST } from "../../../data/music-styles";
import { ORGANIZER_CATEGORIES, CATEGORY_BADGE } from "../../../data/organizers";
import { Input } from "../../../components/ui/input";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const authHeader = () => ({ Authorization: `Bearer ${localStorage.getItem("token")}` });
const ALL = "__all__";
const EMPTY = { country: ALL, region: ALL, department: ALL, style: ALL, artist_category: ALL, is_guso: false, plateau_only: false, spectacle_genre: ALL, organizer_category: ALL, date_from: "", date_to: "" };
const SEARCH_ONLY = ["organizer_category", "date_from", "date_to"]; // Build 327 — non enregistrés dans l'alerte
const ORG_OPTIONS = [{ value: "etablissement", label: "🍻 Établissements" }, ...ORGANIZER_CATEGORIES.map((c) => ({ value: c.key, label: `${c.icon} ${c.label}` }))];

const formatDate = (d) => {
  try {
    return new Date(`${d}T00:00:00`).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "long", year: "numeric" });
  } catch {
    return d;
  }
};

function FilterSelect({ label, value, onChange, options, testId, placeholder }) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger className="bg-black/20 border-white/10" data-testid={testId}><SelectValue placeholder={placeholder} /></SelectTrigger>
        <SelectContent className="bg-background border-white/10 max-h-[300px]">
          <SelectItem value={ALL}>{placeholder}</SelectItem>
          {options.map((o) => <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  );
}

function StageCard({ slot, onOpen, onApply, applied }) {
  return (
    <div className="card-venue p-5 flex flex-col gap-3" data-testid={`find-stage-card-${slot.id}`}>
      <div>
        {CATEGORY_BADGE[slot.organizer_category] && (
          <span className="inline-block mb-1 px-2 py-0.5 rounded-full text-xs bg-fuchsia-500/20 text-fuchsia-200" data-testid={`find-stage-org-badge-${slot.id}`}>{CATEGORY_BADGE[slot.organizer_category]}</span>
        )}
        <h3 className="font-heading font-semibold text-lg">{slot.organizer_event_name || slot.venue_name}</h3>
        {slot.organizer_event_name && <p className="text-xs text-muted-foreground">par {slot.venue_name}{slot.organizer_event_start ? ` · ${formatDate(slot.organizer_event_start)}${slot.organizer_event_end && slot.organizer_event_end !== slot.organizer_event_start ? ` → ${formatDate(slot.organizer_event_end)}` : ""}` : ""}</p>}
        <p className="text-sm text-muted-foreground flex items-center gap-1">
          <MapPin className="w-3 h-3" />
          {slot.venue_city}{slot.venue_department && ` (${slot.venue_department})`}
        </p>
        {slot.venue_region && <p className="text-xs text-muted-foreground">{slot.venue_region} · {slot.venue_country}</p>}
      </div>
      <p className="text-sm flex items-center gap-2">
        <Calendar className="w-4 h-4 text-primary" />
        <span className="capitalize">{formatDate(slot.date)}</span>
        {slot.time && <span className="text-muted-foreground">· {slot.time}</span>}
      </p>
      {slot.title && <p className="text-sm font-medium">{slot.title}</p>}
      {(slot.stage || slot.performance_duration || slot.application_deadline || slot.num_bands_needed > 1) && (
        <p className="text-xs text-muted-foreground" data-testid={`find-stage-festival-info-${slot.id}`}>
          {[slot.stage && `🎪 ${slot.stage}`, slot.performance_duration && `⏱ ${slot.performance_duration}`, slot.num_bands_needed > 1 && `👥 ${slot.num_bands_needed} places`,
            slot.application_deadline && `📅 Candidatures jusqu'au ${formatDate(slot.application_deadline)}`].filter(Boolean).join(" · ")}
        </p>
      )}
      <div className="flex flex-wrap gap-1">
        {slot.is_guso && <span className="px-2 py-0.5 rounded-full text-xs bg-purple-500/20 text-purple-300">💼 GUSO</span>}
        {slot.accepts_plateaus && (
          <span className="px-2 py-0.5 rounded-full text-xs bg-amber-500/20 text-amber-400" data-testid={`find-stage-plateau-badge-${slot.id}`}>
            {slot.plateau_only ? `🎸 Plateau uniquement${slot.plateau_bands_count ? ` · ${slot.plateau_bands_count} groupes` : ""}${slot.plateau_style ? ` · ${slot.plateau_style}` : ""}` : "🎸 Plateaux"}
          </span>
        )}
        {(slot.music_styles || []).slice(0, 3).map((s) => <span key={s} className="px-2 py-0.5 bg-primary/20 text-primary text-xs rounded-full">{s}</span>)}
      </div>
      <p className="text-xs text-muted-foreground">
        🎤 {(slot.artist_categories || []).length ? slot.artist_categories.join(", ") : "Toutes catégories"}
        {(slot.spectacle_genres || []).length ? ` · ${slot.spectacle_genres.join(", ")}` : ""}
      </p>
      {paymentLabel(slot) && <p className="text-xs text-muted-foreground">💰 {paymentLabel(slot)}</p>}
      {attendanceLabel(slot) && <p className="text-xs text-muted-foreground">{attendanceLabel(slot)}</p>}
      <div className="flex gap-2 mt-auto">
        {applied ? (
          <span className="flex-1 text-center text-sm py-2 rounded-full bg-green-500/15 text-green-400" data-testid={`find-stage-applied-${slot.id}`}>✓ Candidature envoyée</span>
        ) : (
          <Button className="rounded-full flex-1" onClick={() => onApply(slot.id)} data-testid={`find-stage-apply-${slot.id}`}>Postuler</Button>
        )}
        <Button variant="outline" className="rounded-full" onClick={() => onOpen(slot)} data-testid={`find-stage-open-${slot.id}`}>Voir le lieu</Button>
      </div>
    </div>
  );
}

function StageAlertBar({ filters }) {
  const [alert, setAlert] = useState(null);
  useEffect(() => {
    axios.get(`${API}/musicians/me/stage-alert`, { headers: authHeader() }).then((r) => setAlert(r.data)).catch(() => {});
  }, []);
  const save = async () => {
    const f = {};
    Object.entries(filters).forEach(([k, v]) => {
      if (SEARCH_ONLY.includes(k)) return;
      if (k === "is_guso" || k === "plateau_only") { if (v) f[k] = true; } else if (v !== ALL) f[k] = v;
    });
    try {
      const r = await axios.put(`${API}/musicians/me/stage-alert`, { filters: f }, { headers: authHeader() });
      setAlert(r.data);
      toast.success("Alerte enregistrée : tu seras prévenu des nouvelles scènes");
    } catch {
      toast.error("Impossible d'enregistrer l'alerte");
    }
  };
  const remove = async () => {
    await axios.delete(`${API}/musicians/me/stage-alert`, { headers: authHeader() }).catch(() => {});
    setAlert({ active: false });
    toast.success("Alerte supprimée");
  };
  const summary = alert?.active ? Object.values(alert.filters || {}).filter((v) => v !== true).join(" · ") || "Toutes les scènes" : null;
  return (
    <div className="flex flex-wrap items-center gap-3 p-3 rounded-lg bg-primary/10 border border-primary/20" data-testid="stage-alert-bar">
      <Bell className="w-4 h-4 text-primary" />
      <span className="text-sm flex-1" data-testid="stage-alert-status">
        {alert?.active ? <>Alerte active : <strong>{summary}</strong>{alert.filters?.is_guso && " · GUSO"}</> : "Sois prévenu dès qu'une scène correspond à ces filtres"}
      </span>
      <Button size="sm" className="rounded-full gap-2" onClick={save} data-testid="stage-alert-save">
        <Bell className="w-4 h-4" /> {alert?.active ? "Remplacer par ces filtres" : "Créer une alerte"}
      </Button>
      {alert?.active && (
        <Button size="sm" variant="outline" className="rounded-full gap-2" onClick={remove} data-testid="stage-alert-delete">
          <BellOff className="w-4 h-4" /> Supprimer
        </Button>
      )}
    </div>
  );
}

function ProLock() {
  const navigate = useNavigate();
  return (
    <div className="glassmorphism rounded-2xl p-10 text-center" data-testid="find-stage-locked">
      <Lock className="w-12 h-12 mx-auto mb-4 text-primary" />
      <h2 className="font-heading font-semibold text-xl mb-2">🔎 Trouver une scène</h2>
      <p className="text-muted-foreground mb-6">Accédez à tous les appels à candidatures des établissements avec les filtres avancés grâce à l'offre PRO.</p>
      <Button className="rounded-full" onClick={() => navigate("/tarifs")} data-testid="find-stage-go-pricing">Voir les tarifs PRO</Button>
    </div>
  );
}

export default function FindStageTab({ onApply, appliedSlotIds = [] }) {
  const navigate = useNavigate();
  const location = useLocation();
  const [filters, setFilters] = useState(EMPTY);
  const [categories, setCategories] = useState([]);
  const [slots, setSlots] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [locked, setLocked] = useState(false);
  const reqId = useRef(0);

  useEffect(() => {
    axios.get(`${API}/meta/artist-categories`).then((r) => setCategories(r.data?.categories || [])).catch(() => {});
    // Build 307 — filtres pré-remplis selon le type d'artiste du profil (modifiables)
    axios.get(`${API}/musicians/me`, { headers: authHeader() }).then(({ data }) => {
      if (!data?.artist_type || data.artist_type === "Musicien") return;
      const g = data.spectacle_genres || [];
      setFilters((f) => ({
        ...f,
        artist_category: data.artist_type,
        ...(data.artist_type === "Artiste spectacle" && g.length === 1 ? { spectacle_genre: g[0] } : {}),
      }));
    }).catch(() => {});
  }, []);

  const search = () => {
    const params = {};
    Object.entries(filters).forEach(([k, v]) => {
      if (k === "is_guso" || k === "plateau_only") { if (v) params[k] = true; } else if (v !== ALL && v !== "") params[k] = v;
    });
    setLoading(true);
    setSearched(true);
    const req = ++reqId.current; // seule la dernière recherche compte (évite qu'une réponse lente écrase la bonne)
    axios.get(`${API}/planning/find-stage`, { headers: authHeader(), params })
      .then((r) => { if (req === reqId.current) { setSlots(r.data || []); setLocked(false); } })
      .catch((e) => { if (req !== reqId.current) return; if (e.response?.status === 403) setLocked(true); setSlots([]); })
      .finally(() => { if (req === reqId.current) setLoading(false); });
  };

  // Les dates relancent la recherche aussitôt (plus besoin de recliquer sur « Rechercher »)
  useEffect(() => {
    if (searched && !locked) search();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters.date_from, filters.date_to]);

  useEffect(() => {
    axios.get(`${API}/planning/find-stage`, { headers: authHeader(), params: { country: "__none__" } })
      .catch((e) => { if (e.response?.status === 403) setLocked(true); });
  }, []);

  useEffect(() => {
    const id = new URLSearchParams(location.search).get("apply");
    if (!id || locked) return;
    navigate(`${location.pathname}?tab=find-stage`, { replace: true });
    if (appliedSlotIds.includes(id)) toast.info("Tu as déjà postulé à cette scène");
    else onApply(id);
  }, [locked, location.search]); // eslint-disable-line react-hooks/exhaustive-deps

  if (locked) return <ProLock />;

  const set = (k) => (v) => setFilters((f) => ({
    ...f, [k]: v,
    ...(k === "region" ? { department: ALL } : {}),
    ...(k === "artist_category" && v !== "Artiste spectacle" ? { spectacle_genre: ALL } : {}),
    ...(k === "artist_category" && (v === "DJ") !== (f.artist_category === "DJ") ? { style: ALL } : {}),
  }));
  const depts = DEPARTEMENTS_FRANCE.filter((d) => filters.region === ALL || d.region === filters.region);

  return (
    <div className="space-y-6" data-testid="find-stage-tab">
      <div className="glassmorphism rounded-2xl p-6">
        <h2 className="font-heading font-semibold text-xl mb-1 flex items-center gap-2"><Search className="w-5 h-5" /> Trouver une scène</h2>
        <p className="text-sm text-muted-foreground mb-4">Tous les appels à candidatures ouverts des établissements, festivals, associations et organisateurs d'événements.</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
          <FilterSelect label="Pays" value={filters.country} onChange={set("country")} options={[{ value: "France", label: "France" }]} testId="find-stage-country" placeholder="Tous les pays" />
          <FilterSelect label="Région" value={filters.region} onChange={set("region")} options={REGIONS_FRANCE.map((r) => ({ value: r, label: r }))} testId="find-stage-region" placeholder="Toutes les régions" />
          <FilterSelect label="Département" value={filters.department} onChange={set("department")} options={depts.map((d) => ({ value: d.code, label: `${d.code} - ${d.nom}` }))} testId="find-stage-department" placeholder="Tous les départements" />
          <FilterSelect
            label={filters.artist_category === "DJ" ? "Style du DJ" : "Style musical"}
            value={filters.style}
            onChange={set("style")}
            options={(filters.artist_category === "DJ" ? DJ_STYLES : MUSIC_STYLES_LIST).map((s) => ({ value: s, label: s }))}
            testId="find-stage-style"
            placeholder="Tous les styles"
          />
          <FilterSelect label="Type d'artiste" value={filters.artist_category} onChange={set("artist_category")} options={categories.map((c) => ({ value: c, label: c }))} testId="find-stage-category" placeholder="Tous les types" />
          {filters.artist_category === "Artiste spectacle" && (
            <FilterSelect label="Genre de spectacle" value={filters.spectacle_genre} onChange={set("spectacle_genre")} options={SPECTACLE_GENRES.map((g) => ({ value: g, label: g }))} testId="find-stage-spectacle-genre" placeholder="Tous les genres" />
          )}
          <FilterSelect label="Organisateur" value={filters.organizer_category} onChange={set("organizer_category")} options={ORG_OPTIONS} testId="find-stage-organizer" placeholder="Tous les organisateurs" />
          <div className="space-y-2">
            <Label>Dates de prestation</Label>
            <div className="flex flex-col sm:flex-row gap-2">
              <Input type="date" value={filters.date_from} onChange={(e) => { const v = e.target.value; set("date_from")(v); if (v && filters.date_to && filters.date_to < v) set("date_to")(v); }} className="bg-black/20 border-white/10" data-testid="find-stage-date-from" aria-label="À partir du" />
              <Input type="date" value={filters.date_to} min={filters.date_from || undefined} onChange={(e) => set("date_to")(e.target.value)} className="bg-black/20 border-white/10" data-testid="find-stage-date-to" aria-label="Jusqu'au" />
            </div>
          </div>
          <div className="flex items-end">
            <div className="flex items-center gap-2 p-3 bg-black/10 rounded-lg border border-white/10">
              <Switch checked={filters.is_guso} onCheckedChange={set("is_guso")} data-testid="find-stage-guso" />
              <Label className="text-sm">GUSO uniquement</Label>
            </div>
            <div className="flex items-center gap-2 p-3 ml-2 bg-amber-500/5 rounded-lg border border-amber-500/30">
              <Switch checked={filters.plateau_only} onCheckedChange={set("plateau_only")} data-testid="find-stage-plateau-only" />
              <Label className="text-sm">🎸 Plateau uniquement</Label>
            </div>
          </div>
          <div className="md:col-span-3 flex flex-wrap gap-3">
            <Button className="rounded-full gap-2" onClick={search} disabled={loading} data-testid="find-stage-search"><Search className="w-4 h-4" /> Rechercher</Button>
            <Button variant="outline" className="rounded-full gap-2" onClick={() => setFilters(EMPTY)} data-testid="find-stage-reset"><X className="w-4 h-4" /> Réinitialiser</Button>
          </div>
        </div>
        <StageAlertBar filters={filters} />
      </div>
      {!searched ? (
        <div className="text-center py-12 text-muted-foreground" data-testid="find-stage-idle"><Search className="w-12 h-12 mx-auto mb-4 opacity-50" /><p>Choisis tes filtres puis appuie sur « Rechercher »</p></div>
      ) : loading ? (
        <div className="text-center py-12"><Music className="w-12 h-12 mx-auto mb-4 opacity-50 text-primary animate-pulse" /><p className="text-muted-foreground">Recherche des scènes...</p></div>
      ) : slots.length === 0 ? (
        <div className="text-center py-12 text-muted-foreground" data-testid="find-stage-empty"><Music className="w-12 h-12 mx-auto mb-4 opacity-50" /><p>Aucun appel à candidatures ne correspond</p></div>
      ) : (
        <>
          <p className="text-sm text-muted-foreground" data-testid="find-stage-count">{slots.length} scène{slots.length > 1 ? "s" : ""} trouvée{slots.length > 1 ? "s" : ""}</p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {slots.map((s) => <StageCard key={s.id} slot={s} applied={appliedSlotIds.includes(s.id)} onApply={onApply} onOpen={(sl) => navigate(`/venue/${sl.venue_id}`)} />)}
          </div>
        </>
      )}
    </div>
  );
}
