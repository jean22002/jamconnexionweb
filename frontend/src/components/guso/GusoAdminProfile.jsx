import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { ShieldCheck, Trash2, ChevronDown, Crown, Lock } from 'lucide-react';
import { Button } from '../ui/button';
import { GusoFields, gusoApi, authHeaders, errMsg, PRIVACY_TEXT, GUSO_STATUS_STYLE, frDay } from './GusoFields';

const MyRequests = () => {
  const [items, setItems] = useState([]);
  useEffect(() => { axios.get(gusoApi('/my-requests'), { headers: authHeaders() }).then((r) => setItems(r.data)).catch(() => {}); }, []);
  if (!items.length) return null;
  return (
    <div className="space-y-2" data-testid="guso-my-requests">
      <p className="text-sm font-medium">Demandes des établissements</p>
      {items.map((r) => (
        <Link key={r.id} to={`/guso/demandes/${r.id}`} className="flex flex-wrap items-center gap-2 rounded-lg border border-white/10 p-3 hover:border-primary/50 text-sm" data-testid={`guso-my-request-${r.id}`}>
          <span className="flex-1">{r.venue_name} · {frDay(r.concert_date)} · {r.band_name}</span>
          <span className={`text-xs px-2 py-0.5 rounded-full ${GUSO_STATUS_STYLE[r.status]}`}>{r.status_label}</span>
        </Link>
      ))}
    </div>
  );
};

// Build 327v — visible pour tous, débloquée uniquement avec Musicien PRO
const LockedGuso = ({ profile, open, setOpen, erase }) => (
  <div className="rounded-2xl border border-white/10 bg-black/20 p-4 space-y-4 opacity-90" data-testid="guso-admin-profile">
    <button type="button" onClick={() => setOpen(!open)} className="w-full flex items-center gap-3 text-left" data-testid="guso-admin-toggle">
      <Lock className="w-5 h-5 text-cyan-300 shrink-0" />
      <span className="flex-1">
        <span className="font-semibold block">Informations administratives GUSO 🔒</span>
        <span className="text-xs text-cyan-300">Réservé à l'offre Musicien PRO</span>
      </span>
      <ChevronDown className={`w-4 h-4 transition-transform ${open ? 'rotate-180' : ''}`} />
    </button>
    {open && (
      <div className="space-y-3">
        <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3 text-sm flex gap-2" data-testid="guso-pro-locked">
          <Crown className="w-4 h-4 text-cyan-300 shrink-0 mt-0.5" />
          <span>Avec <strong>Musicien PRO</strong>, enregistrez vos informations GUSO dans une rubrique privée et chiffrée, puis transmettez-les en un clic aux établissements qui vous déclarent. Le badge « Déclarable GUSO » s'affiche aussi sur votre profil.</span>
        </div>
        <Button asChild className="rounded-full" data-testid="guso-unlock-pro"><Link to="/tarifs"><Crown className="w-4 h-4 mr-1" />Débloquer avec Musicien PRO</Link></Button>
        {profile.has_data && (
          <div className="text-xs text-muted-foreground space-y-2">
            <p>Des informations enregistrées précédemment sont conservées de façon privée et seront de nouveau accessibles avec l'offre PRO.</p>
            <Button variant="ghost" size="sm" onClick={erase} className="rounded-full text-red-400" data-testid="guso-admin-delete"><Trash2 className="w-4 h-4 mr-1" />Supprimer mes informations</Button>
          </div>
        )}
      </div>
    )}
  </div>
);

// Rubrique privée « Informations administratives GUSO » (facultative)
export const GusoAdminProfile = () => {
  const [open, setOpen] = useState(false);
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({});
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    axios.get(gusoApi('/profile'), { headers: authHeaders() }).then((r) => { setProfile(r.data); setForm(r.data.data); }).catch(() => {});
  }, []);
  if (!profile) return null;
  const save = async () => {
    setBusy(true);
    try {
      const r = await axios.put(gusoApi('/profile'), form, { headers: authHeaders() });
      setProfile(r.data); setForm(r.data.data);
      toast.success('Informations administratives enregistrées');
    } catch (e) { toast.error(errMsg(e, 'Enregistrement impossible')); } finally { setBusy(false); }
  };
  const erase = async () => {
    if (!window.confirm('Supprimer vos informations administratives GUSO ? Les transmissions déjà faites restent accessibles à l’établissement concerné jusqu’à la fin de leur durée d’accès.')) return;
    try {
      await axios.delete(gusoApi('/profile'), { headers: authHeaders() });
      const r = await axios.get(gusoApi('/profile'), { headers: authHeaders() });
      setProfile(r.data); setForm(r.data.data); toast.success('Informations supprimées');
    } catch (e) { toast.error(errMsg(e, 'Suppression impossible')); }
  };
  const done = profile.missing.length === 0;
  if (profile.locked) return <LockedGuso profile={profile} open={open} setOpen={setOpen} erase={erase} />;
  return (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-4 space-y-4" data-testid="guso-admin-profile">
      <button type="button" onClick={() => setOpen(!open)} className="w-full flex items-center gap-3 text-left" data-testid="guso-admin-toggle">
        <ShieldCheck className="w-5 h-5 text-primary shrink-0" />
        <span className="flex-1">
          <span className="font-semibold block">Informations administratives GUSO</span>
          <span className="text-xs text-muted-foreground">Facultatif · privé · {done ? 'dossier complet' : `${profile.missing.length} information(s) à compléter`}</span>
        </span>
        <ChevronDown className={`w-4 h-4 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground" data-testid="guso-privacy-text">{PRIVACY_TEXT}</p>
          {!profile.is_pro && (
            <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3 text-sm flex gap-2" data-testid="guso-pro-info">
              <Crown className="w-4 h-4 text-cyan-300 shrink-0 mt-0.5" />
              <span>Avec <strong>Musicien PRO</strong>, l'Assistant GUSO vous permet de transmettre ces informations en un clic aux établissements qui vous déclarent. <Link to="/tarifs" className="underline">Découvrir l'offre PRO</Link></span>
            </div>
          )}
          <GusoFields value={form} onChange={setForm} profile={profile} />
          <div className="flex flex-wrap gap-2">
            <Button onClick={save} disabled={busy} className="rounded-full" data-testid="guso-admin-save">Enregistrer</Button>
            <Button variant="ghost" onClick={erase} className="rounded-full text-red-400" data-testid="guso-admin-delete"><Trash2 className="w-4 h-4 mr-1" />Supprimer mes informations</Button>
          </div>
          <MyRequests />
        </div>
      )}
    </div>
  );
};
