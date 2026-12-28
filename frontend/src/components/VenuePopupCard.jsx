import { Music } from "lucide-react";

// Fiche au clic sur un lieu de la carte, comme sur l'app : photo, nom, ville, styles, lien profil
export const VenuePopupCard = ({ venue, distanceKm }) => (
  <div className="min-w-[230px] max-w-[260px] p-1" data-testid={`venue-popup-${venue.id}`}>
    <div className="flex items-center gap-3 mb-2">
      {venue.profile_image ? (
        <img src={venue.profile_image} alt={venue.name} className="w-14 h-14 rounded-xl object-cover flex-shrink-0" />
      ) : (
        <div className="w-14 h-14 rounded-xl bg-purple-100 flex items-center justify-center flex-shrink-0"><Music className="w-6 h-6 text-purple-600" /></div>
      )}
      <div className="min-w-0">
        <h3 className="font-semibold text-base text-gray-900 leading-tight">{venue.name}</h3>
        <p className="text-xs text-gray-600 mt-0.5">📍 {[venue.city, venue.postal_code].filter(Boolean).join(" ")}</p>
        {venue.venue_type && <p className="text-[11px] text-gray-500">{venue.venue_type}</p>}
      </div>
    </div>
    {venue.music_styles?.length > 0 && (
      <div className="flex flex-wrap gap-1 mb-2">
        {venue.music_styles.slice(0, 3).map((s) => (
          <span key={s} className="text-[11px] px-2 py-0.5 bg-purple-100 text-purple-700 rounded-full">{s}</span>
        ))}
        {venue.music_styles.length > 3 && <span className="text-[11px] text-gray-500">+{venue.music_styles.length - 3}</span>}
      </div>
    )}
    {distanceKm != null && <p className="text-xs text-purple-600 font-medium mb-1">📍 {Number(distanceKm).toFixed(1).replace(".", ",")} km</p>}
    <a href={`/venue/${venue.id}`} onClick={(e) => { e.stopPropagation(); e.preventDefault(); window.location.assign(`/venue/${venue.id}`); }} className="text-sm font-semibold text-cyan-600 hover:underline" data-testid={`venue-popup-link-${venue.id}`}>
      Voir le profil →
    </a>
  </div>
);
