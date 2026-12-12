import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import axios from "axios";
import { Loader2, Mail } from "lucide-react";
import { Button } from "../components/ui/button";
import { AuthShell, formatApiErrorDetail } from "../components/AuthShell";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function CheckEmail() {
  const [params] = useSearchParams();
  const email = params.get("email") || "";
  const fromLogin = params.get("from") === "login";
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState("");

  const resend = async () => {
    setLoading(true);
    setMsg("");
    try {
      await axios.post(`${API}/auth/resend-verification`, null, { params: { email } });
      setMsg("Un nouvel email de confirmation vient d'être envoyé.");
    } catch (err) {
      setMsg(formatApiErrorDetail(err.response?.data?.detail) || err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell testId="check-email-page">
      <Mail className="w-10 h-10 text-primary" />
      <h1 className="font-heading font-bold text-3xl" data-testid="check-email-title">
        {fromLogin ? "Email pas encore confirmé" : "Confirmez votre email"}
      </h1>
      <p className="text-muted-foreground">
        Nous avons envoyé un email {email && <>à <strong className="text-white" data-testid="check-email-address">{email}</strong></>}.
        Cliquez sur le bouton de confirmation qu'il contient pour activer votre compte Jam Connexion.
      </p>
      <div className="rounded-xl border border-orange-500/30 bg-orange-500/10 p-4 text-sm text-orange-200" data-testid="check-email-deadline">
        Vous avez <strong>48 heures</strong> pour confirmer. Passé ce délai, le compte non confirmé est supprimé automatiquement.
      </div>
      <p className="text-sm text-muted-foreground">Rien reçu ? Regardez dans vos courriers indésirables, ou renvoyez l'email.</p>
      {email && (
        <Button onClick={resend} disabled={loading} variant="outline" className="w-full h-12 rounded-full" data-testid="check-email-resend-btn">
          {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : "Renvoyer l'email de confirmation"}
        </Button>
      )}
      {msg && <p className="text-sm text-muted-foreground" data-testid="check-email-resend-message">{msg}</p>}
    </AuthShell>
  );
}
