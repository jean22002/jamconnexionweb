import { useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../../../components/ui/dialog";
import { Button } from "../../../components/ui/button";
import { Input } from "../../../components/ui/input";
import { Label } from "../../../components/ui/label";
import { Textarea } from "../../../components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";
import { DEPARTEMENTS_FRANCE } from "../../../data/france-locations";
import { GEAR_TYPES, GEAR_CATEGORIES, GEAR_SUBCATEGORIES, GEAR_CONDITIONS, GEAR_PRICE_MODES } from "../../../data/gear-ads";

const EMPTY = { type: "sell", category: "instrument", subcategory: "", subcategory_other: "", title: "", description: "", price: "", price_mode: "negotiable", condition: "good", department: "", city: "" };

function Pick({ label, value, onChange, options, testId }) {
  return (
    <div className="space-y-1">
      <Label>{label}</Label>
      <Select value={value || undefined} onValueChange={onChange}>
        <SelectTrigger className="bg-black/20 border-white/10" data-testid={testId}><SelectValue placeholder="Choisir" /></SelectTrigger>
        <SelectContent className="bg-background border-white/10 max-h-[300px]">
          {Object.entries(options).map(([v, l]) => <SelectItem key={v} value={v}>{l}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  );
}

export default function GearAdForm({ open, initial, onClose, onSubmit }) {
  const [f, setF] = useState({ ...EMPTY, ...(initial || {}), price: initial?.price ?? "" });
  const set = (k) => (v) => setF((p) => ({ ...p, [k]: v?.target ? v.target.value : v, ...(k === "category" ? { subcategory: "" } : {}) }));
  const subs = Object.fromEntries(GEAR_SUBCATEGORIES[f.category].map((s) => [s, s]));
  const depts = Object.fromEntries(DEPARTEMENTS_FRANCE.map((d) => [d.code, `${d.code} - ${d.nom}`]));
  const submit = () => onSubmit({ ...f, price: f.price_mode === "none" || f.price === "" ? null : Number(f.price), condition: f.type === "sell" ? f.condition : null });

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="glassmorphism border-white/10 max-w-lg max-h-[90vh] overflow-y-auto" data-testid="gear-ad-form">
        <DialogHeader><DialogTitle>{initial?.id ? "Modifier l'annonce" : "Nouvelle annonce matos"}</DialogTitle></DialogHeader>
        <div className="grid grid-cols-2 gap-3">
          <Pick label="Type" value={f.type} onChange={set("type")} options={GEAR_TYPES} testId="gear-form-type" />
          <Pick label="Catégorie" value={f.category} onChange={set("category")} options={GEAR_CATEGORIES} testId="gear-form-category" />
          <Pick label="Sous-catégorie" value={f.subcategory} onChange={set("subcategory")} options={subs} testId="gear-form-subcategory" />
          {f.subcategory === "Autre" && (
            <div className="space-y-1"><Label>Précisez</Label><Input value={f.subcategory_other || ""} onChange={set("subcategory_other")} data-testid="gear-form-subcategory-other" /></div>
          )}
        </div>
        <div className="space-y-1"><Label>Titre ({f.title.length}/80)</Label><Input maxLength={80} value={f.title} onChange={set("title")} data-testid="gear-form-title" /></div>
        <div className="space-y-1"><Label>Description ({(f.description || "").length}/1000)</Label><Textarea maxLength={1000} rows={4} value={f.description || ""} onChange={set("description")} data-testid="gear-form-description" /></div>
        <div className="grid grid-cols-2 gap-3">
          <Pick label="Prix" value={f.price_mode} onChange={set("price_mode")} options={GEAR_PRICE_MODES} testId="gear-form-price-mode" />
          {f.price_mode !== "none" && (
            <div className="space-y-1"><Label>Montant (€)</Label><Input type="number" min="0" value={f.price} onChange={set("price")} data-testid="gear-form-price" /></div>
          )}
          {f.type === "sell" && <Pick label="État" value={f.condition} onChange={set("condition")} options={GEAR_CONDITIONS} testId="gear-form-condition" />}
          <Pick label="Département" value={f.department} onChange={set("department")} options={depts} testId="gear-form-department" />
          <div className="space-y-1"><Label>Ville</Label><Input value={f.city || ""} onChange={set("city")} data-testid="gear-form-city" /></div>
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="outline" className="rounded-full" onClick={onClose} data-testid="gear-form-cancel">Annuler</Button>
          <Button className="rounded-full" onClick={submit} data-testid="gear-form-submit">{initial?.id ? "Enregistrer" : "Publier (6 mois)"}</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
