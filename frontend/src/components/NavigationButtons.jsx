import React from 'react';

const GoogleMapsIcon = () => (
  <svg viewBox="0 0 24 24" className="w-6 h-6" aria-hidden="true">
    <path fill="#1A73E8" d="M12 2C8.1 2 5 5.1 5 9c0 5.2 7 13 7 13s7-7.8 7-13c0-3.9-3.1-7-7-7z" />
    <path fill="#EA4335" d="M12 2C9.8 2 7.9 3 6.6 4.6l3.2 3.2A2.9 2.9 0 0 1 12 6.1c.8 0 1.5.3 2.1.8l3.4-3.4A7 7 0 0 0 12 2z" />
    <path fill="#FBBC04" d="M6.6 4.6A7 7 0 0 0 5 9c0 1.6.5 3.3 1.3 5l3.6-3.6A2.9 2.9 0 0 1 9.8 7.8z" />
    <path fill="#34A853" d="M12 11.9a2.9 2.9 0 0 1-2.1-.9l-3.6 3.6C8.5 18.7 12 22 12 22s3.3-3.7 5.3-8.1L14 10.6c-.5.8-1.2 1.3-2 1.3z" />
    <circle cx="12" cy="9" r="2.6" fill="#fff" />
  </svg>
);

const WazeIcon = () => (
  <svg viewBox="0 0 24 24" className="w-6 h-6" aria-hidden="true">
    <path fill="#33CCFF" d="M20.5 10.6c0 4.2-3.6 7.2-8.1 7.2-1 0-2-.1-2.9-.4-.6 1.1-1.8 1.9-3.1 1.9-.6 0-1-.4-1-1 0-.3.1-.6.3-.8-1.5-1.3-2.4-3.2-2.4-5.4C3.3 6.3 7 3 11.9 3s8.6 3.3 8.6 7.6z" />
    <circle cx="9.3" cy="9.6" r="1.1" fill="#1a1a1a" />
    <circle cx="14.6" cy="9.6" r="1.1" fill="#1a1a1a" />
    <path d="M9 12.6c1.6 1.6 4.4 1.6 6 0" stroke="#1a1a1a" strokeWidth="1.2" fill="none" strokeLinecap="round" />
    <circle cx="8" cy="19.5" r="1.6" fill="#1a1a1a" />
    <circle cx="15.5" cy="19" r="1.6" fill="#1a1a1a" />
  </svg>
);

// Ouvre l'itinéraire vers l'établissement dans Google Maps ou Waze (position GPS, sinon adresse)
export const NavigationButtons = ({ latitude, longitude, address }) => {
  const hasCoords = latitude && longitude;
  const q = encodeURIComponent(address || "");
  if (!hasCoords && !address) return null;
  const google = hasCoords
    ? `https://www.google.com/maps/dir/?api=1&destination=${latitude},${longitude}`
    : `https://www.google.com/maps/dir/?api=1&destination=${q}`;
  const waze = hasCoords
    ? `https://waze.com/ul?ll=${latitude},${longitude}&navigate=yes`
    : `https://waze.com/ul?q=${q}&navigate=yes`;
  const cls = "w-11 h-11 flex items-center justify-center rounded-full bg-white shadow-md hover:scale-110 transition-transform";
  return (
    <div className="flex items-center gap-3" data-testid="venue-navigation-buttons">
      <span className="text-xs text-muted-foreground">Itinéraire :</span>
      <a href={google} target="_blank" rel="noopener noreferrer" className={cls} title="Itinéraire avec Google Maps" aria-label="Itinéraire avec Google Maps" data-testid="venue-nav-google-maps">
        <GoogleMapsIcon />
      </a>
      <a href={waze} target="_blank" rel="noopener noreferrer" className={cls} title="Itinéraire avec Waze" aria-label="Itinéraire avec Waze" data-testid="venue-nav-waze">
        <WazeIcon />
      </a>
    </div>
  );
};

export default NavigationButtons;
