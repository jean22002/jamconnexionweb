import { Label } from "../ui/label";
import { Input } from "../ui/input";
import { Switch } from "../ui/switch";
import { Button } from "../ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../ui/select";
import { X, Check } from "lucide-react";
import { MUSIC_STYLES_LIST } from "../../data/music-styles";
import { DJ_STYLES } from "../../features/venue-dashboard/tabs/SpecialKindFields";
import { BAND_MEMBER_PROFILES } from "../../data/musician-constants";

// Build 326g — 4 types d'artistes avec filtres adaptés (onglet « Groupes & artistes », musicien + établissement)
export const ARTIST_KINDS = [
  { key: "group", label: "Groupes", icon: "🎸" },
  { key: "artist", label: "Artistes", icon: "🎭" },
  { key: "host", label: "Animateurs", icon: "🎤" },
  { key: "dj", label: "DJ", icon: "🎧" },
];
const SUBS = {
  artist: [{ key: "musician", label: "Musiciens solo" }, { key: "spectacle", label: "Artistes de spectacle" }],
  host: [{ key: "jam", label: "Animateurs de bœuf" }, { key: "karaoke", label: "Animateurs karaoké" }],
};
const SPECTACLE_GENRES = ["One man show / humour", "Magie / mentalisme", "Théâtre / impro", "Cirque / jonglerie / feu", "Danse / cabaret"];
const GROUP_TYPES = ["Duo acoustique", "Trio acoustique", "Quatuor acoustique", "Duo electro acoustique", "Trio electro acoustique",
  "Quatuor électro acoustique", "Groupe de reprise", "Groupe tribute", "Groupe de compos", "Autre"];
const KIND_LABEL = { dj: "DJ", host: "Animateur", artist: "Artiste" };

// Libellé court affiché sur les cartes (au lieu de « Groupe » pour tout le monde)
export const kindLabel = (b) => {
  if (b.band_type !== "Solo") return b.band_type || b.type || "Groupe";
  const t = b.artist_type || "Musicien";
  if (t === "DJ") return "DJ";
  if (t === "Animateur karaoké") return "Animateur karaoké";
  if (t === "Artiste spectacle") return "Artiste de spectacle";
  return b.jam_host ? "Musicien solo · animateur de bœuf" : "Musicien solo";
};

// Quels filtres sont visibles pour le type choisi : un filtre masqué n'est jamais appliqué
const visibleFilters = (f) => ({
  style: f.kind !== "artist" || f.sub !== "spectacle",
  bandType: !f.kind || f.kind === "group",
  repertoire: !f.kind || f.kind === "group" || (f.kind === "artist" && f.sub !== "spectacle"),
  genre: f.kind === "artist" && f.sub !== "musician",
  members: !f.kind || f.kind === "group",
});
export const EMPTY_BAND_FILTERS = { kind: "", sub: "", spectacleGenre: "", musicStyle: "", bandType: "", repertoireType: "", lookingForMembers: false, lookingForProfile: "", city: "", sharedOnly: false };

const isSolo = (b) => b.band_type === "Solo";
const subsOf = (b) => {
  const t = b.artist_type || "Musicien";
  const out = new Set();
  if (!isSolo(b)) return out;
  if (b.jam_host) out.add("jam");
  if (b.karaoke_host || t === "Animateur karaoké") out.add("karaoke");
  if (t === "Artiste spectacle" || b.spectacle_host) out.add("spectacle");
  if (t === "Musicien") out.add("musician");
  return out;
};
// Un projet peut appartenir à plusieurs types (ex. musicien solo qui anime aussi des bœufs)
export const bandKinds = (b) => {
  if (!isSolo(b)) return new Set(["group"]);
  const s = subsOf(b), k = new Set();
  if ((b.artist_type || "Musicien") === "DJ") k.add("dj");
  if (s.has("jam") || s.has("karaoke")) k.add("host");
  if (s.has("musician") || s.has("spectacle")) k.add("artist");
  return k;
};

export const matchesBandFilters = (band, f) => {
  const v = visibleFilters(f);
  f = { ...f, musicStyle: v.style ? f.musicStyle : "", bandType: v.bandType ? f.bandType : "", repertoireType: v.repertoire ? f.repertoireType : "",
    spectacleGenre: v.genre ? f.spectacleGenre : "", lookingForMembers: v.members && f.lookingForMembers };
  if (f.sharedOnly && !band.availability_shared) return false;
  if (f.kind && !bandKinds(band).has(f.kind)) return false;
  if (f.kind && f.sub && !subsOf(band).has(f.sub)) return false;
  if (f.spectacleGenre && !(band.spectacle_genres || []).includes(f.spectacleGenre)) return false;
  if (f.lookingForMembers && !band.looking_for_members) return false;
  if (f.lookingForMembers && f.lookingForProfile && !(band.looking_for_profiles || []).includes(f.lookingForProfile)) return false;
  if (f.musicStyle && !(band.music_styles || []).some((st) => String(st).trim().toLowerCase() === f.musicStyle.toLowerCase())) return false;
  if (f.bandType) {
    const filter = String(f.bandType).toLowerCase().trim();
    const ok = (bt) => bt === filter || bt.startsWith(filter + " ") || bt.startsWith(filter + "-") || bt.includes(" " + filter);
    if (!ok(String(band.band_type || "").toLowerCase().trim()) && !ok(String(band.type || "").toLowerCase().trim())) return false;
  }
  if (f.repertoireType && !String(band.repertoire_type || "").toLowerCase().includes(String(f.repertoireType).toLowerCase())) return false;
  if (f.city && !band.city?.toLowerCase().includes(f.city.toLowerCase())) return false;
  return true;
};

const Chip = ({ active, onClick, children, testId, tone = "primary" }) => (
  <button type="button" onClick={onClick} aria-pressed={active} data-testid={testId}
    className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium transition-colors border ${active
      ? (tone === "amber" ? "bg-amber-500/25 border-amber-500/60 text-amber-200" : "bg-primary/25 border-primary/60 text-white")
      : "bg-black/20 border-white/10 text-muted-foreground hover:border-primary/40 hover:text-white"}`}>
    {children}{active && <Check className="w-3.5 h-3.5" />}
  </button>
);

const FilterSelect = ({ label, value, onChange, options, placeholder, testId }) => (
  <div className="space-y-2">
    <Label>{label}</Label>
    <Select value={value || undefined} onValueChange={onChange}>
      <SelectTrigger className="bg-black/20 border-white/10" data-testid={testId}><SelectValue placeholder={placeholder} /></SelectTrigger>
      <SelectContent className="bg-background border-white/10 max-h-[300px]">
        {options.map((o) => <SelectItem key={o} value={o}>{o}</SelectItem>)}
      </SelectContent>
    </Select>
  </div>
);

export const ArtistTypeFilters = ({ bands, bandFilters: f, onFiltersChange, repertoireTypes = [] }) => {
  const set = (patch) => onFiltersChange({ ...f, ...patch });
  // Changer de type repart de filtres vides (seule la ville est conservée)
  const pickKind = (k) => onFiltersChange({ ...EMPTY_BAND_FILTERS, city: f.city, sharedOnly: f.sharedOnly, kind: f.kind === k ? "" : k });
  // Les compteurs suivent l'autre filtre actif : types parmi les dispos partagées, dispos parmi le type choisi
  const pool = f.sharedOnly ? bands.filter((b) => b.availability_shared) : bands;
  const count = (k) => pool.filter((b) => bandKinds(b).has(k)).length;
  const sharedCount = bands.filter((b) => b.availability_shared && (!f.kind || bandKinds(b).has(f.kind))).length;
  const v = visibleFilters(f);
  const styles = f.kind === "dj" ? DJ_STYLES : MUSIC_STYLES_LIST;
  return (
    <div className="space-y-4" data-testid="artist-type-filters">
      <div className="flex flex-wrap gap-2">
        {ARTIST_KINDS.map((k) => (
          <Chip key={k.key} active={f.kind === k.key} onClick={() => pickKind(k.key)} testId={`artist-kind-${k.key}`}>
            <span className="text-base leading-none">{k.icon}</span>{k.label}
            <span className="text-xs px-2 py-0.5 rounded-full bg-white/10" data-testid={`artist-kind-${k.key}-count`}>{count(k.key)}</span>
          </Chip>
        ))}
        <Chip tone="amber" active={!!f.sharedOnly} onClick={() => set({ sharedOnly: !f.sharedOnly })} testId="filter-shared-availability">
          <span className="text-base leading-none">📅</span>Disponibilités partagées
          <span className="text-xs px-2 py-0.5 rounded-full bg-white/10" data-testid="filter-shared-availability-count">{sharedCount}</span>
        </Chip>
      </div>
      {SUBS[f.kind] && (
        <div className="flex flex-wrap gap-2" data-testid="artist-sub-filters">
          {SUBS[f.kind].map((s) => (
            <Chip key={s.key} tone="amber" active={f.sub === s.key} onClick={() => set({ sub: f.sub === s.key ? "" : s.key, spectacleGenre: "", musicStyle: "", repertoireType: "" })} testId={`artist-sub-${s.key}`}>{s.label}</Chip>
          ))}
        </div>
      )}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {v.style && <FilterSelect label={f.kind === "dj" ? "Style DJ" : "Style musical"} value={f.musicStyle} onChange={(x) => set({ musicStyle: x })} options={styles} placeholder="Tous les styles" testId="filter-music-style" />}
        {v.bandType && <FilterSelect label="Type de groupe" value={f.bandType} onChange={(x) => set({ bandType: x })} options={GROUP_TYPES} placeholder="Tous les types" testId="filter-band-type" />}
        {v.repertoire && <FilterSelect label="Type de répertoire" value={f.repertoireType} onChange={(x) => set({ repertoireType: x })} options={repertoireTypes} placeholder="Tous" testId="filter-repertoire" />}
        {v.genre && <FilterSelect label="Genre de spectacle" value={f.spectacleGenre} onChange={(x) => set({ spectacleGenre: x, sub: "spectacle", musicStyle: "", repertoireType: "" })} options={SPECTACLE_GENRES} placeholder="Tous les genres" testId="filter-spectacle-genre" />}
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {v.members && (
          <div className="flex items-center gap-2 p-3 bg-black/10 rounded-lg border border-white/10">
            <Switch checked={f.lookingForMembers} onCheckedChange={(c) => set({ lookingForMembers: c, lookingForProfile: c ? f.lookingForProfile : "" })} data-testid="filter-looking-for-members" />
            <Label className="cursor-pointer text-sm">Cherche des membres</Label>
          </div>
        )}
        <Input placeholder="Rechercher par ville..." value={f.city || ""} onChange={(e) => set({ city: e.target.value })} className="bg-black/20 border-white/10" data-testid="filter-city" />
      </div>
      {f.lookingForMembers && (
        <div className="p-4 bg-orange-500/10 border border-orange-500/30 rounded-lg">
          <FilterSelect label="🎯 Profil recherché par le groupe" value={f.lookingForProfile} onChange={(v) => set({ lookingForProfile: v })} options={BAND_MEMBER_PROFILES} placeholder="Tous les profils" testId="filter-looking-for-profile" />
        </div>
      )}
      <Button variant="outline" onClick={() => onFiltersChange({ ...EMPTY_BAND_FILTERS })} className="rounded-full gap-2" data-testid="filter-reset">
        <X className="w-4 h-4" />Réinitialiser les filtres
      </Button>
    </div>
  );
};
