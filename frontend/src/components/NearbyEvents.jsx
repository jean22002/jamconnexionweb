import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { CalendarDays, MapPin, Mic2, Ticket } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const API = process.env.REACT_APP_BACKEND_URL;
const RADII = [10, 30, 50];
const KIND_OPTIONS = [['concert', 'Concerts'], ['jams', 'Bœufs'], ['spectacle', 'Spectacles'], ['karaoke', 'Karaokés']];
const fmt = (d) => new Date(`${d}T12:00:00`).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric', month: 'short' });

const DistanceBadge = ({ e, className }) => (
  <span className={`text-xs px-2 py-1 rounded-full whitespace-nowrap flex-shrink-0 ${className} ${e.in_my_city ? 'bg-primary/20 text-primary' : 'bg-white/10 text-muted-foreground'}`}>
    {e.in_my_city ? 'Dans ma ville' : `${e.distance_km} km`}
  </span>
);

const EventRow = ({ e, i }) => (
  <Link to={`/venue/${e.venue_id}`} data-testid={`nearby-event-${i}`}
    className="flex items-center gap-3 sm:gap-4 p-3 rounded-xl border border-white/10 hover:border-primary/50 hover:bg-white/5 transition-colors">
    <div className="text-center min-w-[56px] sm:min-w-[64px] flex-shrink-0">
      <p className="text-xs uppercase text-primary font-semibold">{e.kind}</p>
      <p className="text-sm font-semibold">{fmt(e.date)}</p>
      {e.start_time && <p className="text-xs text-muted-foreground">{e.start_time}</p>}
    </div>
    <div className="flex-1 min-w-0">
      <p className="font-medium line-clamp-2 break-words" data-testid={`nearby-event-title-${i}`}>{e.title}</p>
      <p className="text-sm text-muted-foreground flex items-start gap-1">
        <MapPin className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" /><span className="line-clamp-2 break-words">{e.venue_name} · {e.city}</span>
      </p>
      {(e.performer || e.entry_price) && (
        <p className="text-sm flex flex-wrap items-center gap-x-3 gap-y-0.5 mt-0.5">
          {e.performer && <span className="flex items-start gap-1 text-secondary min-w-0" data-testid={`nearby-event-performer-${i}`}><Mic2 className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" /><span className="line-clamp-2 break-words">{e.performer}</span></span>}
          {e.entry_price && <span className="flex items-center gap-1 text-muted-foreground" data-testid={`nearby-event-price-${i}`}><Ticket className="w-3.5 h-3.5 flex-shrink-0" />Entrée : {e.entry_price}</span>}
        </p>
      )}
      <DistanceBadge e={e} className="inline-block sm:hidden mt-1" />
    </div>
    <DistanceBadge e={e} className="hidden sm:inline" />
  </Link>
);

export const NearbyEvents = () => {
  const { token, user } = useAuth();
  const key = `nearbyRadius:${user?.id || ''}`;
  const [radius, setRadius] = useState(() => Number(localStorage.getItem(key)) || 30);
  const [data, setData] = useState(null);
  const [all, setAll] = useState(false);
  const [kinds, setKinds] = useState(null);
  useEffect(() => {
    if (!token) return;
    localStorage.setItem(key, String(radius));
    const params = { radius, ...(kinds ? { kinds: kinds.join(',') } : {}) };
    axios.get(`${API}/api/events/nearby`, { params, headers: { Authorization: `Bearer ${token}` } })
      .then((r) => { setData(r.data); if (!kinds && r.data.kinds) setKinds(r.data.kinds); })
      .catch(() => setData({ center: null, events: [] }));
  }, [token, radius, key, kinds]);
  const toggleKind = (k) => {
    const cur = kinds || KIND_OPTIONS.map(([c]) => c);
    const next = cur.includes(k) ? cur.filter((x) => x !== k) : [...cur, k];
    if (next.length) { setAll(false); setKinds(next); }
  };
  if (!data) return null;

  return (
    <section className="glassmorphism rounded-2xl p-5 mb-6" data-testid="nearby-events">
      <div className="flex items-center justify-between gap-3 flex-wrap mb-3">
        <h2 className="font-heading font-semibold text-lg flex items-center gap-2">
          <CalendarDays className="w-5 h-5 text-primary" />
          Près de chez moi{data.center?.city ? ` · ${data.center.city} et ${data.center.radius_km} km autour` : ''}
        </h2>
        {data.center && (
          <div className="flex gap-1 bg-black/20 rounded-full p-1" role="group" aria-label="Rayon" data-testid="nearby-radius">
            {RADII.map((r) => (
              <button key={r} type="button" onClick={() => { setAll(false); setRadius(r); }} aria-pressed={radius === r}
                data-testid={`nearby-radius-${r}`}
                className={`px-3 py-1 rounded-full text-sm transition-colors ${radius === r ? 'bg-primary text-white' : 'text-muted-foreground hover:text-white'}`}>
                {r} km
              </button>
            ))}
          </div>
        )}
      </div>
      {data.center && (
        <div className="flex flex-wrap gap-2 mb-3" role="group" aria-label="Types d'événements" data-testid="nearby-kinds">
          {KIND_OPTIONS.map(([k, label]) => {
            const on = (kinds || []).includes(k);
            return (
              <button key={k} type="button" onClick={() => toggleKind(k)} aria-pressed={on} data-testid={`nearby-kind-${k}`}
                className={`px-3 py-1 rounded-full text-sm border transition-colors ${on ? 'bg-primary/20 border-primary text-white' : 'border-white/15 text-muted-foreground hover:text-white'}`}>
                {on ? '✓ ' : ''}{label}
              </button>
            );
          })}
        </div>
      )}
      {!data.center ? (
        <p className="text-sm text-muted-foreground" data-testid="nearby-events-no-city">Ajoutez votre ville dans votre profil pour voir les concerts près de chez vous.</p>
      ) : data.events.length === 0 ? (
        <p className="text-sm text-muted-foreground" data-testid="nearby-events-empty">Aucun événement de ce type prévu autour de vous pour le moment.</p>
      ) : (
        <div className="space-y-2">
          {(all ? data.events : data.events.slice(0, 4)).map((e, i) => <EventRow key={`${e.kind}-${e.id}`} e={e} i={i} />)}
          {data.events.length > 4 && (
            <button type="button" onClick={() => setAll((v) => !v)} className="text-sm text-primary hover:underline" data-testid="nearby-events-toggle">
              {all ? 'Voir moins' : `Voir les ${data.events.length} événements`}
            </button>
          )}
        </div>
      )}
    </section>
  );
};
