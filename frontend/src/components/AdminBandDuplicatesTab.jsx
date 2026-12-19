import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Copy, Loader2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;

export const AdminBandDuplicatesTab = ({ token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);

  const analyse = async () => {
    setBusy(true);
    try { setData((await axios.get(`${API}/api/admin/bands/duplicates`, { headers })).data); }
    catch { toast.error('Analyse impossible'); }
    setBusy(false);
  };

  const archive = async (ids) => {
    if (!window.confirm(`Archiver ${ids.length} doublon(s) ? Ils restent restaurables (collection archived_bands).`)) return;
    setBusy(true);
    try {
      await axios.post(`${API}/api/admin/bands/duplicates/archive`, { band_ids: ids }, { headers });
      toast.success('Doublons archivés');
      await analyse();
    } catch (e) { toast.error(e.response?.data?.detail || 'Archivage refusé'); }
    setBusy(false);
  };

  return (
    <Card data-testid="admin-band-duplicates-tab">
      <CardHeader><CardTitle className="flex items-center gap-2 text-base"><Copy className="w-5 h-5" />Groupes en double</CardTitle></CardHeader>
      <CardContent className="space-y-4 text-sm">
        <Button onClick={analyse} disabled={busy} data-testid="band-duplicates-analyse-btn">
          {busy && <Loader2 className="w-4 h-4 animate-spin mr-2" />}Analyser (lecture seule)
        </Button>
        {data && data.doublons.length === 0 && <p data-testid="band-duplicates-none">Aucun doublon.</p>}
        {data?.doublons.map((d) => {
          const ids = d.groupes.filter((g) => g.archivable).map((g) => g.id);
          return (
            <div key={d.leader_id + d.nom} className="border border-white/10 rounded-lg p-3 space-y-2" data-testid="band-duplicate-group">
              <p className="font-semibold">« {d.nom} »</p>
              {d.groupes.map((g) => (
                <p key={g.id} className="font-mono text-xs" data-testid={`band-duplicate-${g.id}`}>
                  {g.lie_au_profil ? '✓ CONSERVÉ (lié au profil)' : g.archivable ? '→ archivable' : '✗ bloqué'} · {g.id} · {String(g.created_at).slice(0, 19)} · membres {g.membres} · codes {g.codes_invitation} (utilisés {g.codes_utilises}) · références {Object.keys(g.references).length ? JSON.stringify(g.references) : 'aucune'}
                </p>
              ))}
              {ids.length > 0 && (
                <Button size="sm" variant="outline" disabled={busy} onClick={() => archive(ids)} data-testid="band-duplicates-archive-btn">
                  Archiver les {ids.length} doublon(s)
                </Button>
              )}
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
};
