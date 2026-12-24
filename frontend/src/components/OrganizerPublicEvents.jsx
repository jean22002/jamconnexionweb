import { useEffect, useState } from "react";
import axios from "axios";
import { CalendarDays, MapPin } from "lucide-react";
import { NavigationButtons } from "./NavigationButtons";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const frDate = (d) => (d ? new Date(`${d}T12:00:00`).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" }) : "");

// Build 327 — fiche publique d'un festival / association : événements à venir, lieu réel et programmation publiée
export const OrganizerPublicEvents = ({ venueId }) => {
  const [events, setEvents] = useState([]);
  const [programs, setPrograms] = useState({});
  useEffect(() => {
    axios.get(`${API}/organizer-events/public`, { params: { venue_id: venueId } }).then(async (r) => {
      setEvents(r.data || []);
      const out = {};
      await Promise.all((r.data || []).filter((e) => e.program_published).map(async (e) => {
        out[e.id] = (await axios.get(`${API}/organizer-events/${e.id}/public`)).data.lineup;
      }));
      setPrograms(out);
    }).catch(() => {});
  }, [venueId]);
  if (!events.length) return null;
  return (
    <div className="glassmorphism rounded-2xl p-6 space-y-4" data-testid="organizer-public-events">
      <h2 className="font-heading font-semibold text-xl">🎪 Événements à venir</h2>
      {events.map((e) => (
        <div key={e.id} className="p-4 rounded-xl border border-white/10 space-y-2" data-testid={`public-event-${e.id}`}>
          <h3 className="font-semibold text-lg">{e.name}</h3>
          <p className="text-sm text-muted-foreground flex items-center gap-2"><CalendarDays className="w-4 h-4" />{frDate(e.start_date)}{e.end_date && e.end_date !== e.start_date ? ` → ${frDate(e.end_date)}` : ""}</p>
          <p className="text-sm text-muted-foreground flex items-center gap-2"><MapPin className="w-4 h-4" />{[e.location_name, e.address, e.city].filter(Boolean).join(", ")}</p>
          {e.latitude && <NavigationButtons latitude={e.latitude} longitude={e.longitude} address={[e.address, e.postal_code, e.city].filter(Boolean).join(" ")} />}
          {e.description && <p className="text-sm whitespace-pre-line">{e.description}</p>}
          {programs[e.id]?.length > 0 ? (
            <div className="pt-2" data-testid={`public-lineup-${e.id}`}>
              <p className="text-sm font-semibold mb-1">Programmation</p>
              {programs[e.id].map((l, i) => (
                <p key={i} className="text-sm pl-3 border-l border-primary/40">{frDate(l.date)}{l.time ? ` · ${l.time}` : ""}{l.stage ? ` · ${l.stage}` : ""} — <span className="font-medium">{l.artist}</span></p>
              ))}
            </div>
          ) : <p className="text-xs text-muted-foreground">Programmation bientôt annoncée</p>}
        </div>
      ))}
    </div>
  );
};
