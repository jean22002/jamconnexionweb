import { useEffect, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Copy, FlaskConical, Loader2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { VideoDemoBlock } from './VideoDemoBlock';
import { PurgeRealProfilesBlock } from './PurgeRealProfilesBlock';

const API = process.env.REACT_APP_BACKEND_URL;

export const AdminTestAccountsTab = ({ token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [accounts, setAccounts] = useState([]);
  const [created, setCreated] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    axios.get(`${API}/api/admin/test-accounts`, { headers }).then((r) => setAccounts(r.data.accounts)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const exists = accounts.some((a) => a.exists);
  const run = async () => {
    if (exists && !window.confirm('Les mots de passe actuels des comptes de test seront remplacés. Continuer ?')) return;
    setBusy(true);
    try {
      const r = await axios.post(`${API}/api/admin/test-accounts`, {}, { headers });
      setCreated(r.data.accounts);
      setAccounts(r.data.accounts.map((a) => ({ ...a, exists: true })));
      toast.success('Comptes de test prêts');
    } catch { toast.error('Création impossible'); }
    setBusy(false);
  };
  const [demo, setDemo] = useState(null);
  const seedDemo = async () => {
    setBusy(true);
    try {
      const r = await axios.post(`${API}/api/admin/test-accounts/pro-demo`, {}, { headers });
      setDemo(r.data.events);
      toast.success('Musicien test en PRO + 2 soirées créées');
    } catch (e) { toast.error(e.response?.data?.detail || 'Action impossible'); }
    setBusy(false);
  };
  const copyAll = () => {
    navigator.clipboard.writeText(created.map((a) => `${a.label} : ${a.email} / ${a.password}`).join('\n'));
    toast.success('Identifiants copiés');
  };

  return (
    <Card data-testid="admin-test-accounts-tab">
      <CardHeader><CardTitle className="flex items-center gap-2 text-base"><FlaskConical className="w-5 h-5" />Comptes de test</CardTitle></CardHeader>
      <CardContent className="space-y-4 text-sm">
        <p className="text-muted-foreground">4 comptes à email confirmé, marqués « test » : exclus des statistiques, de la carte, des listes publiques et des emails automatiques. Aucun paiement.</p>
        <ul className="space-y-1" data-testid="test-accounts-list">
          {accounts.map((a) => (
            <li key={a.key} data-testid={`test-account-${a.key}`}>{a.label} — <span className="font-mono">{a.email}</span> {a.exists ? '✅' : '—'}</li>
          ))}
        </ul>
        <Button onClick={run} disabled={busy} data-testid="test-accounts-create-btn">
          {busy && <Loader2 className="w-4 h-4 animate-spin mr-2" />}{exists ? 'Réinitialiser les mots de passe' : 'Créer les comptes de test'}
        </Button>
        {exists && (
          <div className="space-y-2" data-testid="test-pro-demo-block">
            <p className="text-muted-foreground">Passe le musicien test en PRO de test (sans paiement) et lui crée 2 soirées acceptées (bœuf animé + DJ) chez l'établissement test, sans aucune notification.</p>
            <Button variant="outline" onClick={seedDemo} disabled={busy} data-testid="test-pro-demo-btn">Musicien test PRO + 2 soirées</Button>
            {demo && <p className="text-xs" data-testid="test-pro-demo-result">{demo.map((e) => `${e.event_kind} le ${e.date} (${e.cachet} €)`).join(' · ')}</p>}
          </div>
        )}
        <VideoDemoBlock token={token} />
        <PurgeRealProfilesBlock token={token} />
        {created && (
          <div className="border border-amber-400/40 bg-amber-400/10 rounded-xl p-4 space-y-2" data-testid="test-accounts-passwords">
            <p className="font-semibold text-amber-200">Mots de passe affichés une seule fois : copiez-les maintenant.</p>
            {created.map((a) => (
              <p key={a.key} className="font-mono text-xs" data-testid={`test-account-password-${a.key}`}>{a.label} : {a.email} / {a.password}</p>
            ))}
            <Button size="sm" variant="outline" onClick={copyAll} data-testid="test-accounts-copy-btn"><Copy className="w-4 h-4 mr-2" />Tout copier</Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
