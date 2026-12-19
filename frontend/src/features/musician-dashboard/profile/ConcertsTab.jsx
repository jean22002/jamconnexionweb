import { useState } from "react";
import { format, parseISO, isValid } from "date-fns";
import { fr } from "date-fns/locale";
import { CalendarDays, MapPin, Plus, X, Lock } from "lucide-react";
import { toast } from "sonner";
import { Label } from "../../../components/ui/label";
import { Input } from "../../../components/ui/input";
import { Button } from "../../../components/ui/button";
import { Calendar } from "../../../components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "../../../components/ui/popover";
import { CityAutocomplete } from "../../../components/CityAutocomplete";

const EMPTY = { date: null, venue_name: "", city: "", department: "", region: "", description: "" };
const isManual = (c) => typeof c === "string" || !c.source || c.source === "manual";
const fmt = (d) => {
  const p = d ? parseISO(d) : null;
  return p && isValid(p) ? format(p, "EEEE d MMMM yyyy", { locale: fr }) : d;
};

// Build 320c — concert manuel : date au calendrier, établissement, ville ; affiché comme les concerts automatiques
export default function ConcertsTab({ profileForm, setProfileForm }) {
  const [draft, setDraft] = useState(EMPTY);
  const [open, setOpen] = useState(false);
  const concerts = profileForm.concerts || [];

  const addConcert = () => {
    if (!draft.date || !draft.venue_name.trim() || !draft.city) {
      toast.error("Date, établissement et ville sont obligatoires");
      return;
    }
    const concert = {
      id: crypto.randomUUID(),
      date: format(draft.date, "yyyy-MM-dd"),
      venue_name: draft.venue_name.trim(),
      city: draft.city,
      department: draft.department,
      region: draft.region,
      description: draft.description.trim() || null,
      source: "manual",
    };
    setProfileForm({ ...profileForm, concerts: [...concerts, concert] });
    setDraft(EMPTY);
    toast.success("Concert ajouté — pensez à sauvegarder");
  };

  const removeConcert = (concert) =>
    setProfileForm({ ...profileForm, concerts: concerts.filter((c) => c !== concert) });

  const sorted = [...concerts].sort((a, b) => String(b?.date || "").localeCompare(String(a?.date || "")));

  return (
    <div className="space-y-6">
      <div className="space-y-3 p-4 rounded-xl border border-white/10 bg-black/20" data-testid="manual-concert-form">
        <Label className="text-base">Ajouter un concert</Label>
        <Popover open={open} onOpenChange={setOpen}>
          <PopoverTrigger asChild>
            <Button type="button" variant="outline" className="w-full justify-start gap-2 border-white/10 bg-black/20" data-testid="manual-concert-date-btn">
              <CalendarDays className="w-4 h-4" />
              {draft.date ? format(draft.date, "EEEE d MMMM yyyy", { locale: fr }) : "Choisir la date"}
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-auto p-0" align="start">
            <Calendar mode="single" locale={fr} selected={draft.date} onSelect={(d) => { setDraft({ ...draft, date: d }); setOpen(false); }} initialFocus data-testid="manual-concert-calendar" />
          </PopoverContent>
        </Popover>
        <Input
          placeholder="Nom de l'établissement"
          value={draft.venue_name}
          onChange={(e) => setDraft({ ...draft, venue_name: e.target.value })}
          className="bg-black/20 border-white/10"
          data-testid="manual-concert-venue-input"
        />
        <CityAutocomplete
          value={draft.city}
          label="Ville"
          onSelect={(c) => setDraft({ ...draft, city: c.city, department: c.department, region: c.region })}
        />
        <Input
          placeholder="Description (facultatif)"
          value={draft.description}
          onChange={(e) => setDraft({ ...draft, description: e.target.value })}
          className="bg-black/20 border-white/10"
          data-testid="manual-concert-description-input"
        />
        <Button type="button" onClick={addConcert} className="w-full rounded-full gap-2" data-testid="manual-concert-add-btn">
          <Plus className="w-4 h-4" /> Ajouter le concert
        </Button>
      </div>

      <div className="space-y-2" data-testid="concerts-list">
        <Label>Concerts passés / Références ({concerts.length})</Label>
        {sorted.length === 0 && <p className="text-sm text-muted-foreground">Aucun concert pour l'instant.</p>}
        {sorted.map((c, i) => (
          <div key={c?.id || i} className="flex items-start gap-3 p-3 bg-black/20 rounded-lg border border-white/10" data-testid={`concert-item-${i}`}>
            <CalendarDays className="w-4 h-4 mt-0.5 text-primary shrink-0" />
            <div className="flex-1 text-sm">
              {typeof c === "string" ? c : (
                <>
                  <span className="font-semibold capitalize">{fmt(c.date)}</span>
                  {c.start_time && <span className="text-muted-foreground"> · {c.start_time}</span>}
                  {c.venue_name && <span className="block">{c.venue_name}</span>}
                  {c.city && <span className="flex items-center gap-1 text-xs text-muted-foreground"><MapPin className="w-3 h-3" />{c.city}{c.department && ` (${c.department})`}</span>}
                  {c.event_kind === "karaoke" && <span className="text-xs text-primary">Karaoké</span>}
                  {c.event_kind === "spectacle" && <span className="text-xs text-primary">Spectacle</span>}
                  {c.description && <span className="block text-xs text-gray-400 mt-1">{c.description}</span>}
                  <span className="text-[10px] uppercase tracking-wide text-muted-foreground">{isManual(c) ? "Ajouté manuellement" : "Via Jam Connexion"}</span>
                </>
              )}
            </div>
            {isManual(c) ? (
              <button type="button" onClick={() => removeConcert(c)} className="hover:text-red-500" aria-label="Retirer ce concert" data-testid={`concert-remove-${i}`}>
                <X className="w-4 h-4" />
              </button>
            ) : (
              <Lock className="w-4 h-4 text-muted-foreground" aria-label="Concert lié au planning de l'établissement" />
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
