import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { CalendarClock, Loader2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const d = (v) => (v ? new Date(v).toLocaleDateString('fr-FR') : '—');

export const AdminDoubleTrialsTab = ({ token }) => {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    setBusy(true);
    try { setData((await axios.get(`${API}/api/admin/trials/double`, { headers: { Authorization: `Bearer ${token}` } })).data); }
    catch { toast.error('Chargement impossible'); }
    setBusy(false);
  };

  return (
    <Card data-testid="admin-double-trials-tab">
      <CardHeader><CardTitle className="flex items-center gap-2 text-base"><CalendarClock className="w-5 h-5" />Doubles essais établissements</CardTitle></CardHeader>
      <CardContent className="space-y-4 text-sm">
        <p className="text-muted-foreground">Établissements abonnés ayant eu un essai Stripe en plus de leur essai d'inscription. Lecture seule : rien n'est modifié.</p>
        <Button onClick={load} disabled={busy} data-testid="double-trials-load-btn">
          {busy && <Loader2 className="w-4 h-4 animate-spin mr-2" />}Afficher la liste
        </Button>
        {data && (
          <>
            <p data-testid="double-trials-summary">
              {data.total_venues} établissement(s) inscrit(s) · {data.subscribed} abonné(s) · <strong>{data.affected} avec des jours gratuits en trop</strong>
            </p>
            {data.rows.length === 0 ? <p data-testid="double-trials-none">Aucun établissement concerné.</p> : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs" data-testid="double-trials-table">
                  <thead><tr className="text-left text-muted-foreground">
                    <th className="p-2">Établissement</th><th className="p-2">Email</th><th className="p-2">Inscription</th><th className="p-2">Fin essai inscription</th>
                    <th className="p-2">Abonnement</th><th className="p-2">Fin essai Stripe</th><th className="p-2">Formule</th><th className="p-2">Statut</th><th className="p-2">Jours en trop</th>
                  </tr></thead>
                  <tbody>
                    {data.rows.map((r, i) => (
                      <tr key={i} className="border-t border-white/10" data-testid={`double-trials-row-${i}`}>
                        <td className="p-2">{r.name}</td><td className="p-2 font-mono">{r.email}</td><td className="p-2">{d(r.signup_date)}</td>
                        <td className="p-2">{d(r.signup_trial_end)}</td><td className="p-2">{d(r.subscribed_at)}</td><td className="p-2">{d(r.stripe_trial_end)}</td>
                        <td className="p-2">{r.billing_cycle === 'yearly' ? 'Annuel' : 'Mensuel'}</td><td className="p-2">{r.status}</td>
                        <td className={`p-2 font-semibold ${r.extra_days > 0 ? 'text-amber-300' : ''}`}>{r.extra_days}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
};
