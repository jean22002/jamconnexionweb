import React, { useState, useEffect, useRef } from 'react';
import { Input } from './ui/input';
import { MapPin } from 'lucide-react';

// Suggestions d'adresses officielles (Base Adresse Nationale) avec position GPS précise
export const AddressAutocomplete = ({ value, onChange, onSelect, placeholder = "Ex: 42 rue de la République, Lyon" }) => {
  const [suggestions, setSuggestions] = useState([]);
  const [open, setOpen] = useState(false);
  const typed = useRef(false);
  const wrapperRef = useRef(null);

  useEffect(() => {
    const q = (value || "").trim();
    if (!typed.current || q.length < 4) { setSuggestions([]); return; }
    const ctrl = new AbortController();
    const t = setTimeout(async () => {
      try {
        const r = await fetch(`https://api-adresse.data.gouv.fr/search/?q=${encodeURIComponent(q)}&limit=6&autocomplete=1`, { signal: ctrl.signal });
        const data = await r.json();
        setSuggestions(data.features || []);
        setOpen(true);
      } catch (e) { /* recherche annulée ou réseau indisponible */ }
    }, 300);
    return () => { clearTimeout(t); ctrl.abort(); };
  }, [value]);

  useEffect(() => {
    const close = (e) => { if (wrapperRef.current && !wrapperRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, []);

  const pick = (f) => {
    const p = f.properties;
    const [lon, lat] = f.geometry.coordinates;
    const ctx = (p.context || "").split(",").map(s => s.trim());
    typed.current = false;
    setOpen(false);
    setSuggestions([]);
    const typedNum = ((value || "").trim().match(/^(\d+\s*(bis|ter)?)\s/i) || [])[1];
    const street = p.type === "street" && typedNum ? `${typedNum} ${p.name}` : p.name;
    onSelect({
      address: p.type === "municipality" ? "" : street,
      city: p.city,
      postal_code: p.postcode,
      department: ctx[0] || "",
      region: ctx[2] || ctx[1] || "",
      latitude: lat,
      longitude: lon,
    });
  };

  return (
    <div ref={wrapperRef} className="relative">
      <Input
        value={value || ""}
        onChange={(e) => { typed.current = true; onChange(e.target.value); }}
        onFocus={() => suggestions.length > 0 && setOpen(true)}
        placeholder={placeholder}
        autoComplete="off"
        data-testid="venue-address-input"
        className="bg-black/20 border-white/10"
      />
      {open && suggestions.length > 0 && (
        <div data-testid="venue-address-suggestions" className="absolute z-50 w-full mt-1 bg-background border border-white/10 rounded-lg shadow-lg max-h-60 overflow-y-auto">
          {suggestions.map((f, i) => (
            <button
              type="button"
              key={f.properties.id || i}
              data-testid={`venue-address-suggestion-${i}`}
              onClick={() => pick(f)}
              className="w-full px-4 py-3 text-left hover:bg-white/5 transition-colors flex items-start gap-3 border-b border-white/5 last:border-0"
            >
              <MapPin className="w-4 h-4 mt-1 text-primary flex-shrink-0" />
              <div>
                <p className="font-medium">{f.properties.name}</p>
                <p className="text-sm text-muted-foreground">{f.properties.postcode} {f.properties.city} • {f.properties.context}</p>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

export default AddressAutocomplete;
