import { useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../../../components/ui/dialog";
import { Button } from "../../../components/ui/button";
import { Input } from "../../../components/ui/input";
import { Label } from "../../../components/ui/label";
import { Textarea } from "../../../components/ui/textarea";
import { Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger, SelectValue } from "../../../components/ui/select";
import { DEPARTEMENTS_FRANCE } from "../../../data/france-locations";
import { MUSIC_STYLES_LIST } from "../../../data/music-styles";
import { AD_PROFILE_GROUPS, AD_JOIN_TYPES, AD_LEVELS } from "../../../data/musician-ads";

const EMPTY = { profile: "", profile_other: "", join_types: [], styles: [], level: "", title: "", description: "", department: "", city: "" };

function Chips({ options, value, onToggle, testId }) {
  return (
    <div className="flex flex-wrap gap-1.5" data-testid={testId}>
      {options.map(([v, l]) => (
        <button key={v} type="button" onClick={() => onToggle(v)} data-testid={`${testId}-${v}`}
          className={`px-3 py-1 rounded-full text-xs border transition-colors ${value.includes(v) ? "bg-primary text-white border-primary" : "border-white/15 hover:bg-white/10"}`}>
          {l}
        </button>
      ))}
    </div>
  );
}

export function ProfileSelect({ value, onChange, testId, allLabel }) {
  return (
    <Select value={value || undefined} onValueChange={onChange}>
      <SelectTrigger className="bg-black/20 border-white/10" data-testid={testId}><SelectValue placeholder="Choisir" /></SelectTrigger>
      <SelectContent className="bg-background border-white/10 max-h-[320px]">
        {allLabel && <SelectItem value="__all__">{allLabel}</SelectItem>}
        {Object.entries(AD_PROFILE_GROUPS).map(([g, items]) => (
          <SelectGroup key={g}>
            <SelectLabel className="text-xs text-primary">{g}</SelectLabel>
            {items.map((p) => <SelectItem key={p} value={p}>{p}</SelectItem>)}
          </SelectGroup>
        ))}
      </SelectContent>
    </Select>
  );
}

export default function MusicianAdForm({ open, initial, onClose, onSubmit }) {
  const [f, setF] = useState({ ...EMPTY, ...(initial || {}) });
  const set = (k) => (v) => setF((p) => ({ ...p, [k]: v?.target ? v.target.value : v }));
  const toggle = (k, max) => (v) => setF((p) => {
    const has = p[k].includes(v);
    if (!has && max && p[k].length >= max) return p;
    return { ...p, [k]: has ? p[k].filter((x) => x !== v) : [...p[k], v] };
  });
  const depts = DEPARTEMENTS_FRANCE.map((d) => [d.code, `${d.code} - ${d.nom}`]);

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="glassmorphism border-white/10 max-w-lg max-h-[90vh] overflow-y-auto" data-testid="musician-ad-form">
        <DialogHeader><DialogTitle>{initial?.id ? "Modifier l'annonce" : "Nouvelle annonce « Musicien dispo »"}</DialogTitle></DialogHeader>
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1"><Label>Je suis</Label><ProfileSelect value={f.profile} onChange={set("profile")} testId="musician-ad-form-profile" /></div>
          <div className="space-y-1">
            <Label>Niveau (facultatif)</Label>
            <Select value={f.level || undefined} onValueChange={set("level")}>
              <SelectTrigger className="bg-black/20 border-white/10" data-testid="musician-ad-form-level"><SelectValue placeholder="Choisir" /></SelectTrigger>
              <SelectContent className="bg-background border-white/10">{Object.entries(AD_LEVELS).map(([v, l]) => <SelectItem key={v} value={v}>{l}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          {f.profile === "Autre" && (
            <div className="space-y-1 col-span-2"><Label>Précisez</Label><Input value={f.profile_other || ""} onChange={set("profile_other")} data-testid="musician-ad-form-profile-other" /></div>
          )}
        </div>
        <div className="space-y-1"><Label>Je cherche à intégrer</Label><Chips options={Object.entries(AD_JOIN_TYPES)} value={f.join_types} onToggle={toggle("join_types")} testId="musician-ad-form-join" /></div>
        <div className="space-y-1">
          <Label>Styles ({f.styles.length}/5)</Label>
          <div className="max-h-36 overflow-y-auto pr-1"><Chips options={MUSIC_STYLES_LIST.map((s) => [s, s])} value={f.styles} onToggle={toggle("styles", 5)} testId="musician-ad-form-styles" /></div>
        </div>
        <div className="space-y-1"><Label>Titre ({f.title.length}/80)</Label><Input maxLength={80} value={f.title} onChange={set("title")} placeholder="Ex. : Bassiste funk dispo pour groupe" data-testid="musician-ad-form-title" /></div>
        <div className="space-y-1"><Label>Présentation ({(f.description || "").length}/1000)</Label><Textarea maxLength={1000} rows={4} value={f.description || ""} onChange={set("description")} placeholder="Ton expérience, tes influences, tes disponibilités…" data-testid="musician-ad-form-description" /></div>
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1">
            <Label>Département</Label>
            <Select value={f.department || undefined} onValueChange={set("department")}>
              <SelectTrigger className="bg-black/20 border-white/10" data-testid="musician-ad-form-department"><SelectValue placeholder="Choisir" /></SelectTrigger>
              <SelectContent className="bg-background border-white/10 max-h-[300px]">{depts.map(([v, l]) => <SelectItem key={v} value={v}>{l}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          <div className="space-y-1"><Label>Ville</Label><Input value={f.city || ""} onChange={set("city")} data-testid="musician-ad-form-city" /></div>
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="outline" className="rounded-full" onClick={onClose} data-testid="musician-ad-form-cancel">Annuler</Button>
          <Button className="rounded-full" onClick={() => onSubmit({ ...f, level: f.level || null })} data-testid="musician-ad-form-submit">{initial?.id ? "Enregistrer" : "Publier (6 mois)"}</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
