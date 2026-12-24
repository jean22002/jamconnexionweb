import { useCallback, useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { CalendarDays, MapPin, Plus, Eye, EyeOff, Pencil, Trash2, ListMusic, Loader2 } from "lucide-react";
import { Button } from "../../../components/ui/button";
import { Input } from "../../../components/ui/input";
import { Label } from "../../../components/ui/label";
import { Textarea } from "../../../components/ui/textarea";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../../../components/ui/dialog";
import { CityAutocomplete } from "../../../components/CityAutocomplete";
import { organizerLabels } from "../../../data/organizers";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const EMPTY = { name: "", start_date: "", end_date: "", location_name: "", address: "", city: "", postal_code: "", department: "", region: "", description: "", stagesText: "", stylesText: "" };
const frDate = (d) => (d ? new Date(`${d}T12:00:00`).toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" }) : "");
const errMsg = (e) => {
  const d = e?.response?.data?.detail;
  return Array.isArray(d) ? d.map((x) => x.msg?.replace("Value error, ", "")).join(" · ") : d || "Une erreur est survenue";
};
const splitList = (t) => (t || "").split(",").map((x) => x.trim()).filter(Boolean);

const EventForm = ({ initial, labels, onCancel, onSaved, headers }) => {
  const [f, setF] = useState(initial ? { ...EMPTY, ...initial, stagesText: (initial.stages || []).join(", "), stylesText: (initial.music_styles || []).join(", ") } : EMPTY);
  const [saving, setSaving] = useState(false);
  const set = (p) => setF((x) => ({ ...x, ...p }));
  const save = async () => {
    if (!f.name.trim() || !f.start_date || !f.city) return toast.error("Nom, date de début et ville du lieu réel sont obligatoires");
    setSaving(true);
    const body = { ...f, stages: splitList(f.stagesText), music_styles: splitList(f.stylesText), end_date: f.end_date || null };
    delete body.stagesText; delete body.stylesText; delete body.id; delete body.program_published; delete body.published_at; delete body.venue_id;
    try {
      const r = initial?.id ? await axios.put(`${API}/organizer-events/${initial.id}`, body, headers) : await axios.post(`${API}/organizer-events`, body, headers);
      toast.success(initial?.id ? "Événement mis à jour" : "Événement créé");
      onSaved(r.data);
    } catch (e) { toast.error(errMsg(e)); } finally { setSaving(false); }
  };
  return (
    <div className="space-y-4" data-testid="organizer-event-form">
      <div className="space-y-2"><Label>Nom de l'événement *</Label>
        <Input value={f.name} maxLength={120} onChange={(e) => set({ name: e.target.value })} placeholder={labels.word === "festival" ? "Ex : Festival Jazz en Vignes 2027" : "Ex : Fête de la musique"} className="bg-black/20 border-white/10" data-testid="event-name-input" /></div>
      <div className="grid grid-cols-2 gap-3">
        <div className="space-y-2"><Label>Du *</Label><Input type="date" value={f.start_date} onChange={(e) => set({ start_date: e.target.value })} className="bg-black/20 border-white/10" data-testid="event-start-input" /></div>
        <div className="space-y-2"><Label>Au</Label><Input type="date" value={f.end_date || ""} min={f.start_date || undefined} onChange={(e) => set({ end_date: e.target.value })} className="bg-black/20 border-white/10" data-testid="event-end-input" /></div>
      </div>
      <div className="p-3 rounded-lg border border-white/10 bg-black/10 space-y-3">
        <p className="text-sm font-semibold flex items-center gap-2"><MapPin className="w-4 h-4 text-primary" />Lieu réel de l'événement</p>
        <p className="text-xs text-muted-foreground">C'est ce lieu qui sert à la carte, aux recherches par région et aux alertes, jamais l'adresse administrative.</p>
        <Input value={f.location_name || ""} maxLength={120} onChange={(e) => set({ location_name: e.target.value })} placeholder="Nom du lieu (ex : Parc des Expositions)" className="bg-black/20 border-white/10" data-testid="event-location-input" />
        <CityAutocomplete value={f.city} label="Ville *" testId="event-city-input"
          onSelect={(c) => set({ city: c.city, postal_code: c.postalCode, department: c.department, region: c.region, latitude: null, longitude: null })} />
        <Input value={f.address || ""} maxLength={200} onChange={(e) => set({ address: e.target.value })} placeholder="Adresse du lieu (facultatif)" className="bg-black/20 border-white/10" data-testid="event-address-input" />
      </div>
      <div className="space-y-2"><Label>Scènes (séparées par des virgules)</Label>
        <Input value={f.stagesText} onChange={(e) => set({ stagesText: e.target.value })} placeholder="Ex : Grande scène, Scène découverte" className="bg-black/20 border-white/10" data-testid="event-stages-input" /></div>
      <div className="space-y-2"><Label>Styles musicaux recherchés (séparés par des virgules)</Label>
        <Input value={f.stylesText} onChange={(e) => set({ stylesText: e.target.value })} placeholder="Ex : Jazz, Blues, Funk" className="bg-black/20 border-white/10" data-testid="event-styles-input" /></div>
      <div className="space-y-2"><Label>Présentation</Label>
        <Textarea value={f.description || ""} maxLength={3000} onChange={(e) => set({ description: e.target.value })} className="bg-black/20 border-white/10" data-testid="event-description-input" /></div>
      <div className="flex gap-2">
        <Button onClick={save} disabled={saving} className="rounded-full" data-testid="event-save-btn">{saving && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}Enregistrer</Button>
        <Button variant="outline" onClick={onCancel} className="rounded-full" data-testid="event-cancel-btn">Annuler</Button>
      </div>
    </div>
  );
};

const Program = ({ data }) => {
  const { stats, calls, lineup } = data;
  const byDate = lineup.reduce((acc, l) => ({ ...acc, [l.date]: [...(acc[l.date] || []), l] }), {});
  return (
    <div className="space-y-5" data-testid="organizer-program">
      <div className="grid grid-cols-3 gap-2 text-center">
        <div className="p-3 rounded-lg bg-black/20" data-testid="program-open-calls"><p className="text-2xl font-bold">{stats.open_calls}</p><p className="text-xs text-muted-foreground">appels ouverts</p></div>
        <div className="p-3 rounded-lg bg-amber-500/10" data-testid="program-pending"><p className="text-2xl font-bold">{stats.pending}</p><p className="text-xs text-muted-foreground">candidatures en cours de sélection</p></div>
        <div className="p-3 rounded-lg bg-emerald-500/10" data-testid="program-confirmed"><p className="text-2xl font-bold">{stats.confirmed}/{stats.places}</p><p className="text-xs text-muted-foreground">prestations confirmées</p></div>
      </div>
      <div>
        <p className="font-semibold mb-2">Appels à candidatures</p>
        {!calls.length && <p className="text-sm text-muted-foreground">Aucun appel rattaché à cet événement.</p>}
        <div className="space-y-2">
          {calls.map((c) => (
            <div key={c.slot_id} className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-lg border border-white/10" data-testid={`program-call-${c.slot_id}`}>
              <div className="text-sm"><span className="font-medium">{frDate(c.date)}{c.time ? ` · ${c.time}` : ""}</span>{c.stage ? ` · ${c.stage}` : ""}{c.title ? ` · ${c.title}` : ""}</div>
              <div className="flex gap-2 text-xs">
                <span className={`px-2 py-1 rounded-full ${c.is_open ? "bg-sky-500/20 text-sky-200" : "bg-white/10 text-muted-foreground"}`}>{c.is_open ? "Ouvert" : "Fermé"}</span>
                <span className="px-2 py-1 rounded-full bg-amber-500/20 text-amber-200">{c.pending} en attente</span>
                <span className="px-2 py-1 rounded-full bg-emerald-500/20 text-emerald-200">{c.accepted}/{c.places} places</span>
              </div>
            </div>
          ))}
        </div>
        <p className="text-xs text-muted-foreground mt-2">Les candidatures se consultent, s'acceptent ou se refusent dans l'onglet « Candidatures ».</p>
      </div>
      <div>
        <p className="font-semibold mb-2">Programmation confirmée</p>
        {!lineup.length && <p className="text-sm text-muted-foreground">Aucun artiste confirmé pour l'instant.</p>}
        {Object.keys(byDate).sort().map((d) => (
          <div key={d} className="mb-3">
            <p className="text-sm text-primary font-medium mb-1">{frDate(d)}</p>
            {byDate[d].map((l, i) => (
              <p key={i} className="text-sm pl-3 border-l border-primary/40 py-0.5" data-testid="program-lineup-item">{l.time || "Horaire à préciser"}{l.stage ? ` · ${l.stage}` : ""} — <span className="font-medium">{l.artist}</span></p>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
};

export default function OrganizerEventsTab({ token, venueType, onCreateCall }) {
  const labels = organizerLabels(venueType);
  const headers = { headers: { Authorization: `Bearer ${token}` } };
  const [events, setEvents] = useState(null);
  const [editing, setEditing] = useState(null);
  const [program, setProgram] = useState(null);
  const load = useCallback(() => {
    axios.get(`${API}/organizer-events/mine`, { headers: { Authorization: `Bearer ${token}` } }).then((r) => setEvents(r.data)).catch(() => setEvents([]));
  }, [token]);
  useEffect(() => { load(); }, [load]);
  const openProgram = async (ev) => {
    try { setProgram((await axios.get(`${API}/organizer-events/${ev.id}/program`, headers)).data); } catch (e) { toast.error(errMsg(e)); }
  };
  const publish = async (ev, published) => {
    if (published && !window.confirm("Publier la programmation ? Les artistes confirmés apparaîtront dans l'agenda, les alertes locales et le mail du jeudi.")) return;
    try { toast.success((await axios.post(`${API}/organizer-events/${ev.id}/publish`, { published }, headers)).data.message); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  const remove = async (ev) => {
    if (!window.confirm(`Supprimer « ${ev.name} » ? Les appels rattachés restent publiés, sans événement.`)) return;
    try { await axios.delete(`${API}/organizer-events/${ev.id}`, headers); toast.success("Événement supprimé"); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="space-y-6" data-testid="organizer-events-tab">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-heading font-semibold text-2xl">🎪 {labels.events}</h2>
          <p className="text-sm text-muted-foreground">Créez la fiche de chaque événement une seule fois, puis rattachez-y autant d'appels à candidatures que nécessaire (journées, scènes, styles).</p>
        </div>
        <Button onClick={() => setEditing({})} className="rounded-full gap-2" data-testid="event-create-btn"><Plus className="w-4 h-4" />Nouvel événement</Button>
      </div>
      {events === null && <Loader2 className="w-6 h-6 animate-spin text-primary" />}
      {events?.length === 0 && <p className="text-muted-foreground" data-testid="events-empty">Aucun événement pour le moment.</p>}
      <div className="grid gap-4 md:grid-cols-2">
        {(events || []).map((ev) => (
          <div key={ev.id} className="glassmorphism rounded-2xl p-5 space-y-3" data-testid={`event-card-${ev.id}`}>
            <div className="flex items-start justify-between gap-2">
              <h3 className="font-heading font-semibold text-lg">{ev.name}</h3>
              <span className={`text-xs px-2 py-1 rounded-full whitespace-nowrap ${ev.program_published ? "bg-emerald-500/20 text-emerald-200" : "bg-white/10 text-muted-foreground"}`} data-testid={`event-status-${ev.id}`}>
                {ev.program_published ? "Programmation publiée" : "Programmation privée"}
              </span>
            </div>
            <p className="text-sm text-muted-foreground flex items-center gap-2"><CalendarDays className="w-4 h-4" />{frDate(ev.start_date)}{ev.end_date && ev.end_date !== ev.start_date ? ` → ${frDate(ev.end_date)}` : ""}</p>
            <p className="text-sm text-muted-foreground flex items-center gap-2"><MapPin className="w-4 h-4" />{ev.location_name ? `${ev.location_name}, ` : ""}{ev.city}{!ev.latitude && " · position non trouvée"}</p>
            {ev.stages?.length > 0 && <p className="text-xs text-muted-foreground">Scènes : {ev.stages.join(" · ")}</p>}
            <div className="flex flex-wrap gap-2">
              <Button size="sm" className="rounded-full gap-1" onClick={() => onCreateCall(ev)} data-testid={`event-new-call-${ev.id}`}><Plus className="w-3 h-3" />Appel à candidatures</Button>
              <Button size="sm" variant="outline" className="rounded-full gap-1" onClick={() => openProgram(ev)} data-testid={`event-program-${ev.id}`}><ListMusic className="w-3 h-3" />Programmation</Button>
              <Button size="sm" variant="outline" className="rounded-full gap-1" onClick={() => publish(ev, !ev.program_published)} data-testid={`event-publish-${ev.id}`}>
                {ev.program_published ? <><EyeOff className="w-3 h-3" />Masquer</> : <><Eye className="w-3 h-3" />Publier la programmation</>}
              </Button>
              <span className="inline-flex gap-1">
                <Button size="sm" variant="ghost" className="rounded-full" onClick={() => setEditing(ev)} aria-label="Modifier" data-testid={`event-edit-${ev.id}`}><Pencil className="w-3 h-3" /></Button>
                <Button size="sm" variant="ghost" className="rounded-full text-red-400" onClick={() => remove(ev)} aria-label="Supprimer" data-testid={`event-delete-${ev.id}`}><Trash2 className="w-3 h-3" /></Button>
              </span>
            </div>
          </div>
        ))}
      </div>
      <Dialog open={!!editing} onOpenChange={(o) => !o && setEditing(null)}>
        <DialogContent className="glassmorphism border-white/10 max-w-xl max-h-[90vh] overflow-y-auto">
          <DialogHeader><DialogTitle>{editing?.id ? "Modifier l'événement" : "Nouvel événement"}</DialogTitle></DialogHeader>
          {editing && <EventForm initial={editing.id ? editing : null} labels={labels} headers={headers} onCancel={() => setEditing(null)} onSaved={() => { setEditing(null); load(); }} />}
        </DialogContent>
      </Dialog>
      <Dialog open={!!program} onOpenChange={(o) => !o && setProgram(null)}>
        <DialogContent className="glassmorphism border-white/10 max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader><DialogTitle>Programmation — {program?.event?.name}</DialogTitle></DialogHeader>
          {program && <Program data={program} />}
        </DialogContent>
      </Dialog>
    </div>
  );
}
