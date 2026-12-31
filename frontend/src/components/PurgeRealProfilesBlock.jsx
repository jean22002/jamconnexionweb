import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Loader2, Trash2 } from 'lucide-react';
import { Button } from './ui/button';
import { Input } from './ui/input';

const API = process.env.REACT_APP_BACKEND_URL;
const ROLE = { venue: 'Établissements', musician: 'Musiciens', melomane: 'Mélomanes' };

// Avant lancement : efface tous les profils réels (hors admin et comptes de test)
export const PurgeRealProfilesBlock = ({ token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [data, setData] = useState(null);
  const [confirm, setConfirm] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);

  const load = async () => {
    setBusy(true);
    try { setData((await axios.get(`${API}/api/admin/test-accounts/purge-real/preview`, { headers })).data); setDone(null); }
    catch { toast.error('Aperçu impossible'); }
    setBusy(false);
  };
  const run = async () => {
    setBusy(true);
    try {
      const r = await axios.post(`${API}/api/admin/test-accounts/purge-real`, { confirm }, { headers });
      setDone(r.data.deleted); setData(null); setConfirm('');
      toast.success(`${r.data.deleted.users || 0} comptes supprimés`);
    } catch (e) { toast.error(e.response?.data?.detail || 'Suppression impossible'); }
    setBusy(false);
  };

  return (
    <div className="border border-red-500/40 bg-red-500/5 rounded-xl p-4 space-y-3" data-testid="purge-real-block">
      <p className="font-semibold text-red-300">Effacer les profils réels avant le lancement</p>
      <p className="text-muted-foreground">Supprime tous les comptes et leurs données (événements, groupes, messages, notifications…), sauf l'admin et les comptes de test. La liste d'attente, les messages de contact et l'historique des paiements ne sont pas touchés. Action définitive.</p>
      <Button variant="outline" onClick={load} disabled={busy} data-testid="purge-real-preview-btn">
        {busy && <Loader2 className="w-4 h-4 animate-spin mr-2" />}Voir ce qui sera supprimé
      </Button>
      {data && (
        <div className="space-y-2" data-testid="purge-real-preview">
          <p data-testid="purge-real-total"><strong>{data.total}</strong> comptes : {Object.entries(data.counts).map(([r, n]) => `${n} ${ROLE[r]}`).join(' · ')} — {data.bands} groupes{data.orphan_profiles ? ` · ${data.orphan_profiles} profils sans compte` : ''}</p>
          {data.paying > 0 && <p className="text-amber-300" data-testid="purge-real-paying">⚠️ {data.paying} compte(s) avec un abonnement actif : l'abonnement n'est pas annulé chez le prestataire de paiement.</p>}
          <ul className="max-h-48 overflow-y-auto text-xs font-mono space-y-0.5 bg-black/20 rounded p-2" data-testid="purge-real-list">
            {data.users.map((u) => <li key={u.email}>{ROLE[u.role] ? ROLE[u.role].slice(0, -1) : u.role} — {u.name || '—'} — {u.email}</li>)}
            {!data.users.length && <li>Aucun compte à supprimer.</li>}
          </ul>
          {data.total + data.orphan_profiles > 0 && (
            <div className="flex gap-2 items-center">
              <Input value={confirm} onChange={(e) => setConfirm(e.target.value)} placeholder="Tapez SUPPRIMER" className="max-w-[200px]" data-testid="purge-real-confirm-input" />
              <Button variant="destructive" onClick={run} disabled={busy || confirm !== 'SUPPRIMER'} data-testid="purge-real-run-btn"><Trash2 className="w-4 h-4 mr-2" />Supprimer définitivement</Button>
            </div>
          )}
        </div>
      )}
      {done && <p className="text-green-400 text-xs" data-testid="purge-real-done">Terminé : {Object.entries(done).map(([k, n]) => `${k} ${n}`).join(' · ')}</p>}
    </div>
  );
};
