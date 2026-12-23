import { useEffect, useState } from 'react';
import { useParams, useSearchParams, useNavigate, Link } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { ArrowLeft, Check, X, MessageSquare, AlertTriangle } from 'lucide-react';
import { Button } from '../components/ui/button';
import { frDate, STATUS_STYLE, contactUrl } from '../components/availability/VenueAvailability';

const API = process.env.REACT_APP_BACKEND_URL;

// Build 325 — page authentifiée : la réponse n'est enregistrée qu'après un clic explicite
export default function ProposalPage() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = localStorage.getItem('token');
  const headers = { Authorization: `Bearer ${token}` };
  const [p, setP] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const wanted = params.get('action');

  useEffect(() => {
    let live = true;
    axios.get(`${API}/api/proposals/${id}`, { headers }).then((r) => live && setP((cur) => (cur && cur.status !== 'pending' ? cur : r.data)))
      .catch((e) => live && setError(e?.response?.data?.detail?.toString() || 'Proposition introuvable'));
    return () => { live = false; };
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  const respond = async (action) => {
    setBusy(true);
    try {
      const r = await axios.post(`${API}/api/proposals/${id}/respond`, { action }, { headers });
      setP({ ...p, status: r.data.status, status_label: r.data.status_label });
      toast.success(action === 'interested' ? "L'établissement est prévenu de votre intérêt" : 'Proposition déclinée');
    } catch (e) { toast.error(e?.response?.data?.detail?.toString() || 'Réponse impossible'); }
    finally { setBusy(false); }
  };

  if (error) return <div className="min-h-screen flex items-center justify-center p-6"><p className="text-red-400" data-testid="proposal-error">{error}</p></div>;
  if (!p) return <div className="min-h-screen flex items-center justify-center"><div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" /></div>;
  const isAdmin = !!p.venue_id;

  return (
    <div className="min-h-screen bg-background px-4 py-10">
      <div className="max-w-xl mx-auto space-y-6" data-testid="proposal-page">
        <Button variant="ghost" onClick={() => (window.history.length > 1 ? navigate(-1) : navigate(isAdmin ? '/musician' : '/venue'))} data-testid="proposal-back-btn"><ArrowLeft className="w-4 h-4 mr-2" />Retour</Button>
        <div className="glassmorphism rounded-2xl p-6 space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="font-heading font-bold text-2xl flex-1">Proposition de prestation</h1>
            <span className={`text-xs px-2 py-1 rounded-full ${STATUS_STYLE[p.status]}`} data-testid="proposal-status">{p.status_label}</span>
          </div>
          <p>{isAdmin ? <>L'établissement <strong>{p.venue_name}</strong>{p.venue_city ? ` (${p.venue_city})` : ''} propose une prestation à <strong>{p.band_name}</strong></> : <>Votre proposition à <strong>{p.band_name}</strong></>} le <strong>{frDate(p.date)}</strong>.</p>
          <div className="bg-white/5 rounded-xl p-4 text-sm whitespace-pre-line" data-testid="proposal-message">{p.message}</div>
          {isAdmin && p.status === 'pending' && (
            <>
              {p.date_still_available === false && (
                <p className="text-sm text-amber-300 flex gap-2" data-testid="proposal-unavailable"><AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />Cette date n'est plus disponible dans votre planning : vous pouvez seulement décliner.</p>
              )}
              {wanted && <p className="text-sm text-muted-foreground">Confirmez votre réponse ci-dessous.</p>}
              <div className="flex flex-wrap gap-3">
                <Button className={`rounded-full ${wanted === 'interested' ? 'ring-2 ring-green-400' : ''}`} disabled={busy || p.date_still_available === false} onClick={() => respond('interested')} data-testid="proposal-interested-btn"><Check className="w-4 h-4 mr-2" />Cette proposition m'intéresse</Button>
                <Button variant="outline" className={`rounded-full ${wanted === 'declined' ? 'ring-2 ring-red-400' : ''}`} disabled={busy} onClick={() => respond('declined')} data-testid="proposal-decline-btn"><X className="w-4 h-4 mr-2" />Décliner la proposition</Button>
              </div>
              <p className="text-xs text-muted-foreground">Une réponse positive ne constitue pas une confirmation de concert. Elle permet simplement d'engager une discussion avec l'établissement.</p>
            </>
          )}
          {isAdmin && p.status === 'interested' && <p className="text-sm text-green-300">L'établissement a été prévenu et peut vous écrire dans la messagerie.</p>}
          {!isAdmin && p.status === 'interested' && (
            <Button className="rounded-full" onClick={() => navigate(contactUrl(p.admin_user_id, p))} data-testid="proposal-contact-btn"><MessageSquare className="w-4 h-4 mr-2" />Contacter le groupe / projet</Button>
          )}
          {isAdmin && <Link to={`/venue/${p.venue_id}`} className="text-sm text-primary underline block" data-testid="proposal-venue-link">Consulter l'établissement</Link>}
        </div>
      </div>
    </div>
  );
}
