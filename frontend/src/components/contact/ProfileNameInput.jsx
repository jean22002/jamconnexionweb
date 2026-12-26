import { useEffect, useState } from "react";
import axios from "axios";
import { Building2, CheckCircle } from "lucide-react";
import { Input } from "../ui/input";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Nom du profil : saisie libre + suggestions des profils inscrits (établissements, musiciens, mélomanes)
export const ProfileNameInput = ({ value, profileId, onChange }) => {
  const [results, setResults] = useState([]);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (profileId || (value || "").trim().length < 2) { setResults([]); return undefined; }
    const t = setTimeout(() => {
      axios.get(`${API}/contact/profiles`, { params: { q: value } })
        .then((r) => { setResults(r.data); setOpen(true); })
        .catch(() => setResults([]));
    }, 250);
    return () => clearTimeout(t);
  }, [value, profileId]);

  const pick = (v) => { onChange(v.name, v.id, v.type); setOpen(false); };

  return (
    <div className="relative">
      <Input id="contact-profile" maxLength={120} value={value} autoComplete="off"
        onChange={(e) => onChange(e.target.value, null, null)} onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 150)}
        placeholder="Tapez le nom de votre profil Jam Connexion" className="h-12 bg-black/20 border-white/10 pr-10" data-testid="contact-profile-input" />
      {profileId && <CheckCircle className="w-4 h-4 text-green-500 absolute right-3 top-4" data-testid="contact-profile-matched" />}
      {open && results.length > 0 && (
        <ul className="absolute z-50 mt-1 w-full rounded-xl border border-white/10 bg-[#120a1c] shadow-xl overflow-hidden" data-testid="contact-profile-suggestions">
          {results.map((v) => (
            <li key={`${v.type}-${v.id}`}>
              <button type="button" onMouseDown={(e) => e.preventDefault()} onClick={() => pick(v)}
                className="w-full text-left px-4 py-2.5 hover:bg-primary/15 transition-colors flex items-center gap-2" data-testid={`contact-profile-option-${v.id}`}>
                <Building2 className="w-4 h-4 text-primary shrink-0" />
                <span className="truncate">{v.name}</span>
                <span className="text-xs text-muted-foreground ml-auto shrink-0">{[v.type_label, v.city].filter(Boolean).join(" · ")}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {profileId && <p className="text-xs text-green-400 mt-1">Profil inscrit sur Jam Connexion</p>}
    </div>
  );
};
