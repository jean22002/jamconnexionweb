import { Label } from "./ui/label";
import { Input } from "./ui/input";

const todayIso = () => new Date().toISOString().slice(0, 10);

export const BirthDateField = ({ value, onChange, isVenue = false, testId = "input-birth-date" }) => (
  <div className="space-y-2">
    <Label htmlFor="birth_date">{isVenue ? "Date de naissance du représentant *" : "Date de naissance *"}</Label>
    <Input
      id="birth_date"
      type="date"
      value={value}
      max={todayIso()}
      min="1900-01-01"
      onChange={(e) => onChange(e.target.value)}
      required
      className="bg-black/20 border-white/10"
      data-testid={testId}
    />
    <p className="text-xs text-muted-foreground">
      {isVenue
        ? "Le représentant doit être majeur. Confidentielle : jamais affichée sur votre profil."
        : "15 ans minimum · abonnement réservé aux majeurs. Confidentielle : jamais affichée sur votre profil."}
    </p>
  </div>
);

export const ageFromIso = (iso) => {
  if (!iso) return null;
  const [y, m, d] = iso.split("-").map(Number);
  const now = new Date();
  return now.getFullYear() - y - ((now.getMonth() + 1 < m || (now.getMonth() + 1 === m && now.getDate() < d)) ? 1 : 0);
};
