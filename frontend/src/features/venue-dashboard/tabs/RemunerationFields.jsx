import { Label } from "../../../components/ui/label";
import { Input } from "../../../components/ui/input";

const SHORTCUTS = [
  { label: "🎩 Au chapeau", value: "Au chapeau" },
  { label: "💬 À négocier en privé", value: "À négocier en privé" },
  { label: "🍻 Boisson offerte par personne", value: "Boisson offerte par personne" },
];
const METHODS = [
  { key: "facture", label: "Facture" },
  { key: "guso", label: "GUSO" },
  { key: "promotion", label: "🎁 Promotion" },
];
const MODES = [
  { key: "especes", label: "💵 Espèces" },
  { key: "cheque", label: "📝 Chèque" },
  { key: "virement", label: "🏦 Virement" },
];
export const ATTENDANCE_OPTIONS = ["< 20", "20-50", "50-100", "100-200", "200-500", "500+"];

const Pill = ({ active, onClick, children, testId, tone = "primary" }) => (
  <button
    type="button"
    onClick={onClick}
    data-testid={testId}
    className={`px-3 py-1.5 rounded-full border text-sm transition-colors ${active
      ? tone === "green" ? "bg-green-500/20 border-green-400 text-green-300" : "bg-primary/20 border-primary text-primary"
      : "bg-black/20 border-white/10 hover:border-primary/40"}`}
  >
    {children}
  </button>
);

export const methodOf = (f) => f.payment_method || (f.is_guso ? "guso" : null);

export const RemunerationFields = ({ planningForm: f, setPlanningForm: set }) => {
  const method = methodOf(f);
  const setMethod = (key) => {
    const next = method === key ? null : key;
    set({
      ...f,
      payment_method: next,
      is_guso: next === "guso",
      payment_mode: next === "facture" || next === "guso" ? f.payment_mode || null : null,
      payment: next === "promotion" ? null : f.payment,
    });
  };
  return (
    <div className="space-y-4 p-4 bg-green-500/5 rounded-lg border border-green-500/20" data-testid="planning-remuneration">
      <h4 className="font-semibold text-sm">💰 Rémunération</h4>
      {method !== "promotion" && (
        <div className="space-y-2">
          <Label>Cachet proposé</Label>
          <div className="flex flex-wrap gap-2">
            {SHORTCUTS.map((s) => (
              <Pill key={s.value} active={f.payment === s.value} testId={`planning-payment-${s.value.replace(/\s+/g, "-").toLowerCase()}`}
                onClick={() => set({ ...f, payment: f.payment === s.value ? "" : s.value })}>{s.label}</Pill>
            ))}
            <Pill active={false} testId="planning-payment-promotion" onClick={() => setMethod("promotion")}>🎁 Promotion artistes</Pill>
          </div>
          <Input
            placeholder="Ou saisissez un montant (ex: 200€)"
            value={f.payment || ""}
            onChange={(e) => set({ ...f, payment: e.target.value })}
            className="bg-black/20 border-white/10"
            data-testid="planning-payment-input"
          />
        </div>
      )}
      <div className="space-y-2">
        <Label>Type de revenu</Label>
        <div className="flex flex-wrap gap-2">
          {METHODS.map((m) => (
            <Pill key={m.key} active={method === m.key} tone={m.key === "promotion" ? "green" : "primary"}
              testId={`planning-method-${m.key}`} onClick={() => setMethod(m.key)}>{m.label}</Pill>
          ))}
        </div>
        {method === "guso" && (
          <p className="text-xs text-muted-foreground">GUSO : Guichet Unique du Spectacle Occasionnel — déclaration simplifiée pour particuliers/associations.</p>
        )}
        {method === "promotion" && (
          <p className="text-xs text-green-400">🎁 Concert gratuit / promotionnel — pas de rémunération artiste, pas de mode de paiement.</p>
        )}
      </div>
      {(method === "facture" || method === "guso") && (
        <div className="space-y-2">
          <Label>Mode de paiement *</Label>
          <div className="flex flex-wrap gap-2">
            {MODES.map((m) => (
              <Pill key={m.key} active={f.payment_mode === m.key} testId={`planning-mode-${m.key}`}
                onClick={() => set({ ...f, payment_mode: f.payment_mode === m.key ? null : m.key })}>{m.label}</Pill>
            ))}
          </div>
          {!f.payment_mode && (
            <p className="text-xs text-amber-400" data-testid="planning-mode-required">⚠️ Le mode de paiement est obligatoire avec Facture ou GUSO.</p>
          )}
        </div>
      )}
    </div>
  );
};

export const AttendanceField = ({ planningForm: f, setPlanningForm: set }) => {
  const legacy = f.expected_attendance && !ATTENDANCE_OPTIONS.includes(f.expected_attendance) ? f.expected_attendance : null;
  return (
    <div className="space-y-2 p-4 bg-black/10 rounded-lg border border-white/10" data-testid="planning-attendance">
      <h4 className="font-semibold text-sm">👥 Public attendu</h4>
      <Label>Affluence estimée</Label>
      <div className="flex flex-wrap gap-2">
        {ATTENDANCE_OPTIONS.map((o) => (
          <Pill key={o} active={f.expected_attendance === o} testId={`planning-attendance-${o === "< 20" ? "lt20" : o.replace(/[^0-9a-z+]+/gi, "")}`}
            onClick={() => set({ ...f, expected_attendance: f.expected_attendance === o ? null : o })}>{o}</Pill>
        ))}
      </div>
      {legacy && <p className="text-xs text-muted-foreground">Valeur actuelle : {legacy}</p>}
    </div>
  );
};
