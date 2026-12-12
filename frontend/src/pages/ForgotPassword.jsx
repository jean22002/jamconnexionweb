import { useState } from "react";
import axios from "axios";
import { Loader2, MailCheck } from "lucide-react";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { AuthShell, formatApiErrorDetail } from "../components/AuthShell";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      await axios.post(`${API}/auth/forgot-password`, { email });
      setSent(true);
    } catch (err) {
      setError(formatApiErrorDetail(err.response?.data?.detail) || err.message);
    } finally {
      setLoading(false);
    }
  };

  if (sent) {
    return (
      <AuthShell testId="forgot-password-page">
        <MailCheck className="w-10 h-10 text-green-500" />
        <h1 className="font-heading font-bold text-3xl" data-testid="forgot-password-sent">Vérifiez votre boîte mail</h1>
        <p className="text-muted-foreground">
          Si un compte existe avec <strong className="text-white">{email}</strong>, vous allez recevoir un lien pour choisir un nouveau mot de passe. Il est valable 1 heure.
        </p>
        <p className="text-sm text-muted-foreground">Pensez à regarder dans vos courriers indésirables.</p>
      </AuthShell>
    );
  }

  return (
    <AuthShell testId="forgot-password-page">
      <div>
        <h1 className="font-heading font-bold text-3xl mb-2">Mot de passe oublié</h1>
        <p className="text-muted-foreground">Indiquez l'email de votre compte, nous vous envoyons un lien pour choisir un nouveau mot de passe.</p>
      </div>
      <form onSubmit={submit} className="space-y-5">
        <div className="space-y-2">
          <Label htmlFor="forgot-email">Email</Label>
          <Input id="forgot-email" type="email" required placeholder="votre@email.com" value={email}
            onChange={(e) => setEmail(e.target.value)} className="h-12 bg-black/20 border-white/10 focus:border-primary/50"
            data-testid="forgot-password-email-input" />
        </div>
        {error && <p className="text-sm text-red-500" data-testid="forgot-password-error">{error}</p>}
        <Button type="submit" disabled={loading} className="w-full h-12 rounded-full font-heading font-semibold" data-testid="forgot-password-submit-btn">
          {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : "Recevoir le lien"}
        </Button>
      </form>
    </AuthShell>
  );
}
