import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { Lock, Inbox } from 'lucide-react';
import { Switch } from '../ui/switch';
import { Button } from '../ui/button';
import { AvailabilityCalendar } from './AvailabilityCalendar';
import { frDate, STATUS_STYLE } from './VenueAvailability';

const API = process.env.REACT_APP_BACKEND_URL;

const ReceivedProposals = ({ bandId, token }) => {
  const [items, setItems] = useState(null);
  useEffect(() => {
    let live = true;
    axios.get(`${API}/api/bands/${encodeURIComponent(bandId)}/proposals`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => live && setItems(r.data)).catch(() => live && setItems([]));
    return () => { live = false; };
  }, [bandId, token]);
  const pending = (items || []).filter((p) => p.status === 'pending').length;
  return (
    <div className="space-y-3" data-testid="received-proposals">
      <h3 className="font-heading font-semibold flex items-center gap-2">
        <Inbox className="w-5 h-5 text-primary" /> Propositions de prestations reçues
        {pending > 0 && <span className="text-xs bg-primary text-white rounded-full px-2 py-0.5" data-testid="received-proposals-badge">{pending}</span>}
      </h3>
      {!items ? <p className="text-sm text-muted-foreground">Chargement…</p> : !items.length ? (
        <p className="text-sm text-muted-foreground" data-testid="received-proposals-empty">Aucune proposition reçue pour ce projet.</p>
      ) : items.map((p) => (
        <div key={p.id} className="border border-white/10 rounded-xl p-4 space-y-2" data-testid={`received-proposal-${p.id}`}>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold flex-1">{p.venue_name}{p.venue_city ? ` · ${p.venue_city}` : ''} — {frDate(p.date)}</span>
            <span className={`text-xs px-2 py-1 rounded-full ${STATUS_STYLE[p.status]}`}>{p.status_label}</span>
          </div>
          <p className="text-sm whitespace-pre-line line-clamp-4">{p.message}</p>
          <div className="flex flex-wrap gap-2">
            <Link to={`/propositions/${p.id}`}><Button size="sm" className="rounded-full" data-testid={`received-proposal-open-${p.id}`}>{p.status === 'pending' ? 'Répondre' : 'Voir'}</Button></Link>
            <Link to={`/venue/${p.venue_id}`}><Button size="sm" variant="outline" className="rounded-full">Consulter l'établissement</Button></Link>
          </div>
        </div>
      ))}
    </div>
  );
};

// Build 325 — rubrique admin « Confidentialité du planning »
export const BandAvailabilityAdmin = ({ bandId, token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [share, setShare] = useState(null);
  const [isPublic, setIsPublic] = useState(true);
  const [reload, setReload] = useState(0);
  useEffect(() => {
    let live = true;
    axios.get(`${API}/api/bands/${encodeURIComponent(bandId)}/availability-settings`, { headers })
      .then((r) => { if (live) { setShare(r.data.share); setIsPublic(r.data.is_public !== false); } })
      .catch(() => live && setShare(false));
    return () => { live = false; };
  }, [bandId]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggleShare = async (v) => {
    setShare(v);
    try { await axios.put(`${API}/api/bands/${encodeURIComponent(bandId)}/availability-settings`, { share: v }, { headers }); toast.success(v ? 'Disponibilités partagées avec les établissements' : 'Partage désactivé'); }
    catch { setShare(!v); toast.error('Enregistrement impossible'); }
  };
  // Sélection locale des dates, enregistrée en une fois
  const [pending, setPending] = useState({});
  const [saving, setSaving] = useState(false);
  const clearOnLoad = useRef(false);
  const onLoaded = () => { if (clearOnLoad.current) { clearOnLoad.current = false; setPending({}); setSaving(false); } };
  const count = Object.keys(pending).length;
  const toggleDay = (date, status) => setPending((p) => {
    const next = { ...p };
    if (next[date]) delete next[date]; else next[date] = status === 'available' ? 'blocked' : 'available';
    return next;
  });
  const saveDays = async () => {
    const entries = Object.entries(pending);
    setSaving(true);
    try {
      const r = await axios.post(`${API}/api/bands/${encodeURIComponent(bandId)}/availability/batch`, {
        block: entries.filter(([, s]) => s === 'blocked').map(([d]) => d),
        unblock: entries.filter(([, s]) => s === 'available').map(([d]) => d),
      }, { headers });
      const n = r.data.blocked.length + r.data.unblocked.length;
      toast.success(`${n} date${n > 1 ? 's' : ''} enregistrée${n > 1 ? 's' : ''}`);
      if (r.data.skipped.length) toast.warning(`${r.data.skipped.length} date(s) déjà prise(s) par un événement, non modifiée(s)`);
      clearOnLoad.current = true;
      setReload((x) => x + 1);
    } catch (e) {
      toast.error(e?.response?.data?.detail?.toString() || 'Enregistrement impossible');
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 mt-8 pt-6 border-t border-white/10" data-testid="band-availability-admin">
      <div className="space-y-2">
        <h3 className="font-heading font-semibold flex items-center gap-2"><Lock className="w-5 h-5 text-primary" /> Confidentialité du planning</h3>
        <label className="flex items-start gap-3 cursor-pointer">
          <Switch checked={!!share} disabled={share === null} onCheckedChange={toggleShare} data-testid="availability-share-switch" />
          <span>
            <span className="font-medium block">Partager mes disponibilités avec les établissements</span>
            <span className="text-sm text-muted-foreground">Autorisez les établissements à consulter vos dates disponibles et à vous proposer des prestations. Les détails et lieux de vos concerts restent strictement confidentiels.</span>
          </span>
        </label>
        {share && !isPublic && <p className="text-xs text-amber-300" data-testid="availability-not-public">Ce projet n'est pas public : les établissements ne le voient pas dans le répertoire des groupes. Rendez-le public dans ses paramètres pour recevoir des propositions.</p>}
      </div>
      <div className="space-y-2">
        <p className="text-sm text-muted-foreground">Vos dates sont calculées à partir du planning du groupe. Touchez les dates vertes à marquer indisponibles (ou une date marquée pour la libérer), puis cliquez sur « Enregistrer ». {share ? '' : '(Visible par les établissements uniquement si le partage est activé.)'}</p>
        <div className="max-w-md"><AvailabilityCalendar bandId={bandId} token={token} clickable={['available', 'blocked']} withBlocked onDayClick={toggleDay} reloadKey={reload} overrides={pending} onLoaded={onLoaded} /></div>
        {count > 0 && (
          <div className="max-w-md flex items-center gap-2 rounded-xl border border-primary/40 bg-primary/10 p-3" data-testid="availability-pending-bar">
            <span className="text-sm flex-1" data-testid="availability-pending-count">{count} date{count > 1 ? 's' : ''} modifiée{count > 1 ? 's' : ''}</span>
            <Button size="sm" variant="outline" className="rounded-full" disabled={saving} onClick={() => setPending({})} data-testid="availability-cancel-btn">Annuler</Button>
            <Button size="sm" className="rounded-full" disabled={saving} onClick={saveDays} data-testid="availability-save-btn">{saving ? 'Enregistrement…' : 'Enregistrer'}</Button>
          </div>
        )}
      </div>
      <ReceivedProposals bandId={bandId} token={token} />
    </div>
  );
};
