import { useState } from "react";
import { MUSIC_STYLES_LIST } from "../../../data/music-styles";

const POPULAR = ["Rock", "Pop rock", "Chanson française", "Blues", "Jazz", "Funk", "Reggae", "Métal", "Rap", "DJ set", "Salsa", "Country"];
const toList = (v) => Array.isArray(v) ? v : String(v || "").split(",").map((s) => s.trim()).filter(Boolean);

// Build 327af — styles musicaux en étiquettes à cocher (même liste que le profil)
export const StyleChips = ({ value, onChange, testId = "style-chips" }) => {
  const [all, setAll] = useState(false);
  const selected = toList(value);
  const popular = POPULAR.filter((s) => MUSIC_STYLES_LIST.includes(s));
  const shown = all ? MUSIC_STYLES_LIST : [...new Set([...popular, ...selected.filter((s) => MUSIC_STYLES_LIST.includes(s))])];
  const toggle = (s) => onChange(selected.includes(s) ? selected.filter((x) => x !== s) : [...selected, s]);
  return (
    <div className="space-y-2" data-testid={testId}>
      <div className="flex flex-wrap gap-2">
        {shown.map((s) => (
          <button key={s} type="button" onClick={() => toggle(s)} aria-pressed={selected.includes(s)} data-testid={`${testId}-${s}`}
            className={`px-3 py-1 rounded-full text-xs border transition-colors ${selected.includes(s) ? "bg-primary/25 border-primary/60 text-white" : "border-white/15 text-muted-foreground hover:border-primary/40"}`}>
            {selected.includes(s) ? "✓ " : ""}{s}
          </button>
        ))}
      </div>
      <button type="button" onClick={() => setAll(!all)} className="text-xs text-primary hover:underline" data-testid={`${testId}-toggle-all`}>
        {all ? "Afficher moins de styles" : `Voir tous les styles (${MUSIC_STYLES_LIST.length})`}
      </button>
    </div>
  );
};
