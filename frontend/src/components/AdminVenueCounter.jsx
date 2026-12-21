import { useEffect, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Textarea } from './ui/textarea';
import { Switch } from './ui/switch';

const API = process.env.REACT_APP_BACKEND_URL;
const fmt = (iso) => (iso ? new Date(iso).toLocaleString('fr-FR') : '—');

export const AdminVenueCounter = ({ token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [data, setData] = useState(null);
  const [emails, setEmails] = useState('');
  const load = (d) => { setData(d); setEmails(d.excluded_emails.join('\n')); };

  useEffect(() => {
    axios.get(`${API}/api/admin/venue-counter`, { headers }).then((r) => load(r.data)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const reset = async () => {
    if (!window.confirm('Remettre le compteur des 200 premiers établissements à zéro ? Seuls les établissements inscrits à partir de maintenant compteront.')) return;
    try { load((await axios.post(`${API}/api/admin/venue-counter/reset`, {}, { headers })).data); toast.success('Compteur remis à zéro'); }
    catch { toast.error('Remise à zéro impossible'); }
  };
  const save = async () => {
    try { load((await axios.put(`${API}/api/admin/venue-counter/excluded`, { emails: emails.split(/[\s,;]+/) }, { headers })).data); toast.success('Emails exclus enregistrés'); }
    catch { toast.error('Enregistrement impossible'); }
  };

  const setOffer = async (active) => {
    if (!window.confirm(active ? 'Réactiver l\'offre 6 mois gratuits pour les nouveaux établissements ?' : 'Passer les NOUVEAUX établissements à 3 mois gratuits ? Ceux déjà inscrits gardent leurs 6 mois.')) return;
    try { load((await axios.put(`${API}/api/admin/venue-counter/early-offer`, { active }, { headers })).data); toast.success(active ? 'Offre 6 mois active' : 'Nouveaux établissements : 3 mois gratuits'); }
    catch { toast.error('Enregistrement impossible'); }
  };

  if (!data) return null;
  return (
    <Card data-testid="admin-venue-counter">
      <CardHeader><CardTitle>Compteur des 200 premiers établissements</CardTitle></CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-muted-foreground">Seuls les comptes <strong>établissement</strong> comptent (pas les musiciens ni les mélomanes), hors comptes de test et emails exclus.</p>
        <div className="flex flex-wrap items-center gap-4">
          <p className="text-3xl font-heading font-bold" data-testid="venue-counter-count">{data.count} / 200</p>
          <p className="text-xs text-muted-foreground" data-testid="venue-counter-reset-at">Remis à zéro le : {fmt(data.reset_at)}</p>
          <Button variant="outline" className="rounded-full" onClick={reset} data-testid="venue-counter-reset-btn">Remettre à zéro</Button>
        </div>
        <div className="flex items-center justify-between p-3 rounded-xl border border-white/10" data-testid="early-offer-block">
          <div>
            <p className="font-medium">Offre de lancement 6 mois gratuits</p>
            <p className={`text-xs ${data.early_offer_active ? 'text-green-400' : 'text-orange-400'}`} data-testid="early-offer-state">
              {data.early_offer_active ? 'Active : les nouveaux établissements reçoivent 6 mois gratuits' : 'Coupée : les nouveaux établissements reçoivent 3 mois gratuits'}
            </p>
            <p className="text-xs text-muted-foreground">Rien n'est automatique : vous recevez un email au 200e, puis vous coupez l'offre ici. +1 mois en annuel dans les deux cas.</p>
          </div>
          <Switch checked={data.early_offer_active} onCheckedChange={setOffer} data-testid="early-offer-switch" />
        </div>
        <div className="space-y-2">
          <p className="text-sm font-medium">Emails à ne jamais compter (un par ligne)</p>
          <Textarea rows={3} value={emails} onChange={(e) => setEmails(e.target.value)} data-testid="venue-counter-excluded" />
          <Button size="sm" className="rounded-full" onClick={save} data-testid="venue-counter-excluded-save">Enregistrer</Button>
        </div>
        {data.venues.length > 0 && (
          <div className="text-sm" data-testid="venue-counter-list">
            <p className="font-medium mb-1">Établissements comptés</p>
            <ol className="list-decimal pl-5 space-y-0.5 text-muted-foreground max-h-48 overflow-y-auto">
              {data.venues.map((v) => <li key={v.email}>{v.name || '—'} · {v.email} · {fmt(v.created_at)}</li>)}
            </ol>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
