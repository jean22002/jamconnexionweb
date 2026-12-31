import { useState, useEffect } from "react";
import axios from "axios";
import { Label } from "../../../components/ui/label";
import { Input } from "../../../components/ui/input";
import { Mic, X } from "lucide-react";
import { RemunerationFields } from "./RemunerationFields";

export const HOST_STATUS = {
  pending: { label: "⏳ En attente de réponse de l'animateur", cls: "text-amber-300" },
  accepted: { label: "✅ Animation confirmée", cls: "text-green-400" },
  declined: { label: "❌ Animation refusée — choisissez un autre animateur", cls: "text-red-400" },
};

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const LABELS = {
  jams: { host: "🎤 Un animateur", who: "animateur de bœuf", by: "Animé par", opt: "« Animateur de bœuf »" },
  karaoke: { host: "🎤 Un animateur", who: "animateur karaoké", by: "Animé par", opt: "« Animateur karaoké »" },
  spectacle: { host: "🎭 Un artiste inscrit", who: "artiste de spectacle", by: "Joué par", opt: "« Artiste de spectacle »" },
};

// Build 320zd/zg — organisé par l'établissement ou confié à un projet Solo (bœuf, karaoké, spectacle)
export const JamOrganizerField = ({ form, setForm, kind = "jams" }) => {
  const L = LABELS[kind];
  const nameField = kind === "karaoke" ? "host_name" : kind === "spectacle" ? "artist_name" : null;
  const isHost = form.organizer_type === "host";
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);

  useEffect(() => {
    if (!isHost || form.jam_host_musician_id) return;
    const t = setTimeout(async () => {
      try {
        const res = await axios.get(`${API}/jam-hosts/search`, {
          params: { query: q.trim(), kind },
          headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
        });
        setResults(res.data || []);
      } catch (e) {
        setResults([]);
      }
    }, 300);
    return () => clearTimeout(t);
  }, [q, isHost, form.jam_host_musician_id, kind]);

  const isExternal = form.organizer_type === "external";
  const allowExternal = kind !== "spectacle";
  const setType = (type) => setForm({ ...form, organizer_type: type, ...(type !== "host" ? { jam_host_musician_id: null, jam_host_status: null } : {}), ...(type === "venue" || (type === "external" && !isExternal) || (type === "host" && isExternal) ? { jam_host_name: null } : {}) });
  const options = [["venue", "🏠 L'établissement"], ["host", L.host], ...(allowExternal ? [["external", "✍️ Non inscrit"]] : [])];

  return (
    <div className="space-y-3" data-testid="jam-organizer-field">
      <Label>Organisé par</Label>
      <div className={`grid gap-2 ${options.length === 3 ? "grid-cols-3" : "grid-cols-2"}`}>
        {options.map(([value, label]) => (
          <button
            key={value}
            type="button"
            onClick={() => setType(value)}
            data-testid={`jam-organizer-${value}`}
            className={`px-3 py-2 rounded-full text-sm border transition-colors ${
              (form.organizer_type || "venue") === value ? "bg-primary text-white border-primary" : "border-white/15 hover:bg-white/5"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {isExternal && (
        <div className="space-y-1" data-testid="jam-host-external">
          <Input
            value={form.jam_host_name || ""}
            onChange={(e) => setForm({ ...form, jam_host_name: e.target.value, ...(nameField ? { [nameField]: e.target.value } : {}) })}
            placeholder="Nom de l'animateur (pas inscrit sur Jam Connexion)"
            maxLength={80}
            className="bg-black/20 border-white/10"
            data-testid="jam-host-external-name-input"
          />
          <p className="text-xs text-muted-foreground">Le nom s'affichera sur l'événement, sans invitation envoyée.</p>
        </div>
      )}

      {isHost && form.jam_host_musician_id && (
        <div className="flex items-center justify-between p-3 bg-amber-500/10 border border-amber-500/30 rounded-lg" data-testid="jam-host-selected">
          <div>
            <span className="text-sm font-medium text-amber-300">🎤 {L.by} {form.jam_host_name}</span>
            {form.jam_host_status && HOST_STATUS[form.jam_host_status] && (
              <p className={`text-xs mt-1 ${HOST_STATUS[form.jam_host_status].cls}`} data-testid="jam-host-status">{HOST_STATUS[form.jam_host_status].label}</p>
            )}
          </div>
          <button type="button" onClick={() => setForm({ ...form, jam_host_musician_id: null, jam_host_name: null })} className="p-1 rounded hover:bg-red-500/20" aria-label="Retirer l'animateur" data-testid="jam-host-clear-btn">
            <X className="w-4 h-4 text-red-400" />
          </button>
        </div>
      )}

      {isHost && !form.jam_host_musician_id && (
        <div className="space-y-2">
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder={`Rechercher un ${L.who} par nom...`} className="bg-black/20 border-white/10" data-testid="jam-host-search-input" />
          {results.length > 0 ? (
            <div className="max-h-48 overflow-y-auto bg-black/40 rounded-lg border border-white/10">
              {results.map((h) => (
                <button
                  key={h.musician_id}
                  type="button"
                  onClick={() => setForm({ ...form, organizer_type: "host", jam_host_musician_id: h.musician_id, jam_host_name: h.name, jam_host_status: "pending", ...(nameField ? { [nameField]: h.name } : {}) })}
                  data-testid={`jam-host-option-${h.musician_id}`}
                  className="w-full text-left px-3 py-2 hover:bg-white/5 transition-colors flex items-center gap-3"
                >
                  {h.photo ? <img src={h.photo} alt="" className="w-8 h-8 rounded-full object-cover" /> : <Mic className="w-8 h-8 p-1.5 rounded-full bg-amber-500/20 text-amber-400" />}
                  <div>
                    <p className="font-medium">{h.name}</p>
                    <p className="text-xs text-muted-foreground">{[h.city, (h.music_styles || []).slice(0, 3).join(", ")].filter(Boolean).join(" • ")}</p>
                  </div>
                </button>
              ))}
            </div>
          ) : (
            <p className="text-xs text-muted-foreground" data-testid="jam-host-empty">Aucun {L.who} trouvé. Les musiciens peuvent s'inscrire en cochant {L.opt} dans leur projet Solo.</p>
          )}
        </div>
      )}
      {isHost && (
        <>
          <RemunerationFields planningForm={form} setPlanningForm={setForm} />
          <p className="text-xs text-muted-foreground">Le musicien verra ces conditions et devra accepter avant que ce soit confirmé.</p>
        </>
      )}
    </div>
  );
};

// Build 320zg — série : répéter chaque semaine jusqu'à une date (création uniquement)
export const weeklyDates = (start, until) => {
  if (!start || !until || until <= start) return start ? [start] : [];
  const out = [];
  const d = new Date(`${start}T12:00:00`);
  const end = new Date(`${until}T12:00:00`);
  while (d <= end && out.length < 26) {
    out.push(d.toISOString().slice(0, 10));
    d.setDate(d.getDate() + 7);
  }
  return out;
};

export const RepeatWeeklyField = ({ form, setForm }) => {
  const dates = weeklyDates(form.date, form.repeat_until);
  const day = form.date ? new Date(`${form.date}T12:00:00`).toLocaleDateString("fr-FR", { weekday: "long" }) : "";
  return (
    <div className="space-y-2 p-3 rounded-lg border border-white/10 bg-black/10" data-testid="repeat-weekly-field">
      {/* Build 327ae — la répétition n'est proposée que si la case est cochée */}
      <label className="flex items-center gap-2 cursor-pointer text-sm">
        <input type="checkbox" className="w-4 h-4" checked={!!form.repeat_enabled} data-testid="repeat-weekly-checkbox"
          onChange={(e) => setForm({ ...form, repeat_enabled: e.target.checked, repeat_until: e.target.checked ? form.repeat_until : "" })} />
        Dupliquer cette date chaque semaine{day ? ` (tous les ${day}s)` : ""}
      </label>
      {form.repeat_enabled && (
        <>
          <Label>Jusqu'au</Label>
          <Input type="date" value={form.repeat_until || ""} min={form.date || undefined} onChange={(e) => setForm({ ...form, repeat_until: e.target.value })} className="bg-black/20 border-white/10" data-testid="repeat-until-input" />
          {dates.length > 1 && <p className="text-xs text-primary" data-testid="repeat-dates-count">{dates.length} dates seront créées{form.organizer_type === "host" ? " et proposées en une seule fois" : ""}</p>}
        </>
      )}
    </div>
  );
};

export default JamOrganizerField;
