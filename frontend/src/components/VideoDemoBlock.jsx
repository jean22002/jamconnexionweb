import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Loader2 } from 'lucide-react';
import { Button } from './ui/button';
import { Input } from './ui/input';

const API = process.env.REACT_APP_BACKEND_URL;

// Données fictives pour la vidéo pub sur un compte établissement (supprimables en un clic)
export const VideoDemoBlock = ({ token }) => {
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState('');
  const call = async (path, ok) => {
    if (path.endsWith('delete') && !window.confirm('Supprimer toutes les données fictives de ce compte ?')) return;
    setBusy(true);
    try {
      const r = await axios.post(`${API}/api/admin/test-accounts/${path}`, { email }, { headers: { Authorization: `Bearer ${token}` } });
      const c = r.data.created;
      setResult(c ? `${r.data.venue} : ${c.boeufs} bœufs, ${c.karaoke} karaoké, ${c.spectacle} spectacle, ${c.concerts} concerts, ${c.candidatures} candidatures, ${c.photos} photos, ${c.avis} avis, groupe « ${c.groupe} »${r.data.photos_skipped ? ` (${r.data.photos_skipped} photo(s) non ajoutée(s) : galerie pleine)` : ''}` : 'Données fictives supprimées');
      toast.success(ok);
    } catch (e) {
      toast.error(e?.response?.data?.detail?.toString() || 'Action impossible');
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="space-y-2 border-t border-white/10 pt-4" data-testid="video-demo-block">
      <p className="font-semibold">Données fictives pour vidéo</p>
      <p className="text-muted-foreground">Ajoute sur un compte établissement : 2 bœufs, 1 karaoké, 1 spectacle, 2 concerts (dont 1 passé), 3 candidatures, 3 photos étiquetées, 1 avis et un groupe fictif dont la date attend sa confirmation. Visible publiquement tant que ce n'est pas supprimé.</p>
      <div className="flex flex-wrap gap-2">
        <Input className="max-w-xs" type="email" placeholder="email du compte établissement" value={email} onChange={(e) => setEmail(e.target.value)} data-testid="video-demo-email" />
        <Button variant="outline" disabled={busy || !email} onClick={() => call('video-demo', 'Données fictives créées')} data-testid="video-demo-create-btn">
          {busy && <Loader2 className="w-4 h-4 animate-spin mr-2" />}Créer les données
        </Button>
        <Button variant="destructive" disabled={busy || !email} onClick={() => call('video-demo/delete', 'Données fictives supprimées')} data-testid="video-demo-delete-btn">Supprimer les données</Button>
      </div>
      {result && <p className="text-xs" data-testid="video-demo-result">{result}</p>}
    </div>
  );
};
