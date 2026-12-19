import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { CreditCard, Loader2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const LABELS = { compte: 'Compte Stripe', tarifs: 'Tarifs', portails_client: 'Portails client', webhooks: 'Webhooks' };

export const AdminStripeTab = ({ token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [health, setHealth] = useState(null);
  const [candidates, setCandidates] = useState(null);
  const [protectedId, setProtectedId] = useState(null);
  const [busy, setBusy] = useState(null);

  const run = async (kind) => {
    setBusy(kind);
    try {
      if (kind === 'check') setHealth((await axios.get(`${API}/api/admin/stripe-health`, { headers })).data);
      else if (kind === 'candidates') setCandidates((await axios.get(`${API}/api/admin/stripe-events/candidates`, { headers })).data);
      else {
        const r = await axios.post(`${API}/api/admin/stripe-events/${kind}/protect`, {}, { headers });
        setProtectedId(r.data.protege);
        toast.success('Événement protégé : vous pouvez le renvoyer depuis Stripe');
      }
    } catch (e) { toast.error(e.response?.data?.detail || 'Vérification impossible'); }
    setBusy(null);
  };

  return (
    <Card data-testid="admin-stripe-tab">
      <CardHeader><CardTitle className="flex items-center gap-2 text-base"><CreditCard className="w-5 h-5" />Contrôle Stripe (lecture seule)</CardTitle></CardHeader>
      <CardContent className="space-y-4 text-sm">
        <p className="text-muted-foreground">Aucun paiement, aucun abonnement modifié, aucune clé affichée.</p>
        <div className="flex flex-wrap gap-3">
          <Button onClick={() => run('check')} disabled={!!busy} data-testid="stripe-health-check-btn">
            {busy === 'check' && <Loader2 className="w-4 h-4 animate-spin mr-2" />}Vérifier Stripe
          </Button>
          <Button variant="outline" onClick={() => run('candidates')} disabled={!!busy} data-testid="stripe-candidates-btn">
            {busy === 'candidates' && <Loader2 className="w-4 h-4 animate-spin mr-2" />}Choisir un événement de validation
          </Button>
        </div>
        {health && (
          <div className="space-y-1" data-testid="stripe-health-result">
            <p data-testid="stripe-health-verdict" className={health.conforme_production ? 'text-green-400 font-semibold' : 'text-yellow-400 font-semibold'}>
              {health.conforme_production ? 'Conforme production (mode live)' : `Mode ${health.mode_cle} — non conforme production`}
            </p>
            <p>Secret webhook au bon format : {health.secret_webhook_format_ok ? 'oui' : 'non'} · Base : {health.base}</p>
            {Object.entries(health.checks).map(([k, v]) => (
              <p key={k} data-testid={`stripe-check-${k}`}>{LABELS[k]} : {v.ok ? 'OK' : `ÉCHEC (${v.error})`}{v.livemode !== undefined && ` · livemode=${String(v.livemode)}`}{v.endpoints && ` · ${v.endpoints.map((e) => `${e.url} (${e.statut})`).join(', ')}`}</p>
            ))}
          </div>
        )}
        {candidates && (
          <div className="space-y-2" data-testid="stripe-candidates-list">
            <p className="text-muted-foreground">Événements livrés, liés à aucun compte Jam Connexion ({candidates.exclus_compte_concerne} exclus car liés à un compte). Un seul suffit.</p>
            {candidates.candidats.length === 0 && <p data-testid="stripe-candidates-empty">Aucun événement éligible.</p>}
            {candidates.candidats.map((c) => (
              <div key={c.id} className="flex items-center justify-between gap-3 border border-white/10 rounded-lg px-3 py-2" data-testid={`stripe-candidate-${c.id}`}>
                <span className="font-mono text-xs">{c.type} · {new Date(c.created * 1000).toLocaleString('fr-FR')} · {c.id}</span>
                <Button size="sm" variant="outline" disabled={!!busy || c.deja_protege || protectedId === c.id} onClick={() => run(c.id)} data-testid={`stripe-protect-${c.id}`}>
                  {c.deja_protege || protectedId === c.id ? 'Protégé' : 'Protéger cet événement'}
                </Button>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
