import { useState } from "react";
import { PasswordInput } from "../components/ui/password-input";
import { Link, useSearchParams } from "react-router-dom";
import axios from "axios";
import { CheckCircle, Loader2 } from "lucide-react";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { AuthShell, formatApiErrorDetail } from "../components/AuthShell";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function ResetPassword() {
  const [params] = useSearchParams();
  const token = params.get("token") || "";
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [loading, setLoading] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (password.length < 6) return setError("Le mot de passe doit contenir au moins 6 caractères");
    if (password !== confirm) return setError("Les mots de passe ne correspondent pas");
    setLoading(true);
    try {
      await axios.post(`${API}/auth/reset-password`, { token, password });
      setDone(true);
    } catch (err) {
      setError(formatApiErrorDetail(err.response?.data?.detail) || err.message);
    } finally {
      setLoading(false);
    }
  };

  if (done) {
    return (
      <AuthShell testId="reset-password-page">
        <CheckCircle className="w-10 h-10 text-green-500" />
        <h1 className="font-heading font-bold text-3xl" data-testid="reset-password-success">Mot de passe modifié</h1>
        <p className="text-muted-foreground">Vous pouvez maintenant vous connecter avec votre nouveau mot de passe.</p>
        <Link to="/auth"><Button className="w-full h-12 rounded-full" data-testid="reset-password-login-btn">Se connecter</Button></Link>
      </AuthShell>
    );
  }

  return (
    <AuthShell testId="reset-password-page">
      <div>
        <h1 className="font-heading font-bold text-3xl mb-2">Nouveau mot de passe</h1>
        <p className="text-muted-foreground">Choisissez un nouveau mot de passe pour votre compte.</p>
      </div>
      {!token ? (
        <p className="text-red-500" data-testid="reset-password-no-token">
          Lien invalide. <Link to="/forgot-password" className="text-primary underline">Demander un nouveau lien</Link>
        </p>
      ) : (
        <form onSubmit={submit} className="space-y-5">
          <div className="space-y-2">
            <Label htmlFor="new-password">Nouveau mot de passe</Label>
            <PasswordInput id="new-password" required placeholder="••••••••" value={password}
              onChange={(e) => setPassword(e.target.value)} className="h-12 bg-black/20 border-white/10"
              data-testid="reset-password-input" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="confirm-new-password">Confirmer le mot de passe</Label>
            <PasswordInput id="confirm-new-password" required placeholder="••••••••" value={confirm}
              onChange={(e) => setConfirm(e.target.value)} className="h-12 bg-black/20 border-white/10"
              data-testid="reset-password-confirm-input" />
          </div>
          {error && (
            <p className="text-sm text-red-500" data-testid="reset-password-error">
              {error} {error.includes("expiré") && <Link to="/forgot-password" className="text-primary underline">Nouveau lien</Link>}
            </p>
          )}
          <Button type="submit" disabled={loading} className="w-full h-12 rounded-full font-heading font-semibold" data-testid="reset-password-submit-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : "Enregistrer le mot de passe"}
          </Button>
        </form>
      )}
    </AuthShell>
  );
}
