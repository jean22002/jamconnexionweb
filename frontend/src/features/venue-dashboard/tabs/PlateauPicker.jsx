import { useState, useEffect } from "react";
import axios from "axios";
import { Label } from "../../../components/ui/label";
import NoAutocompleteInput from "../../../components/NoAutocompleteInput";
import { Users, X } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Choix d'un plateau complet déjà créé par des musiciens (Concert plateau)
export const PlateauPicker = ({ concertForm, setConcertForm }) => {
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (concertForm.plateau_id) return;
    const t = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await axios.get(`${API}/plateaus/browse`, {
          params: { status: "active", q: q.trim() || undefined },
          headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
        });
        setResults(res.data || []);
      } catch (e) {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 300);
    return () => clearTimeout(t);
  }, [q, concertForm.plateau_id]);

  const accepted = (p) => (p.members || []).filter((m) => m.status === "accepted");

  const pick = (p) => setConcertForm({
    ...concertForm,
    plateau_id: p.id,
    plateau_title: p.title,
    title: concertForm.title || p.title,
    bands: accepted(p).map((m) => ({ name: m.project_name, musician_id: m.musician_id, band_id: m.band_id || null })),
  });

  const clear = () => setConcertForm({ ...concertForm, plateau_id: null, plateau_title: null, bands: [] });

  if (concertForm.plateau_id) {
    return (
      <div className="flex items-center justify-between p-3 bg-amber-500/10 border border-amber-500/30 rounded-lg" data-testid="concert-plateau-selected">
        <span className="text-sm font-medium text-amber-300">🎸 Plateau : {concertForm.plateau_title}</span>
        <button type="button" onClick={clear} className="p-1 rounded hover:bg-red-500/20" aria-label="Retirer le plateau" data-testid="concert-plateau-clear-btn">
          <X className="w-4 h-4 text-red-400" />
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-2" data-testid="concert-plateau-picker">
      <Label className="text-sm">Choisir un plateau inscrit</Label>
      <NoAutocompleteInput value={q} onChange={(e) => setQ(e.target.value)} placeholder="Nom du plateau ou d'un groupe..." loading={loading} data-testid="concert-plateau-search-input" />
      {results.length > 0 ? (
        <div className="max-h-48 overflow-y-auto bg-black/40 rounded-lg border border-white/10">
          {results.map((p) => (
            <button key={p.id} type="button" onClick={() => pick(p)} data-testid={`concert-plateau-option-${p.id}`} className="w-full text-left px-3 py-2 hover:bg-white/5 transition-colors">
              <div className="flex items-center gap-2">
                <Users className="w-4 h-4 text-amber-400" />
                <span className="font-medium">{p.title}</span>
              </div>
              <p className="text-xs text-muted-foreground ml-6">{accepted(p).map((m) => m.project_name).join(" • ")}</p>
            </button>
          ))}
        </div>
      ) : (
        !loading && <p className="text-xs text-muted-foreground" data-testid="concert-plateau-empty">Aucun plateau complet trouvé. Vous pouvez aussi ajouter les groupes un par un ci-dessous.</p>
      )}
    </div>
  );
};

export default PlateauPicker;
