import { useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../../../components/ui/dialog";
import { Button } from "../../../components/ui/button";
import { Input } from "../../../components/ui/input";
import { Label } from "../../../components/ui/label";
import { Textarea } from "../../../components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";

export const MANUAL_TYPES = { concert: "Concert", spectacle: "Spectacle", repetition: "Répétition", autre: "Autre" };

export default function BandManualEventForm({ initial, onClose, onSubmit }) {
  const [f, setF] = useState({ type: "concert", title: "", venue_name: "", city: "", time: "", end_time: "", description: "", ...initial });
  const set = (k) => (e) => setF((p) => ({ ...p, [k]: e?.target ? e.target.value : e }));
  const field = (k, label, props = {}) => (
    <div className="space-y-1"><Label>{label}</Label><Input value={f[k] || ""} onChange={set(k)} data-testid={`band-event-${k}`} {...props} /></div>
  );
  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent className="glassmorphism border-white/10 max-w-lg" data-testid="band-event-form">
        <DialogHeader><DialogTitle>{initial?.id ? "Modifier l'événement" : "Ajouter un événement"}</DialogTitle></DialogHeader>
        <p className="text-xs text-muted-foreground">Pour un concert organisé hors Jam Connexion. Les membres du groupe sont prévenus.</p>
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1"><Label>Date</Label><Input type="date" value={f.date || ""} onChange={set("date")} data-testid="band-event-date" /></div>
          <div className="space-y-1">
            <Label>Type</Label>
            <Select value={f.type} onValueChange={set("type")}>
              <SelectTrigger className="bg-black/20 border-white/10" data-testid="band-event-type"><SelectValue /></SelectTrigger>
              <SelectContent className="bg-background border-white/10">
                {Object.entries(MANUAL_TYPES).map(([v, l]) => <SelectItem key={v} value={v}>{l}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
        </div>
        {field("title", "Titre", { maxLength: 100, placeholder: "Concert au bar de l'Écluse" })}
        <div className="grid grid-cols-2 gap-3">
          {field("venue_name", "Lieu")}
          {field("city", "Ville")}
          {field("time", "Début", { type: "time" })}
          {field("end_time", "Fin", { type: "time" })}
        </div>
        <div className="space-y-1"><Label>Description</Label><Textarea rows={3} maxLength={1000} value={f.description || ""} onChange={set("description")} data-testid="band-event-description" /></div>
        <div className="flex justify-end gap-2">
          <Button variant="outline" className="rounded-full" onClick={onClose} data-testid="band-event-cancel">Annuler</Button>
          <Button className="rounded-full" disabled={!f.date || !f.title?.trim()} onClick={() => onSubmit(f)} data-testid="band-event-submit">Enregistrer</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
