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
  const [kind, setKind] = useState('venue');
  const call = async (path, ok) => {
    if (path.endsWith('delete') && !window.confirm('Supprimer toutes les données fictives de ce compte ?')) return;
    setBusy(true);
    try {
      const r = await axios.post(`${API}/api/admin/test-accounts/${path}`, { email, kind }, { headers: { Authorization: `Bearer ${token}` } });
      const c = r.data.created;
      setResult(!c ? 'Données fictives supprimées' : kind === 'melomane'
        ? `${c.sorties} sorties, ${c.participations} participations, ${c.jacks} Jacks, ${c.participants} participants`
        : kind === 'musician'
        ? `${r.data.musician} : ${c.candidatures} candidatures, ${c.concerts} concerts au planning, ${c.comptabilite} lignes de comptabilité, ${c.participants} participants, ${c.conversations} conversations`
        : `${r.data.venue} : ${c.boeufs} bœufs, ${c.karaoke} karaoké, ${c.spectacle} spectacle, ${c.concerts} concerts, ${c.candidatures} candidatures, ${c.photos} photos, ${c.avis} avis, groupe « ${c.groupe} », ${c.participants} participants, ${c.conversations} conversations${r.data.photos_skipped ? ` (${r.data.photos_skipped} photo(s) non ajoutée(s) : galerie pleine)` : ''}`);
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
      <div className="flex gap-2" data-testid="video-demo-kind">
        {[['venue', 'Établissement'], ['musician', 'Musicien'], ['melomane', 'Mélomane']].map(([k, l]) => (
          <Button key={k} size="sm" variant={kind === k ? 'default' : 'outline'} className="rounded-full" onClick={() => { setKind(k); setResult(''); }} data-testid={`video-demo-kind-${k}`}>{l}</Button>
        ))}
      </div>
      <p className="text-muted-foreground" data-testid="video-demo-description">{kind === 'venue'
        ? "Ajoute sur un compte établissement : 2 bœufs, 1 karaoké, 1 spectacle, 2 concerts (dont 1 passé), 3 candidatures, 3 photos étiquetées, 1 avis, un groupe fictif dont la date attend sa confirmation et des mélomanes fictifs inscrits aux événements. Visible publiquement tant que ce n'est pas supprimé."
        : kind === 'melomane'
        ? "Ajoute sur un compte mélomane : 3 établissements fictifs à Montpellier en Jacks, 7 sorties (concerts, bœufs, karaoké, stand-up), 6 participations dont 2 passées, et d'autres mélomanes inscrits."
        : "Ajoute sur un compte musicien : 3 établissements fictifs à Montpellier, 3 candidatures (en attente, acceptée, refusée), 4 concerts au planning (2 à venir, 2 passés), la comptabilité correspondante (payé / en attente) et des mélomanes inscrits aux concerts."}</p>
      <div className="flex flex-wrap gap-2">
        <Input className="max-w-xs" type="email" placeholder={`email du compte ${{ venue: 'établissement', musician: 'musicien', melomane: 'mélomane' }[kind]}`} value={email} onChange={(e) => setEmail(e.target.value)} data-testid="video-demo-email" />
        <Button variant="outline" disabled={busy || !email} onClick={() => call('video-demo', 'Données fictives créées')} data-testid="video-demo-create-btn">
          {busy && <Loader2 className="w-4 h-4 animate-spin mr-2" />}Créer les données
        </Button>
        <Button variant="destructive" disabled={busy || !email} onClick={() => call('video-demo/delete', 'Données fictives supprimées')} data-testid="video-demo-delete-btn">Supprimer les données</Button>
      </div>
      {result && <p className="text-xs" data-testid="video-demo-result">{result}</p>}
    </div>
  );
};
