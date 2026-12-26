import { useEffect, useState } from "react";
import axios from "axios";
import { Building2, CheckCircle } from "lucide-react";
import { Input } from "../ui/input";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Nom de l'établissement : saisie libre + suggestions des établissements inscrits
export const VenueNameInput = ({ value, venueId, onChange }) => {
  const [results, setResults] = useState([]);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (venueId || (value || "").trim().length < 2) { setResults([]); return undefined; }
    const t = setTimeout(() => {
      axios.get(`${API}/contact/venues`, { params: { q: value } })
        .then((r) => { setResults(r.data); setOpen(true); })
        .catch(() => setResults([]));
    }, 250);
    return () => clearTimeout(t);
  }, [value, venueId]);

  const pick = (v) => { onChange(v.name, v.id); setOpen(false); };

  return (
    <div className="relative">
      <Input id="contact-venue" required maxLength={120} value={value} autoComplete="off"
        onChange={(e) => onChange(e.target.value, null)} onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 150)}
        placeholder="Tapez le nom de l'établissement" className="h-12 bg-black/20 border-white/10 pr-10" data-testid="contact-venue-input" />
      {venueId && <CheckCircle className="w-4 h-4 text-green-500 absolute right-3 top-4" data-testid="contact-venue-matched" />}
      {open && results.length > 0 && (
        <ul className="absolute z-50 mt-1 w-full rounded-xl border border-white/10 bg-[#120a1c] shadow-xl overflow-hidden" data-testid="contact-venue-suggestions">
          {results.map((v) => (
            <li key={v.id}>
              <button type="button" onMouseDown={(e) => e.preventDefault()} onClick={() => pick(v)}
                className="w-full text-left px-4 py-2.5 hover:bg-primary/15 transition-colors flex items-center gap-2" data-testid={`contact-venue-option-${v.id}`}>
                <Building2 className="w-4 h-4 text-primary shrink-0" />
                <span className="truncate">{v.name}</span>
                {v.city && <span className="text-xs text-muted-foreground ml-auto shrink-0">{v.city}</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
      {venueId && <p className="text-xs text-green-400 mt-1">Établissement inscrit sur Jam Connexion</p>}
    </div>
  );
};
