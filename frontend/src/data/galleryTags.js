// Build 327j — thèmes des photos de la galerie établissement
export const GALLERY_TAGS = [
  { value: "scene", label: "🎤 Scène / espace artistes" },
  { value: "facade", label: "🏠 Façade" },
  { value: "interieur", label: "🪑 Intérieur" },
  { value: "materiel", label: "🎛️ Matériel" },
  { value: "soiree", label: "🎉 Soirée" },
];
export const GALLERY_TAG_ORDER = GALLERY_TAGS.map((t) => t.value);
export const tagOf = (tags, url) => (tags || []).find((t) => t.url === url)?.tag || "";
export const tagLabel = (tag) => GALLERY_TAGS.find((t) => t.value === tag)?.label || "";
// la scène d'abord, puis l'ordre des thèmes, puis les photos sans thème
export const sortByTag = (gallery, tags) => [...(gallery || [])].sort((a, b) => {
  const r = (u) => { const i = GALLERY_TAG_ORDER.indexOf(tagOf(tags, u)); return i < 0 ? 99 : i; };
  return r(a) - r(b);
});
