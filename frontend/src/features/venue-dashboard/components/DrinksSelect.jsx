import { Label } from "../../../components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";

// Menu déroulant « boissons offertes par personne » (même logique que les appels à candidatures)
export const DrinksSelect = ({ form, setForm, withTbd = true, testId = "catering-drinks-select" }) => (
  <div className="space-y-2">
    <Label>Boissons offertes par personne</Label>
    <Select
      value={withTbd && form.catering_drinks_tbd ? "tbd" : String(form.catering_drinks || 0)}
      onValueChange={(v) => setForm({ ...form, ...(withTbd ? { catering_drinks_tbd: v === "tbd" } : {}), catering_drinks: v === "tbd" ? 0 : Number(v) })}
    >
      <SelectTrigger className="bg-black/20 border-white/10" data-testid={testId}><SelectValue /></SelectTrigger>
      <SelectContent>
        {withTbd && <SelectItem value="tbd">À définir</SelectItem>}
        <SelectItem value="0">Aucune</SelectItem>
        {[1, 2, 3, 4, 5, 6].map((n) => (
          <SelectItem key={n} value={String(n)} data-testid={`${testId}-${n}`}>{n} boisson{n > 1 ? "s" : ""} par personne</SelectItem>
        ))}
      </SelectContent>
    </Select>
  </div>
);
