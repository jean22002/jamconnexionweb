import { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { ArrowLeft, CheckCircle2, ShieldCheck, Crown } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Checkbox } from '../components/ui/checkbox';
import { GusoFields, gusoApi, authHeaders, errMsg, PRIVACY_TEXT, GUSO_STATUS_STYLE, frDay } from '../components/guso/GusoFields';

// Build 326 — page authentifiée liée à UNE demande et à SON destinataire
export default function GusoRequestPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [r, setR] = useState(null);
  const [form, setForm] = useState({});
  const [fn, setFn] = useState('');
  const [ok, setOk] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [done, setDone] = useState('');

  useEffect(() => {
    axios.get(gusoApi(`/requests/${id}`), { headers: authHeaders() })
      .then((res) => { setR(res.data); setForm(res.data.profile.data); setFn(res.data.function ? `Musicien ${res.data.function}` : res.data.profile.data.function || ''); })
      .catch((e) => setError(errMsg(e, 'Demande introuvable')));
  }, [id]);

  const transmit = async () => {
    if (busy || !ok) return;
    setBusy(true);
    try {
      const res = await axios.post(gusoApi(`/requests/${id}/transmit`), { profile: form, function: fn, confirm: true }, { headers: authHeaders() });
      setDone(res.data.message);
      setR({ ...r, status: 'transmitted', status_label: 'Informations transmises' });
    } catch (e) {
      toast.error(errMsg(e, 'Transmission impossible'));
      const res = await axios.get(gusoApi(`/requests/${id}`), { headers: authHeaders() }).catch(() => null);
      if (res) setR(res.data);
    } finally { setBusy(false); }
  };

  const back = () => (window.history.length > 1 ? navigate(-1) : navigate('/musician'));
  if (error) return <div className="min-h-screen flex items-center justify-center p-6"><p className="text-red-400" data-testid="guso-request-error">{error}</p></div>;
  if (!r) return <div className="min-h-screen flex items-center justify-center"><div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" /></div>;
  const open = ['pending', 'incomplete'].includes(r.status) && !done;

  return (
    <div className="min-h-screen bg-background px-4 py-8">
      <div className="max-w-2xl mx-auto space-y-6" data-testid="guso-request-page">
        <button onClick={back} className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground" data-testid="guso-request-back"><ArrowLeft className="w-4 h-4" />Retour</button>
        <div className="glassmorphism rounded-2xl p-6 space-y-3">
          <div className="flex items-center gap-3"><ShieldCheck className="w-6 h-6 text-primary" /><h1 className="font-heading text-2xl font-bold">Informations GUSO demandées</h1></div>
          <dl className="grid sm:grid-cols-3 gap-3 text-sm">
            <div><dt className="text-muted-foreground">Établissement employeur</dt><dd className="font-semibold" data-testid="guso-request-venue">{r.venue_name}</dd></div>
            <div><dt className="text-muted-foreground">Groupe / projet</dt><dd className="font-semibold" data-testid="guso-request-band">{r.band_name || '—'}</dd></div>
            <div><dt className="text-muted-foreground">Date du concert</dt><dd className="font-semibold" data-testid="guso-request-date">{frDay(r.concert_date)}</dd></div>
          </dl>
          <span className={`inline-block text-xs px-2 py-1 rounded-full ${GUSO_STATUS_STYLE[r.status]}`} data-testid="guso-request-status">{r.status_label}</span>
          {r.incomplete_note && open && <p className="text-sm text-orange-300" data-testid="guso-request-note">Message de l'établissement : {r.incomplete_note}</p>}
        </div>

        {done || r.status === 'transmitted' ? (
          <div className="glassmorphism rounded-2xl p-6 flex gap-3 items-start" data-testid="guso-request-done">
            <CheckCircle2 className="w-6 h-6 text-green-400 shrink-0" />
            <p>{done || "Vos informations GUSO ont été transmises à l'établissement pour cette prestation."}</p>
          </div>
        ) : !open ? (
          <p className="text-muted-foreground" data-testid="guso-request-closed">Cette demande n'est plus active.</p>
        ) : !r.profile.is_pro ? (
          <div className="glassmorphism rounded-2xl p-6 space-y-3" data-testid="guso-request-pro-required">
            <p className="flex gap-2"><Crown className="w-5 h-5 text-cyan-300" />La transmission via l'Assistant GUSO est réservée aux musiciens PRO.</p>
            <p className="text-sm text-muted-foreground">Vous pouvez aussi transmettre vos informations directement à l'établissement, en dehors de Jam Connexion.</p>
            <Button asChild className="rounded-full"><Link to="/tarifs" data-testid="guso-request-go-pro">Découvrir Musicien PRO</Link></Button>
          </div>
        ) : (
          <div className="glassmorphism rounded-2xl p-6 space-y-5">
            <p className="text-sm text-muted-foreground">{PRIVACY_TEXT}</p>
            {r.profile.missing.length > 0 && <p className="text-sm text-orange-300" data-testid="guso-request-missing">Complétez les champs marqués * pour pouvoir transmettre.</p>}
            <GusoFields value={form} onChange={setForm} profile={r.profile} />
            <div className="space-y-1">
              <label className="text-sm" htmlFor="guso-fn">Emploi pour cette prestation</label>
              <Input id="guso-fn" value={fn} maxLength={80} onChange={(e) => setFn(e.target.value)} className="bg-black/20 border-white/10" data-testid="guso-request-function" />
            </div>
            <label className="flex gap-3 items-start rounded-xl border border-primary/30 bg-primary/5 p-3 text-sm cursor-pointer">
              <Checkbox checked={ok} onCheckedChange={(v) => setOk(!!v)} data-testid="guso-request-consent" />
              <span>J'accepte que ces informations soient transmises à <strong>{r.venue_name}</strong>, uniquement pour préparer ma déclaration GUSO de la prestation du {frDay(r.concert_date)}. Elles lui restent accessibles 12 mois après le concert. Elles seront aussi enregistrées dans ma rubrique privée.</span>
            </label>
            <Button onClick={transmit} disabled={busy || !ok} className="w-full rounded-full" data-testid="guso-request-transmit">Confirmer et transmettre mes informations</Button>
          </div>
        )}
      </div>
    </div>
  );
}
