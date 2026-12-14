import { useState } from "react";
import axios from "axios";
import { BellRing, Loader2 } from "lucide-react";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import { useAuth } from "../context/AuthContext";

// Build 273 — envoi d'une notification push test (admin) et affichage de la réponse brute du service d'envoi
export const AdminPushTest = () => {
  const { token } = useAuth();
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const send = async () => {
    setLoading(true);
    setResult(null);
    try {
      const r = await axios.post(`${process.env.REACT_APP_BACKEND_URL}/api/admin/push/test`, { email },
        { headers: { Authorization: `Bearer ${token}` } });
      setResult(r.data);
    } catch (err) {
      setResult({ error: err.response?.status, detail: err.response?.data?.detail || err.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container mx-auto px-4 mt-6" data-testid="admin-push-test">
      <div className="rounded-2xl border border-white/10 bg-black/20 p-5 space-y-3">
        <p className="font-semibold flex items-center gap-2"><BellRing className="w-4 h-4 text-primary" />Notification push test</p>
        <div className="flex flex-col sm:flex-row gap-2">
          <Input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="email du compte" className="bg-black/20 border-white/10" data-testid="admin-push-test-email" />
          <Button onClick={send} disabled={!email || loading} className="rounded-full" data-testid="admin-push-test-send">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Envoyer"}
          </Button>
        </div>
        {result && (
          <pre className="text-xs whitespace-pre-wrap break-all bg-black/40 rounded-lg p-3" data-testid="admin-push-test-result">
            {JSON.stringify(result, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
};
