import { useMemo, useState } from "react";
import { ChevronDown, ChevronUp, History } from "lucide-react";

const STATUS = {
  pending: ["Sans réponse", "bg-yellow-500/20 text-yellow-300"],
  accepted: ["Acceptée", "bg-green-500/20 text-green-300"],
  rejected: ["Refusée", "bg-red-500/20 text-red-300"],
  cancelled: ["Annulée", "bg-white/10 text-muted-foreground"],
};

// Build 277 — Candidatures sur des créneaux passés : consultation seule (aucune action possible)
export default function PastApplicationsSection({ applications }) {
  const [open, setOpen] = useState(false);
  const past = useMemo(() => {
    const today = new Date().toISOString().slice(0, 10);
    return (applications || [])
      .filter((a) => a.slot_date && a.slot_date < today)
      .sort((a, b) => (b.slot_date || "").localeCompare(a.slot_date || ""));
  }, [applications]);

  if (past.length === 0) return null;
  return (
    <div className="glassmorphism rounded-2xl p-6" data-testid="past-applications-section">
      <button type="button" onClick={() => setOpen(!open)} className="w-full flex items-center justify-between gap-3" data-testid="past-applications-toggle">
        <h2 className="font-heading font-semibold text-xl flex items-center gap-2">
          <History className="w-5 h-5 text-primary" /> Candidatures passées ({past.length})
        </h2>
        {open ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
      </button>
      {open && (
        <>
          <p className="text-xs text-muted-foreground mt-2 mb-4">Consultation seule : ces dates sont passées, les candidatures ne peuvent plus être modifiées.</p>
          <div className="space-y-2" data-testid="past-applications-list">
            {past.map((a) => {
              const [label, cls] = STATUS[a.status] || [a.status, "bg-white/10"];
              return (
                <div key={a.id} className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-xl bg-black/20 border border-white/5" data-testid={`past-application-${a.id}`}>
                  <div className="min-w-0">
                    <p className="font-semibold truncate">{a.band_name || a.musician_pseudo || a.musician_name || "Artiste"}</p>
                    <p className="text-xs text-muted-foreground">
                      {new Date(a.slot_date).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "long", year: "numeric" })}
                      {a.slot_start_time ? ` · ${a.slot_start_time}` : ""}
                      {a.musician_city ? ` · ${a.musician_city}` : ""}
                    </p>
                  </div>
                  <span className={`px-2.5 py-1 rounded-full text-xs ${cls}`}>{label}</span>
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
