import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Loader2, MailCheck } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const d = (v) => (v ? new Date(v).toLocaleDateString('fr-FR') : '—');
const LABELS = { venue: 'Établissements', musician: 'Musiciens PRO' };

const StatBox = ({ role, s }) => (
  <div className="border border-white/10 rounded-xl p-4 space-y-1" data-testid={`winback-stats-${role}`}>
    <p className="font-semibold">{LABELS[role]}</p>
    <p>Relances envoyées : <strong data-testid={`winback-sent-${role}`}>{s.sent}</strong></p>
    <p>Comptes relancés : <strong>{s.accounts}</strong> (dont {s.second} relancés 2 fois)</p>
    <p>Réabonnés après relance : <strong className="text-emerald-300" data-testid={`winback-resub-${role}`}>{s.resubscribed}</strong> ({s.rate} %)</p>
  </div>
);

export const AdminWinbackTab = ({ token }) => {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    setBusy(true);
    try { setData((await axios.get(`${API}/api/admin/trials/winback`, { headers: { Authorization: `Bearer ${token}` } })).data); }
    catch { toast.error('Chargement impossible'); }
    setBusy(false);
  };

  return (
    <Card data-testid="admin-winback-tab">
      <CardHeader><CardTitle className="flex items-center gap-2 text-base"><MailCheck className="w-5 h-5" />Suivi des relances</CardTitle></CardHeader>
      <CardContent className="space-y-4 text-sm">
        <Button onClick={load} disabled={busy} data-testid="winback-load-btn">
          {busy && <Loader2 className="w-4 h-4 animate-spin mr-2" />}Afficher le suivi
        </Button>
        {data && (
          <>
            <div className="grid md:grid-cols-2 gap-4">
              <StatBox role="venue" s={data.stats.venue} />
              <StatBox role="musician" s={data.stats.musician} />
            </div>
            {data.rows.length === 0 ? <p data-testid="winback-none">Aucune relance envoyée pour l'instant.</p> : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs" data-testid="winback-table">
                  <thead><tr className="text-left text-muted-foreground">
                    <th className="p-2">Compte</th><th className="p-2">Email</th><th className="p-2">Type</th><th className="p-2">Relances</th>
                    <th className="p-2">Dernière relance</th><th className="p-2">Réabonné le</th>
                  </tr></thead>
                  <tbody>
                    {data.rows.map((r, i) => (
                      <tr key={i} className="border-t border-white/10" data-testid={`winback-row-${i}`}>
                        <td className="p-2">{r.name}</td><td className="p-2 font-mono">{r.email}</td>
                        <td className="p-2">{r.role === 'venue' ? 'Établissement' : 'Musicien'}</td>
                        <td className="p-2">{r.count}{r.opt_out ? ' · désinscrit' : ''}</td><td className="p-2">{d(r.last)}</td>
                        <td className={`p-2 ${r.resubscribed_at ? 'text-emerald-300 font-semibold' : ''}`}>{d(r.resubscribed_at)}</td>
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
