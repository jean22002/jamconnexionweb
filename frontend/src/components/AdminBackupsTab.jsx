import { useEffect, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Download, Loader2, ShieldCheck } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Input } from './ui/input';

const API = process.env.REACT_APP_BACKEND_URL;

export const AdminBackupsTab = ({ token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [snapshots, setSnapshots] = useState([]);
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(null);

  useEffect(() => {
    axios.get(`${API}/api/admin/backups`, { headers }).then((r) => setSnapshots(r.data.snapshots)).catch(() => {});
  }, [token]); // eslint-disable-line react-hooks/exhaustive-deps

  const download = async (snapshot) => {
    if (password.length < 12) return toast.error('Mot de passe de 12 caractères minimum');
    setBusy(snapshot || 'now');
    try {
      const r = await axios.post(`${API}/api/admin/backups/download`, { password, snapshot }, { headers, responseType: 'blob' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(r.data);
      a.download = `jamconnexion_${snapshot || 'maintenant'}.zip`;
      a.click();
      toast.success('Sauvegarde téléchargée. Conservez le mot de passe en lieu sûr.');
    } catch { toast.error('Téléchargement impossible'); }
    setBusy(null);
  };

  return (
    <Card data-testid="admin-backups-tab">
      <CardHeader><CardTitle className="flex items-center gap-2 text-base"><ShieldCheck className="w-5 h-5" />Sauvegardes chiffrées de la base</CardTitle></CardHeader>
      <CardContent className="space-y-4 text-sm">
        <p className="text-muted-foreground">Archive ZIP chiffrée (AES-256). Choisissez un mot de passe (12 caractères minimum) : il sera demandé pour l'ouvrir et n'est enregistré nulle part.</p>
        <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Mot de passe de l'archive" className="max-w-sm" data-testid="backup-password-input" />
        <div className="space-y-2">
          {snapshots.map((s) => (
            <div key={s.name} className="flex items-center justify-between gap-4 p-3 rounded-lg border border-white/10" data-testid={`backup-${s.name}`}>
              <span>{s.name} · {s.collections} collections · {s.documents} documents</span>
              <Button size="sm" variant="outline" disabled={!!busy} onClick={() => download(s.name)} data-testid={`backup-download-${s.name}`}>
                {busy === s.name ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4 mr-2" />}Télécharger
              </Button>
            </div>
          ))}
          <div className="flex items-center justify-between gap-4 p-3 rounded-lg border border-white/10">
            <span>Sauvegarde de la base telle qu'elle est maintenant</span>
            <Button size="sm" disabled={!!busy} onClick={() => download(null)} data-testid="backup-download-now">
              {busy === 'now' ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4 mr-2" />}Créer et télécharger
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
