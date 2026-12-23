import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { CalendarCheck, MessageSquare, Send, X } from 'lucide-react';
import { Button } from '../ui/button';
import { Textarea } from '../ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '../ui/dialog';
import { AvailabilityCalendar } from './AvailabilityCalendar';

const API = process.env.REACT_APP_BACKEND_URL;
const MIN = 50;
export const frDate = (d) => (d ? `${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(0, 4)}` : '');
export const STATUS_STYLE = {
  pending: 'bg-amber-500/20 text-amber-300', interested: 'bg-green-500/20 text-green-300',
  declined: 'bg-red-500/20 text-red-300', cancelled: 'bg-white/10 text-muted-foreground',
};

export const contactUrl = (userId, p) => `/messages?to=${encodeURIComponent(userId)}&name=${encodeURIComponent(p.band_name || '')}&subject=${encodeURIComponent(`Proposition de prestation du ${frDate(p.date)} — ${p.band_name}`)}`;

const ProposeDialog = ({ bandId, date, token, onClose, onSent }) => {
  const [msg, setMsg] = useState('');
  const [busy, setBusy] = useState(false);
  const len = msg.trim().replace(/[ \t]+/g, ' ').length;
  const send = async () => {
    if (busy || len < MIN) return;
    setBusy(true);
    try {
      await axios.post(`${API}/api/bands/${encodeURIComponent(bandId)}/proposals`, { date, message: msg }, { headers: { Authorization: `Bearer ${token}` } });
      toast.success('Votre proposition a bien été transmise. Vous recevrez une notification si le groupe ou projet est intéressé.');
      onSent();
    } catch (e) {
      toast.error(e?.response?.data?.detail?.toString() || "Envoi impossible, réessayez");
      setBusy(false);
    }
  };
  return (
    <Dialog open onOpenChange={(o) => !o && !busy && onClose()}>
      <DialogContent className="glassmorphism border-white/10 max-w-md" data-testid="propose-dialog">
        <DialogHeader>
          <DialogTitle>Proposer une prestation</DialogTitle>
          <DialogDescription data-testid="propose-date">Le {frDate(date)}</DialogDescription>
        </DialogHeader>
        <label className="text-sm font-medium" htmlFor="propose-message">Décrivez votre proposition</label>
        <Textarea id="propose-message" rows={6} maxLength={3000} value={msg} onChange={(e) => setMsg(e.target.value)}
          placeholder="Présentez votre événement, vos horaires envisagés et vos conditions de prestation." data-testid="propose-message" />
        <p className={`text-xs ${len < MIN ? 'text-amber-300' : 'text-green-400'}`} data-testid="propose-counter">
          {len < MIN ? `${len} / ${MIN} caractères minimum` : `${len} caractères`}
        </p>
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose} disabled={busy} data-testid="propose-cancel">Annuler</Button>
          <Button onClick={send} disabled={busy || len < MIN} className="rounded-full" data-testid="propose-send"><Send className="w-4 h-4 mr-2" />Envoyer ma proposition</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};

// Bouton « Consulter les disponibilités » (établissements en essai ou abonnés)
export const VenueAvailabilityButton = ({ band }) => {
  const token = localStorage.getItem('token');
  const [open, setOpen] = useState(false);
  const [date, setDate] = useState(null);
  const [reload, setReload] = useState(0);
  if (!band?.availability_shared) return null;
  return (
    <>
      <Button variant="outline" className="rounded-full" onClick={() => setOpen(true)} data-testid="venue-availability-btn">
        <CalendarCheck className="w-4 h-4 mr-2" /> Consulter les disponibilités
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="glassmorphism border-white/10 max-w-lg" data-testid="venue-availability-dialog">
          <DialogHeader>
            <DialogTitle>Disponibilités — {band.name}</DialogTitle>
            <DialogDescription>Cliquez sur une date disponible (verte) pour proposer une prestation. Les dates en orange sont celles que vous avez déjà proposées à ce groupe (★ : le groupe est intéressé).</DialogDescription>
          </DialogHeader>
          <AvailabilityCalendar bandId={band.id} token={token} onDayClick={(d) => setDate(d)} reloadKey={reload} withProposed />
        </DialogContent>
      </Dialog>
      {date && <ProposeDialog bandId={band.id} date={date} token={token} onClose={() => setDate(null)} onSent={() => { setDate(null); setReload((r) => r + 1); }} />}
    </>
  );
};

// « Mes propositions de prestations » (établissement)
export const VenueProposals = ({ token, autoOpen = false }) => {
  const navigate = useNavigate();
  const [open, setOpen] = useState(autoOpen);
  const [items, setItems] = useState(null);
  const headers = { Authorization: `Bearer ${token}` };
  const load = () => axios.get(`${API}/api/venues/me/proposals`, { headers }).then((r) => setItems(r.data)).catch(() => setItems([]));
  useEffect(() => { if (open) load(); }, [open]); // eslint-disable-line react-hooks/exhaustive-deps
  const cancel = async (p) => {
    if (!window.confirm('Annuler cette proposition ?')) return;
    try { await axios.post(`${API}/api/proposals/${p.id}/cancel`, {}, { headers }); toast.success('Proposition annulée'); load(); }
    catch (e) { toast.error(e?.response?.data?.detail?.toString() || 'Annulation impossible'); }
  };
  return (
    <>
      <Button variant="outline" className="rounded-full" onClick={() => setOpen(true)} data-testid="venue-proposals-btn">
        <Send className="w-4 h-4 mr-2" /> Mes propositions de prestations
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="glassmorphism border-white/10 max-w-2xl max-h-[85vh] overflow-y-auto" data-testid="venue-proposals-dialog">
          <DialogHeader><DialogTitle>Mes propositions de prestations</DialogTitle></DialogHeader>
          {!items ? <p className="text-muted-foreground">Chargement…</p> : !items.length ? (
            <p className="text-muted-foreground py-6 text-center" data-testid="venue-proposals-empty">Aucune proposition envoyée. Ouvrez le profil d'un groupe qui partage ses disponibilités pour lui proposer une date.</p>
          ) : items.map((p) => (
            <div key={p.id} className="border border-white/10 rounded-xl p-4 space-y-2" data-testid={`venue-proposal-${p.id}`}>
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-semibold flex-1">{p.band_name} · {frDate(p.date)}</span>
                <span className={`text-xs px-2 py-1 rounded-full ${STATUS_STYLE[p.status]}`} data-testid={`venue-proposal-status-${p.id}`}>{p.status_label}</span>
              </div>
              <p className="text-xs text-muted-foreground">Envoyée le {new Date(p.created_at).toLocaleDateString('fr-FR')}</p>
              <p className="text-sm whitespace-pre-line">{p.message}</p>
              <div className="flex flex-wrap gap-2">
                {p.status === 'interested' && (
                  <Button size="sm" className="rounded-full" onClick={() => navigate(contactUrl(p.admin_user_id, p))} data-testid={`venue-proposal-contact-${p.id}`}>
                    <MessageSquare className="w-4 h-4 mr-1" /> Contacter le groupe / projet
                  </Button>
                )}
                {['pending', 'interested'].includes(p.status) && (
                  <Button size="sm" variant="ghost" className="rounded-full text-red-400" onClick={() => cancel(p)} data-testid={`venue-proposal-cancel-${p.id}`}>
                    <X className="w-4 h-4 mr-1" /> Annuler
                  </Button>
                )}
              </div>
            </div>
          ))}
        </DialogContent>
      </Dialog>
    </>
  );
};
