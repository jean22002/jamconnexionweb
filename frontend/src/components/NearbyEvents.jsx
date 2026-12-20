import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { CalendarDays, MapPin } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const API = process.env.REACT_APP_BACKEND_URL;
const fmt = (d) => new Date(`${d}T12:00:00`).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric', month: 'short' });

const EventRow = ({ e, i }) => (
  <Link to={`/venue/${e.venue_id}`} data-testid={`nearby-event-${i}`}
    className="flex items-center gap-4 p-3 rounded-xl border border-white/10 hover:border-primary/50 hover:bg-white/5 transition-colors">
    <div className="text-center min-w-[64px]">
      <p className="text-xs uppercase text-primary font-semibold">{e.kind}</p>
      <p className="text-sm font-semibold">{fmt(e.date)}</p>
      {e.start_time && <p className="text-xs text-muted-foreground">{e.start_time}</p>}
    </div>
    <div className="flex-1 min-w-0">
      <p className="font-medium truncate">{e.title}</p>
      <p className="text-sm text-muted-foreground truncate flex items-center gap-1">
        <MapPin className="w-3.5 h-3.5 flex-shrink-0" />{e.venue_name} · {e.city}
      </p>
    </div>
    <span className={`text-xs px-2 py-1 rounded-full whitespace-nowrap ${e.in_my_city ? 'bg-primary/20 text-primary' : 'bg-white/10 text-muted-foreground'}`}>
      {e.in_my_city ? 'Dans ma ville' : `${e.distance_km} km`}
    </span>
  </Link>
);

export const NearbyEvents = () => {
  const { token } = useAuth();
  const [data, setData] = useState(null);
  const [all, setAll] = useState(false);
  useEffect(() => {
    if (!token) return;
    axios.get(`${API}/api/events/nearby`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => setData(r.data)).catch(() => setData({ center: null, events: [] }));
  }, [token]);
  if (!data) return null;

  return (
    <section className="glassmorphism rounded-2xl p-5 mb-6" data-testid="nearby-events">
      <h2 className="font-heading font-semibold text-lg flex items-center gap-2 mb-3">
        <CalendarDays className="w-5 h-5 text-primary" />
        Près de chez moi{data.center?.city ? ` · ${data.center.city} et ${data.center.radius_km} km autour` : ''}
      </h2>
      {!data.center ? (
        <p className="text-sm text-muted-foreground" data-testid="nearby-events-no-city">Ajoutez votre ville dans votre profil pour voir les concerts près de chez vous.</p>
      ) : data.events.length === 0 ? (
        <p className="text-sm text-muted-foreground" data-testid="nearby-events-empty">Aucun événement prévu autour de vous pour le moment.</p>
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
