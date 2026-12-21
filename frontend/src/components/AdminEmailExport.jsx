import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Copy, Download, Mail, Loader2 } from 'lucide-react';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const ROLES = [
  { key: 'venue', label: 'Établissements' },
  { key: 'musician', label: 'Musiciens / artistes' },
  { key: 'melomane', label: 'Mélomanes' },
];

// Build 324p — copier / télécharger d'un coup les emails par type de compte
export const AdminEmailExport = ({ token }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const r = await axios.get(`${API}/api/admin/emails`, { headers: { Authorization: `Bearer ${token}` } });
      setData(r.data);
    } catch {
      toast.error('Impossible de charger les emails');
    } finally {
      setLoading(false);
    }
  };

  const copy = async (key, label) => {
    await navigator.clipboard.writeText(data[key].join(', '));
    toast.success(`${data[key].length} email(s) ${label} copiés — collez-les en « Cci » de votre message`);
  };

  const download = (key) => {
    const blob = new Blob([`email\n${data[key].join('\n')}\n`], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `emails-${key}.csv`;
    a.click();
  };

  return (
    <div className="glassmorphism rounded-2xl p-6 space-y-4" data-testid="admin-email-export">
      <div className="flex items-center gap-2">
        <Mail className="w-5 h-5 text-primary" />
        <h3 className="font-heading font-semibold text-lg">Adresses email des inscrits</h3>
      </div>
      <p className="text-sm text-muted-foreground">
        Pour écrire à tous depuis votre boîte mail : copiez une liste et collez-la en <strong>Cci</strong> (copie cachée) pour que personne ne voie les adresses des autres. Comptes de test exclus.
      </p>
      {!data ? (
        <Button onClick={load} disabled={loading} className="rounded-full" data-testid="admin-email-load-btn">
          {loading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Mail className="w-4 h-4 mr-2" />}
          Afficher les listes
        </Button>
      ) : (
        <div className="space-y-3">
          {ROLES.map(({ key, label }) => (
            <div key={key} className="flex flex-wrap items-center gap-3 border border-white/10 rounded-xl p-3">
              <span className="font-medium flex-1 min-w-[10rem]">{label}</span>
              <span className="text-sm text-muted-foreground" data-testid={`admin-email-count-${key}`}>{data[key].length} adresse(s)</span>
              <Button size="sm" variant="outline" className="rounded-full" disabled={!data[key].length} onClick={() => copy(key, label)} data-testid={`admin-email-copy-${key}`}>
                <Copy className="w-4 h-4 mr-1" /> Copier
              </Button>
              <Button size="sm" variant="ghost" className="rounded-full" disabled={!data[key].length} onClick={() => download(key)} data-testid={`admin-email-download-${key}`}>
                <Download className="w-4 h-4 mr-1" /> CSV
              </Button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
