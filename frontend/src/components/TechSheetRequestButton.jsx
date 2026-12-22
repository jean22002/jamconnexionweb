import { useCallback, useEffect, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { FileText, Loader2, CheckCircle2 } from 'lucide-react';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const headers = () => ({ Authorization: `Bearer ${localStorage.getItem('token')}` });

// Build 324y — état des demandes de fiche technique de l'établissement (partagé par les onglets)
let cache = null;
let cacheToken = null;
let inflight = null;
const listeners = new Set();
const refresh = () => {
  cacheToken = localStorage.getItem('token');
  inflight = axios.get(`${API}/api/venues/me/tech-sheet-requests`, { headers: headers() })
    .then((r) => { cache = r.data; listeners.forEach((l) => l(cache)); }).catch(() => {}).finally(() => { inflight = null; });
  return inflight;
};

const useRequests = () => {
  const [rows, setRows] = useState(cache || []);
  useEffect(() => {
    listeners.add(setRows);
    if (cacheToken !== localStorage.getItem('token')) { cache = null; setRows([]); }
    if (!cache && !inflight) refresh();
    return () => listeners.delete(setRows);
  }, []);
  return rows;
};

export const TechSheetRequestButton = ({ kind, eventId, performerRef, name }) => {
  const rows = useRequests();
  const [busy, setBusy] = useState(false);
  const req = rows.find((r) => r.event_id === eventId && r.performer_ref === performerRef);
  const tid = `tech-sheet-request-${eventId}-${performerRef}`;

  const ask = useCallback(async () => {
    setBusy(true);
    try {
      await axios.post(`${API}/api/tech-sheet-requests`, { kind, event_id: eventId, performer_ref: performerRef }, { headers: headers() });
      toast.success(`Demande envoyée à ${name} : vous recevrez la fiche par email dès son accord`);
      refresh();
    } catch (e) {
      toast.error(e?.response?.data?.detail || "La demande n'a pas pu être envoyée");
    } finally { setBusy(false); }
  }, [kind, eventId, performerRef, name]);

  const fresh = req && Date.now() - new Date(req.sent_at || req.created_at).getTime() < 24 * 3600 * 1000;
  if (req?.status === 'sent') {
    return (
      <p className="text-xs text-green-400 flex flex-wrap items-center gap-1" data-testid={`${tid}-sent`}>
        <CheckCircle2 className="w-3 h-3" /> Fiche technique de {name} reçue par email
        {!fresh && <button type="button" onClick={ask} disabled={busy} className="underline text-muted-foreground ml-1" data-testid={`${tid}-again`}>Redemander</button>}
      </p>
    );
  }
  if (req?.status === 'pending' && fresh) {
    return <p className="text-xs text-amber-300 flex items-center gap-1" data-testid={`${tid}-pending`}><FileText className="w-3 h-3" /> Fiche technique demandée à {name} — en attente de son accord</p>;
  }
  return (
    <Button type="button" size="sm" variant="outline" className="rounded-full text-xs h-auto min-h-8 py-1.5 max-w-full whitespace-normal text-left" disabled={busy} onClick={ask} data-testid={tid}>
      {busy ? <Loader2 className="w-3 h-3 mr-1 animate-spin" /> : <FileText className="w-3 h-3 mr-1" />}
      {req?.status === 'pending' ? 'Relancer la demande de fiche technique' : 'Demande de la fiche technique'}{name ? ` · ${name}` : ''}
    </Button>
  );
};
