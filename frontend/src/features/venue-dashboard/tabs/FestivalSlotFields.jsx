import { useEffect, useState } from "react";
import axios from "axios";
import { Label } from "../../../components/ui/label";
import { Input } from "../../../components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const NONE = "__none__";

// Build 327 — champs propres aux festivals / associations (n'apparaissent pas pour les bars et restaurants)
export const FestivalSlotFields = ({ planningForm: f, setPlanningForm }) => {
  const [events, setEvents] = useState([]);
  useEffect(() => {
    const token = localStorage.getItem("token");
    axios.get(`${API}/organizer-events/mine`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => setEvents(r.data || [])).catch(() => setEvents([]));
  }, []);
  const ev = events.find((e) => e.id === f.organizer_event_id);
  const set = (patch) => setPlanningForm({ ...f, ...patch });
  return (
    <div className="space-y-4 p-4 rounded-lg border border-primary/30 bg-primary/5" data-testid="festival-slot-fields">
      <div className="space-y-2">
        <Label>Événement concerné</Label>
        <Select value={f.organizer_event_id || NONE} onValueChange={(v) => set({ organizer_event_id: v === NONE ? null : v, stage: null })}>
          <SelectTrigger className="bg-black/20 border-white/10" data-testid="festival-event-select"><SelectValue placeholder="Choisir un événement" /></SelectTrigger>
          <SelectContent className="bg-background border-white/10">
            <SelectItem value={NONE}>Aucun (appel indépendant)</SelectItem>
            {events.map((e) => <SelectItem key={e.id} value={e.id}>{e.name} · {e.city}</SelectItem>)}
          </SelectContent>
        </Select>
        {!events.length && <p className="text-xs text-muted-foreground">Créez d'abord votre événement dans l'onglet « 🎪 » Événements / Éditions & programmation (lieu réel, dates, scènes).</p>}
        {ev && <p className="text-xs text-muted-foreground" data-testid="festival-event-info">📍 {ev.location_name ? `${ev.location_name}, ` : ""}{ev.city} · du {ev.start_date}{ev.end_date ? ` au ${ev.end_date}` : ""}{f.date && (f.date < ev.start_date || (ev.end_date && f.date > ev.end_date)) ? " · ⚠️ la date choisie est hors de la période" : ""}</p>}
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {ev?.stages?.length > 0 && (
          <div className="space-y-2">
            <Label>Scène</Label>
            <Select value={f.stage || NONE} onValueChange={(v) => set({ stage: v === NONE ? null : v })}>
              <SelectTrigger className="bg-black/20 border-white/10" data-testid="festival-stage-select"><SelectValue placeholder="Scène" /></SelectTrigger>
              <SelectContent className="bg-background border-white/10">
                <SelectItem value={NONE}>Non précisée</SelectItem>
                {ev.stages.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
        )}
        <div className="space-y-2">
          <Label>Durée de prestation</Label>
          <Input value={f.performance_duration || ""} maxLength={40} placeholder="Ex : 45 min, 1 h 30" onChange={(e) => set({ performance_duration: e.target.value })} className="bg-black/20 border-white/10" data-testid="festival-duration-input" />
        </div>
        <div className="space-y-2">
          <Label>Date limite de candidature</Label>
          <Input type="date" value={f.application_deadline || ""} max={f.date || undefined} onChange={(e) => set({ application_deadline: e.target.value })} className="bg-black/20 border-white/10" data-testid="festival-deadline-input" />
        </div>
      </div>
    </div>
  );
};
