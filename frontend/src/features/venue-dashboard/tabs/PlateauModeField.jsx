import { Label } from "../../../components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";
import { MUSIC_STYLES_LIST } from "../../../data/music-styles";

const MODES = [
  { key: "none", label: "Artistes uniquement", hint: "Pas de plateau" },
  { key: "open", label: "Ouvert aux plateaux", hint: "Artistes et plateaux" },
  { key: "only", label: "Plateau uniquement", hint: "Seuls les plateaux candidatent" },
];

const modeOf = (f) => (f.plateau_only ? "only" : f.accepts_plateaus ? "open" : "none");

export const PlateauModeField = ({ planningForm, setPlanningForm }) => {
  const mode = modeOf(planningForm);
  const setMode = (key) => setPlanningForm({
    ...planningForm,
    accepts_plateaus: key !== "none",
    plateau_only: key === "only",
    plateau_bands_count: key === "only" ? (planningForm.plateau_bands_count || 2) : null,
    plateau_style: key === "only" ? (planningForm.plateau_style || (planningForm.music_styles || [])[0] || null) : null,
    num_bands_needed: key === "only" ? 1 : planningForm.num_bands_needed,
  });
  return (
    <div className="space-y-3 p-4 bg-amber-500/5 rounded-lg border border-amber-500/30" data-testid="planning-plateau-mode">
      <Label>🎸 Plateaux</Label>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
        {MODES.map((m) => (
          <button
            key={m.key}
            type="button"
            onClick={() => setMode(m.key)}
            data-testid={`planning-plateau-mode-${m.key}`}
            className={`text-left px-3 py-2 rounded-lg border transition-colors ${mode === m.key ? "bg-amber-500/20 border-amber-400 text-amber-200" : "bg-black/20 border-white/10 hover:border-amber-500/40"}`}
          >
            <span className="block text-sm font-semibold">{m.label}</span>
            <span className="block text-xs text-muted-foreground">{m.hint}</span>
          </button>
        ))}
      </div>
      {mode === "only" && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
          <div className="space-y-1.5">
            <Label className="text-xs">Nombre de groupes dans le plateau</Label>
            <Select value={String(planningForm.plateau_bands_count || 2)} onValueChange={(v) => setPlanningForm({ ...planningForm, plateau_bands_count: Number(v) })}>
              <SelectTrigger className="bg-black/20 border-white/10" data-testid="planning-plateau-bands-count"><SelectValue /></SelectTrigger>
              <SelectContent>
                {[2, 3, 4, 5, 6].map((n) => <SelectItem key={n} value={String(n)}>{n} groupes</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label className="text-xs">Style du plateau</Label>
            <Select value={planningForm.plateau_style || "all"} onValueChange={(v) => setPlanningForm({ ...planningForm, plateau_style: v === "all" ? null : v })}>
              <SelectTrigger className="bg-black/20 border-white/10" data-testid="planning-plateau-style"><SelectValue /></SelectTrigger>
              <SelectContent className="max-h-[300px]">
                <SelectItem value="all">Tous styles</SelectItem>
                {MUSIC_STYLES_LIST.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
        </div>
      )}
    </div>
  );
};
