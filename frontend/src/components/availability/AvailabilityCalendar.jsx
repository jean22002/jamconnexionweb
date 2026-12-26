import { useEffect, useState, useCallback } from 'react';
import axios from 'axios';
import { ChevronLeft, ChevronRight, Loader2 } from 'lucide-react';
import { Button } from '../ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const WEEK = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'];
const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
export const STATUS = {
  available: { label: 'Disponible', cls: 'bg-green-500/25 border-green-500/60 text-green-200 hover:bg-green-500/40', mark: '✓' },
  unavailable: { label: 'Indisponible', cls: 'bg-red-500/25 border-red-500/50 text-red-200', mark: '✕' },
  blocked: { label: 'Indisponible (marqué par vous)', cls: 'bg-red-500/25 border-red-400 border-dashed text-red-200', mark: '✕' },
  past: { label: 'Date passée', cls: 'bg-white/5 border-white/10 text-muted-foreground/50', mark: '' },
  unknown: { label: 'Non communiquée', cls: 'bg-white/5 border-white/10 text-muted-foreground/50', mark: '?' },
  proposed: { label: 'Déjà proposée par vous', cls: 'bg-amber-500/25 border-amber-400 text-amber-100 ring-1 ring-amber-400/60', mark: '✉' },
};
const PROPOSAL_FR = { pending: 'proposition en attente de réponse', interested: 'le groupe est intéressé', declined: 'proposition déclinée' };
const ACTIVE = ['pending', 'interested'];

const monthKey = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;

const Legend = ({ withBlocked, withProposed }) => (
  <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground" data-testid="availability-legend">
    {['available', 'unavailable', ...(withBlocked ? ['blocked'] : []), ...(withProposed ? ['proposed'] : []), 'unknown'].map((s) => (
      <span key={s} className="flex items-center gap-1.5">
        <span className={`w-4 h-4 rounded border flex items-center justify-center text-[10px] ${STATUS[s].cls}`}>{STATUS[s].mark}</span>
        {s === 'unknown' ? 'Passée / non communiquée' : STATUS[s].label}
      </span>
    ))}
  </div>
);

// Build 325 — calendrier anonymisé : uniquement des dates et des statuts
export const AvailabilityCalendar = ({ bandId, token, clickable = ['available'], onDayClick, withBlocked = false, withProposed = false, reloadKey = 0, overrides = {}, onLoaded }) => {
  const now = new Date();
  const [month, setMonth] = useState(new Date(now.getFullYear(), now.getMonth(), 1));
  const [days, setDays] = useState(null);
  const [proposals, setProposals] = useState({});
  const [error, setError] = useState('');
  const min = new Date(now.getFullYear(), now.getMonth(), 1);
  const max = new Date(now.getFullYear() + 1, now.getMonth(), 1);

  const load = useCallback((isLive) => {
    setError('');
    axios.get(`${API}/api/bands/${encodeURIComponent(bandId)}/availability`, { params: { month: monthKey(month) }, headers: { Authorization: `Bearer ${token}` } })
      .then((r) => {
        if (!isLive()) return;
        setDays(Object.fromEntries(r.data.days.map((d) => [d.date, d.status])));
        setProposals(Object.fromEntries(r.data.days.filter((d) => d.proposal).map((d) => [d.date, d.proposal])));
        onLoaded?.();
      })
      .catch((e) => isLive() && setError(e?.response?.data?.detail?.toString() || 'Impossible de charger les disponibilités'));
  }, [bandId, token, month]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setDays(null); }, [month]);
  useEffect(() => {
    let live = true;
    load(() => live);
    return () => { live = false; };
  }, [load, reloadKey]);

  const first = (month.getDay() + 6) % 7;
  const count = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const cells = [...Array(first).fill(null), ...Array.from({ length: count }, (_, i) => `${monthKey(month)}-${String(i + 1).padStart(2, '0')}`)];
  const shift = (n) => setMonth(new Date(month.getFullYear(), month.getMonth() + n, 1));

  return (
    <div className="space-y-3" data-testid="availability-calendar">
      <div className="flex items-center justify-between">
        <Button size="icon" variant="ghost" disabled={month <= min} onClick={() => shift(-1)} aria-label="Mois précédent" data-testid="availability-prev"><ChevronLeft className="w-5 h-5" /></Button>
        <p className="font-heading font-semibold capitalize" data-testid="availability-month">{MONTHS[month.getMonth()]} {month.getFullYear()}</p>
        <Button size="icon" variant="ghost" disabled={month >= max} onClick={() => shift(1)} aria-label="Mois suivant" data-testid="availability-next"><ChevronRight className="w-5 h-5" /></Button>
      </div>
      {error ? <p className="text-sm text-red-400 text-center py-8" data-testid="availability-error">{error}</p> : !days ? (
        <div className="flex justify-center py-10"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : (
        <div className="grid grid-cols-7 gap-1 sm:gap-1.5">
          {WEEK.map((w) => <div key={w} className="text-center text-[11px] text-muted-foreground pb-1">{w}</div>)}
          {cells.map((d, i) => {
            if (!d) return <div key={`e${i}`} />;
            const base = overrides[d] || days[d] || 'unknown';
            const pending = !!overrides[d];
            const prop = proposals[d];
            const s = prop && ACTIVE.includes(prop) && base !== 'past' ? 'proposed' : base;
            const can = clickable.includes(s);
            const label = `${STATUS[s].label}${prop ? ` (${PROPOSAL_FR[prop]})` : ''}`;
            return (
              <button key={d} type="button" disabled={!can} onClick={() => onDayClick?.(d, s)}
                aria-label={`${Number(d.slice(8))} ${MONTHS[month.getMonth()]} : ${label}`} title={label}
                className={`aspect-square rounded-lg border text-xs sm:text-sm flex flex-col items-center justify-center transition-colors ${STATUS[s].cls} ${can ? 'cursor-pointer' : 'cursor-default'} ${pending ? 'ring-2 ring-primary ring-offset-1 ring-offset-background' : ''}`}
                data-testid={`availability-day-${d}`} data-status={s} data-pending={pending || undefined} data-proposal={prop || undefined}>
                <span className="font-medium">{Number(d.slice(8))}</span>
                <span className="text-[9px] leading-none opacity-80">{prop === 'interested' ? '★' : STATUS[s].mark}</span>
                {prop === 'declined' && <span className="text-[8px] leading-none text-red-300" data-testid={`availability-declined-${d}`}>déclinée</span>}
              </button>
            );
          })}
        </div>
      )}
      <Legend withBlocked={withBlocked} withProposed={withProposed} />
    </div>
  );
};
