import { Link } from "react-router-dom";
import { ArrowLeft, Music } from "lucide-react";

export function formatApiErrorDetail(detail) {
  if (detail == null) return "Une erreur est survenue. Veuillez réessayer.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e))).join(" ");
  if (typeof detail.msg === "string") return detail.msg;
  return String(detail);
}

export const AuthShell = ({ children, testId }) => (
  <div className="min-h-screen bg-background flex flex-col" data-testid={testId}>
    <div className="p-6">
      <Link to="/auth" className="inline-flex items-center gap-2 text-muted-foreground hover:text-white transition-colors" data-testid="back-to-login-link">
        <ArrowLeft className="w-4 h-4" />
        <span>Retour à la connexion</span>
      </Link>
    </div>
    <div className="flex-1 flex items-center justify-center px-6 pb-16">
      <div className="w-full max-w-md space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
        <div className="w-16 h-16 rounded-full bg-primary/20 flex items-center justify-center neon-border">
          <Music className="w-8 h-8 text-primary" />
        </div>
        {children}
      </div>
    </div>
  </div>
);
