import { Label } from "../../../components/ui/label";

// Build 304 — DJ / karaoké / spectacle : un seul type par créneau (aligné sur le serveur)
export const SPECIAL_KINDS = { "DJ": "dj", "Animateur karaoké": "karaoke", "Artiste spectacle": "spectacle" };
export const DJ_STYLES = ["Généraliste", "House", "Techno", "Électro", "Années 80", "Années 90", "Années 2000",
  "Disco / Funk", "Hip-hop / R&B", "Latino / Reggaeton", "Dance / Pop", "Drum & bass"];
export const SPECTACLE_GENRES = ["One man show / humour", "Magie / mentalisme", "Théâtre / impro", "Cirque / jonglerie / feu", "Danse / cabaret"];
const EVENT_LABEL = { dj: "un concert", karaoke: "un événement Karaoké", spectacle: "un événement Spectacle" };

export const kindOf = (cats) => (cats || []).map((c) => SPECIAL_KINDS[c]).find(Boolean) || "music";

export const toggleCategory = (form, category, checked) => {
  const current = form.artist_categories || [];
  if (!checked) return { ...form, artist_categories: current.filter((c) => c !== category) };
  if (SPECIAL_KINDS[category]) {
    return {
      ...form, artist_categories: [category], num_bands_needed: 1, application_type: "solo",
      accepts_plateaus: false, allow_plateau: false, plateau_only: false,
      music_styles: category === "DJ" ? (form.music_styles || []).filter((s) => DJ_STYLES.includes(s)) : [],
      spectacle_genres: category === "Artiste spectacle" ? form.spectacle_genres || [] : [],
    };
  }
  return { ...form, artist_categories: [...current.filter((c) => !SPECIAL_KINDS[c]), category], spectacle_genres: [] };
};

export const SpecialKindInfo = ({ kind }) => (
  <p className="text-xs text-primary/90 bg-primary/10 border border-primary/20 rounded-lg p-2" data-testid="planning-special-kind-info">
    Un seul artiste, candidature en son nom. À l&apos;acceptation, {EVENT_LABEL[kind]} est créé automatiquement dans votre programmation.
  </p>
);

export const SpectacleGenresField = ({ planningForm, setPlanningForm }) => {
  const selected = planningForm.spectacle_genres || [];
  const toggle = (g) => setPlanningForm({
    ...planningForm,
    spectacle_genres: selected.includes(g) ? selected.filter((x) => x !== g) : [...selected, g],
  });
  return (
    <div className="space-y-2" data-testid="planning-spectacle-genres">
      <Label>Type de spectacle recherché</Label>
      <p className="text-xs text-muted-foreground">Aucun choix = tous les spectacles</p>
      <div className="flex flex-wrap gap-2">
        {SPECTACLE_GENRES.map((g) => (
          <button
            key={g}
            type="button"
            onClick={() => toggle(g)}
            data-testid={`planning-spectacle-genre-${g.split(" ")[0].toLowerCase()}`}
            className={`px-3 py-1.5 rounded-full text-sm border transition-colors ${selected.includes(g) ? "bg-primary/20 border-primary text-primary" : "border-white/15 text-muted-foreground hover:border-white/30"}`}
          >
            {g}
          </button>
        ))}
      </div>
    </div>
  );
};
