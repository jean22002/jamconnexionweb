// Build 274 — Annonces « Musiciens dispo » (listes identiques à backend/routes/musician_ads.py)
export const AD_PROFILE_GROUPS = {
  "Chant": ["Chanteur", "Chanteuse", "Choriste", "Rappeur / Rappeuse", "Beatboxer"],
  "Cordes": ["Guitariste", "Guitariste acoustique", "Guitariste électrique", "Bassiste", "Contrebassiste",
    "Violoniste", "Altiste", "Violoncelliste", "Harpiste", "Banjoïste", "Mandoliniste", "Ukuléliste"],
  "Rythmique": ["Batteur", "Percussionniste"],
  "Claviers": ["Pianiste", "Claviériste", "Organiste", "Accordéoniste"],
  "Vents": ["Saxophoniste", "Trompettiste", "Tromboniste", "Tubiste", "Flûtiste", "Clarinettiste", "Harmoniciste"],
  "Électro": ["DJ", "Producteur / MAO"],
  "Autre": ["Autre"],
};

export const AD_JOIN_TYPES = {
  duo: "Duo", trio: "Trio", quartet: "Quartet", quintet: "Quintet",
  band: "Groupe (5 et +)", orchestra: "Orchestre / Big band", any: "Peu importe",
};

export const AD_LEVELS = { beginner: "Débutant", intermediate: "Intermédiaire", advanced: "Avancé", pro: "Professionnel" };
