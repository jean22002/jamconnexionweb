import { useEffect, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Send, FlaskConical, Megaphone, Loader2 } from 'lucide-react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Textarea } from './ui/textarea';
import { Checkbox } from './ui/checkbox';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from './ui/alert-dialog';

const API = process.env.REACT_APP_BACKEND_URL;
const ROLES = [
  { key: 'venue', label: 'Établissements' },
  { key: 'musician', label: 'Musiciens / artistes' },
  { key: 'melomane', label: 'Mélomanes' },
  { key: 'waitlist', label: "Liste d'attente (pas encore inscrits)" },
];
const STATUS = { sending: 'En cours…', done: 'Terminé' };

const History = ({ data }) => (
  <div className="space-y-2" data-testid="broadcast-history">
    <p className="text-sm text-muted-foreground">Désinscrits des messages : <strong data-testid="broadcast-optouts">{data.opt_outs}</strong></p>
    {data.items.map((b) => (
      <div key={b.id} className="flex flex-wrap gap-x-4 gap-y-1 text-sm border border-white/10 rounded-lg p-3" data-testid={`broadcast-item-${b.id}`}>
        <span className="font-medium flex-1 min-w-[12rem]">{b.subject}</span>
        <span className="text-muted-foreground">{new Date(b.created_at).toLocaleString('fr-FR')}</span>
        <span>{b.sent}/{b.total} envoyés{b.failed ? ` · ${b.failed} échec(s)` : ''}</span>
        <span className={b.status === 'done' ? 'text-green-400' : 'text-orange-400'}>{STATUS[b.status] || b.status}</span>
      </div>
    ))}
  </div>
);

// Build 324q — envoi groupé avec test, confirmation et désinscription automatique
export const AdminBroadcast = ({ token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [roles, setRoles] = useState([]);
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');
  const [count, setCount] = useState(null);
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [history, setHistory] = useState({ items: [], opt_outs: 0 });
  const payload = { subject, body, roles };
  const valid = roles.length && subject.trim().length >= 3 && body.trim().length >= 10;

  const loadHistory = () => axios.get(`${API}/api/admin/broadcasts`, { headers }).then((r) => setHistory(r.data)).catch(() => {});
  useEffect(() => { loadHistory(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!history.items.some((b) => b.status === 'sending')) return;
    const t = setInterval(loadHistory, 4000);
    return () => clearInterval(t);
  }, [history]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!roles.length) { setCount(null); return; }
    axios.post(`${API}/api/admin/broadcast/preview`, { subject: 'xxx', body: 'xxxxxxxxxx', roles }, { headers })
      .then((r) => setCount(r.data.recipients)).catch(() => setCount(null));
  }, [roles]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggle = (k) => setRoles((r) => (r.includes(k) ? r.filter((x) => x !== k) : [...r, k]));
  const err = (e) => toast.error(e?.response?.data?.detail?.toString() || "Échec de l'envoi");

  const sendTest = async () => {
    setBusy(true);
    try { const r = await axios.post(`${API}/api/admin/broadcast/test`, payload, { headers }); toast.success(`Test envoyé à ${r.data.to}`); }
    catch (e) { err(e); } finally { setBusy(false); }
  };
  const sendAll = async () => {
    setConfirm(false); setBusy(true);
    try {
      const r = await axios.post(`${API}/api/admin/broadcast`, payload, { headers });
      toast.success(`Envoi lancé à ${r.data.total} personne(s)`);
      setSubject(''); setBody(''); setRoles([]); loadHistory();
    } catch (e) { err(e); } finally { setBusy(false); }
  };

  return (
    <div className="glassmorphism rounded-2xl p-6 space-y-4" data-testid="admin-broadcast">
      <div className="flex items-center gap-2">
        <Megaphone className="w-5 h-5 text-primary" />
        <h3 className="font-heading font-semibold text-lg">Envoi groupé</h3>
      </div>
      <p className="text-sm text-muted-foreground">Chaque destinataire reçoit son propre email (personne ne voit les autres adresses) avec un lien « Ne plus recevoir ces messages ». Comptes de test et désinscrits exclus.</p>
      <div className="flex flex-wrap gap-4">
        {ROLES.map(({ key, label }) => (
          <label key={key} className="flex items-center gap-2 text-sm cursor-pointer">
            <Checkbox checked={roles.includes(key)} onCheckedChange={() => toggle(key)} data-testid={`broadcast-role-${key}`} />
            {label}
          </label>
        ))}
      </div>
      {count !== null && <p className="text-sm" data-testid="broadcast-count"><strong>{count}</strong> destinataire(s)</p>}
      <Input placeholder="Objet de l'email" value={subject} onChange={(e) => setSubject(e.target.value)} maxLength={150} data-testid="broadcast-subject" />
      <Textarea placeholder={'Votre message…\n\nLaissez une ligne vide entre deux paragraphes.'} value={body} onChange={(e) => setBody(e.target.value)} rows={10} data-testid="broadcast-body" />
      <div className="flex flex-wrap gap-3">
        <Button variant="outline" className="rounded-full" disabled={!valid || busy} onClick={sendTest} data-testid="broadcast-test-btn">
          <FlaskConical className="w-4 h-4 mr-2" /> M'envoyer un test
        </Button>
        <Button className="rounded-full" disabled={!valid || busy || !count} onClick={() => setConfirm(true)} data-testid="broadcast-send-btn">
          {busy ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Send className="w-4 h-4 mr-2" />}
          Envoyer à {count || 0} personne(s)
        </Button>
      </div>
      <AlertDialog open={confirm} onOpenChange={setConfirm}>
        <AlertDialogContent data-testid="broadcast-confirm-dialog">
          <AlertDialogHeader>
            <AlertDialogTitle>Envoyer à {count} personne(s) ?</AlertDialogTitle>
            <AlertDialogDescription>« {subject} » partira immédiatement. Un envoi ne peut pas être annulé.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel data-testid="broadcast-confirm-cancel">Annuler</AlertDialogCancel>
            <AlertDialogAction onClick={sendAll} data-testid="broadcast-confirm-send">Oui, envoyer</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      {history.items.length > 0 && <History data={history} />}
    </div>
  );
};
