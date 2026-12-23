import { useEffect, useState } from 'react';
import axios from 'axios';
import { ClipboardList } from 'lucide-react';
import { gusoApi, authHeaders, GUSO_STATUS_STYLE, frDay } from './GusoFields';

// Suivi GUSO pour l'administrateur du groupe / projet : statuts seulement, jamais les données des membres
export const BandGusoProgress = ({ bandId }) => {
  const [items, setItems] = useState([]);
  useEffect(() => {
    axios.get(gusoApi(`/bands/${encodeURIComponent(bandId)}/progress`), { headers: authHeaders() }).then((r) => setItems(r.data)).catch(() => setItems([]));
  }, [bandId]);
  if (!items.length) return null;
  return (
    <div className="glassmorphism rounded-2xl p-4 space-y-3" data-testid="band-guso-progress">
      <p className="font-semibold flex items-center gap-2"><ClipboardList className="w-5 h-5 text-primary" />Suivi GUSO des concerts</p>
      {items.map((c) => (
        <div key={c.concert_id} className="rounded-xl border border-white/10 p-3 space-y-2" data-testid={`band-guso-concert-${c.concert_id}`}>
          <p className="text-sm font-medium">{c.venue_name} · {frDay(c.date)}</p>
          <p className="text-xs text-primary" data-testid={`band-guso-counter-${c.concert_id}`}>{c.progress.label}</p>
          <div className="flex flex-wrap gap-2">
            {c.requests.map((r) => (
              <span key={r.id} className={`text-xs px-2 py-1 rounded-full ${GUSO_STATUS_STYLE[r.status]}`}>{r.display_name} · {r.status_label}</span>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
};
