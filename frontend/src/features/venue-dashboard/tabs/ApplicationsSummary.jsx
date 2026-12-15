import { Mail, Megaphone, Plus } from "lucide-react";

// Build 278 — En-tête « Candidatures reçues » aligné sur l'app (en attente · total · créneaux à venir)
export default function ApplicationsSummary({ applications, planningSlots, onCreate }) {
  const today = new Date().toISOString().slice(0, 10);
  const upcoming = (applications || []).filter((a) => (a.slot_date || "") >= today);
  const pending = upcoming.filter((a) => a.status === "pending").length;
  const slots = (planningSlots || []).filter((s) => (s.date || "") >= today).length;
  return (
    <div className="glassmorphism rounded-2xl p-6 space-y-5" data-testid="applications-summary">
      <div className="flex items-center gap-4">
        <div className="w-14 h-14 rounded-full bg-cyan-500/10 flex items-center justify-center"><Mail className="w-6 h-6 text-cyan-400" /></div>
        <div>
          <h2 className="font-heading font-semibold text-xl">Candidatures reçues</h2>
          <p className="text-sm text-muted-foreground" data-testid="applications-summary-counts">
            {pending} en attente · {upcoming.length} total · {slots} créneau{slots > 1 ? "x" : "(x)"}
          </p>
        </div>
      </div>
      <button type="button" onClick={onCreate} data-testid="applications-create-call"
        className="w-full flex items-center justify-between gap-3 px-5 py-3 rounded-xl bg-pink-500 hover:bg-pink-600 transition-colors font-semibold text-white">
        <Megaphone className="w-5 h-5" /> Créer un appel à candidatures <Plus className="w-5 h-5" />
      </button>
    </div>
  );
}
