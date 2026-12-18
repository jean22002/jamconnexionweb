import { Label } from "./ui/label";
import { DJ_STYLES, SPECTACLE_GENRES } from "../features/venue-dashboard/tabs/SpecialKindFields";

const Chips = ({ label, hint, options, selected, onChange, testId }) => {
  const toggle = (o) => onChange(selected.includes(o) ? selected.filter((x) => x !== o) : [...selected, o]);
  return (
    <div className="space-y-2" data-testid={testId}>
      <Label>{label}</Label>
      <p className="text-xs text-muted-foreground">{hint}</p>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => (
          <button
            key={o}
            type="button"
            onClick={() => toggle(o)}
            data-testid={`${testId}-${o.split(" ")[0].toLowerCase()}`}
            className={`px-3 py-1.5 rounded-full text-sm border transition-colors ${selected.includes(o) ? "bg-primary/20 border-primary text-primary" : "border-white/15 text-muted-foreground hover:border-white/30"}`}
          >
            {o}
          </button>
        ))}
      </div>
    </div>
  );
};

// Build 307 — styles DJ / genres de spectacle selon le type d'artiste (profil et projet Solo)
export const ArtistSpecialtyFields = ({ artistType, styles = [], onStyles, genres = [], onGenres, testIdPrefix = "specialty" }) => {
  if (artistType === "DJ") {
    return (
      <Chips label="Mes styles de DJ" hint="Utilisés pour te proposer les soirées DJ qui te correspondent"
        options={DJ_STYLES} selected={styles} onChange={onStyles} testId={`${testIdPrefix}-dj-styles`} />
    );
  }
  if (artistType === "Artiste spectacle") {
    return (
      <Chips label="Mes genres de spectacle" hint="Les établissements qui cherchent un autre genre ne verront pas ta candidature acceptée"
        options={SPECTACLE_GENRES} selected={genres} onChange={onGenres} testId={`${testIdPrefix}-spectacle-genres`} />
    );
  }
  return null;
};
