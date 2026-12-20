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

// Build 320zd — bœuf organisé par l'établissement ou animé par un projet Solo « animateur de bœuf »
export const JamOrganizerField = ({ form, setForm }) => {
  const isHost = form.organizer_type === "host";
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);

  useEffect(() => {
    if (!isHost || form.jam_host_musician_id) return;
    const t = setTimeout(async () => {
      try {
        const res = await axios.get(`${API}/jam-hosts/search`, {
          params: { query: q.trim() },
          headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
        });
        setResults(res.data || []);
      } catch (e) {
        setResults([]);
      }
    }, 300);
    return () => clearTimeout(t);
  }, [q, isHost, form.jam_host_musician_id]);

  const setType = (type) => setForm({ ...form, organizer_type: type, ...(type === "venue" ? { jam_host_musician_id: null, jam_host_name: null } : {}) });

  return (
    <div className="space-y-3" data-testid="jam-organizer-field">
      <Label>Organisé par</Label>
      <div className="grid grid-cols-2 gap-2">
        {[["venue", "🏠 L'établissement"], ["host", "🎤 Un animateur"]].map(([value, label]) => (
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

      {isHost && form.jam_host_musician_id && (
        <div className="flex items-center justify-between p-3 bg-amber-500/10 border border-amber-500/30 rounded-lg" data-testid="jam-host-selected">
          <div>
            <span className="text-sm font-medium text-amber-300">🎤 Animé par {form.jam_host_name}</span>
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
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Rechercher un animateur de bœuf par nom..." className="bg-black/20 border-white/10" data-testid="jam-host-search-input" />
          {results.length > 0 ? (
            <div className="max-h-48 overflow-y-auto bg-black/40 rounded-lg border border-white/10">
              {results.map((h) => (
                <button
                  key={h.musician_id}
                  type="button"
                  onClick={() => setForm({ ...form, organizer_type: "host", jam_host_musician_id: h.musician_id, jam_host_name: h.name, jam_host_status: "pending" })}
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
            <p className="text-xs text-muted-foreground" data-testid="jam-host-empty">Aucun animateur de bœuf trouvé. Les musiciens peuvent s'inscrire en cochant « Animateur de bœuf » dans leur projet Solo.</p>
          )}
        </div>
      )}
      {isHost && (
        <>
          <RemunerationFields planningForm={form} setPlanningForm={setForm} />
          <p className="text-xs text-muted-foreground">L'animateur verra ces conditions et devra accepter avant que l'animation soit confirmée.</p>
        </>
      )}
    </div>
  );
};

export default JamOrganizerField;
