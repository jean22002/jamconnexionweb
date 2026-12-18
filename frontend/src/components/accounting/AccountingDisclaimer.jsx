import { Info } from "lucide-react";

// Build 309 — la comptabilité Jam Connexion est un outil de suivi, pas un document légal
export const AccountingDisclaimer = ({ className = "" }) => (
  <div
    className={`flex items-start gap-3 p-3 rounded-xl bg-amber-500/10 border border-amber-500/25 text-sm ${className}`}
    data-testid="accounting-disclaimer"
  >
    <Info className="w-4 h-4 mt-0.5 shrink-0 text-amber-300" />
    <p className="text-amber-100/90">
      <strong>À titre informatif.</strong> Cet espace vous aide à suivre vos événements, paiements et factures,
      mais il ne remplace ni une comptabilité officielle ni un logiciel de facturation conforme. Conservez toujours
      une copie de vos factures et justificatifs de votre côté, et rapprochez-vous de votre comptable pour vos
      déclarations.
    </p>
  </div>
);
