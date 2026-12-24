// Build 327 — festivals, associations et organisateurs d'événements (compte établissement + catégorie)
export const FESTIVAL = "Festival";
export const ASSOCIATION = "Association culturelle ou musicale";
export const ORGANIZER = "Organisateur d'événements";
export const ORGANIZER_TYPES = [FESTIVAL, ASSOCIATION, ORGANIZER];
export const VENUE_TYPES = ["Bar / café-concert", "Restaurant", "Salle de spectacle", FESTIVAL, ASSOCIATION, ORGANIZER];
// Anciennes valeurs encore présentes sur certains profils : restent sélectionnables
export const LEGACY_VENUE_TYPES = ["Bar", "Café-concert", "Salle de concert", "Club", "Salle polyvalente", "Théâtre", "Autre"];

export const isOrganizerType = (t) => ORGANIZER_TYPES.includes(t);

export const ORGANIZER_CATEGORIES = [
  { key: "festival", label: "Festivals", icon: "🎪" },
  { key: "association", label: "Associations", icon: "🤝" },
  { key: "organisateur", label: "Organisateurs d'événements", icon: "📣" },
];
export const CATEGORY_BADGE = { festival: "Festival", association: "Association", organisateur: "Organisateur" };

export const organizerLabels = (t) => {
  if (t === FESTIVAL) return { mine: "Mon festival", word: "festival", events: "Éditions & programmation", name: "Nom du festival" };
  if (t === ASSOCIATION) return { mine: "Mon association", word: "association", events: "Événements & programmation", name: "Nom de l'association" };
  if (t === ORGANIZER) return { mine: "Mon organisation", word: "organisation", events: "Événements & programmation", name: "Nom de l'organisation" };
  return { mine: "Mon établissement", word: "établissement", events: "Événements", name: "Nom de l'établissement" };
};
