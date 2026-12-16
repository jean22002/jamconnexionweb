import { Music, Disc3, Mic, Sparkles } from "lucide-react";
import { Label } from "./ui/label";

export const ARTIST_TYPES = [
  { value: "Musicien", icon: Music, hint: "Musicien, chanteur, groupe" },
  { value: "DJ", icon: Disc3, hint: "Sets, mix, soirées" },
  { value: "Animateur karaoké", icon: Mic, hint: "Animation karaoké" },
  { value: "Artiste spectacle", icon: Sparkles, hint: "Humour, magie, cirque…" },
];

export const ArtistTypePicker = ({ value, onChange, testIdPrefix = "artist-type" }) => (
  <div className="space-y-2" data-testid={`${testIdPrefix}-picker`}>
    <Label>Je suis *</Label>
    <div className="grid grid-cols-2 gap-2">
      {ARTIST_TYPES.map(({ value: v, icon: Icon, hint }) => {
        const active = value === v;
        return (
          <button
            type="button"
            key={v}
            onClick={() => onChange(v)}
            data-testid={`${testIdPrefix}-${v.toLowerCase().replace(/\s+/g, "-")}`}
            className={`flex items-start gap-2 rounded-xl border p-3 text-left transition-colors ${
              active ? "border-primary bg-primary/15" : "border-white/10 bg-black/20 hover:border-white/30"
            }`}
          >
            <Icon className={`w-4 h-4 mt-0.5 shrink-0 ${active ? "text-primary" : "text-muted-foreground"}`} />
            <span>
              <span className="block text-sm font-medium">{v}</span>
              <span className="block text-xs text-muted-foreground">{hint}</span>
            </span>
          </button>
        );
      })}
    </div>
  </div>
);
