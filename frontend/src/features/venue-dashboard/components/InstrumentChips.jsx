const INSTRUMENTS = ["Batterie", "Ampli guitare", "Ampli basse", "Clavier / Piano", "Micros", "Sono / Système son", "Table de mixage",
  "Retours de scène", "Guitare", "Basse", "Percussions / Cajon", "Platines DJ", "Pupitres", "Pieds de micro"];

// Instruments et matériel déjà sur place (étiquettes à cocher + ajout libre)
export const InstrumentChips = ({ value, onChange, testId = "instrument-chips" }) => {
  const selected = Array.isArray(value) ? value : [];
  const shown = [...new Set([...INSTRUMENTS, ...selected])];
  const toggle = (s) => onChange(selected.includes(s) ? selected.filter((x) => x !== s) : [...selected, s]);
  const addOther = (e) => {
    const v = e.target.value.trim();
    if (e.key === "Enter" && v) {
      e.preventDefault();
      if (!selected.includes(v)) onChange([...selected, v]);
      e.target.value = "";
    }
  };
  return (
    <div className="space-y-2" data-testid={testId}>
      <div className="flex flex-wrap gap-2">
        {shown.map((s) => (
          <button key={s} type="button" onClick={() => toggle(s)} aria-pressed={selected.includes(s)} data-testid={`${testId}-${s}`}
            className={`px-3 py-1 rounded-full text-xs border transition-colors ${selected.includes(s) ? "bg-secondary/25 border-secondary/60 text-white" : "border-white/15 text-muted-foreground hover:border-secondary/40"}`}>
            {selected.includes(s) ? "✓ " : ""}{s}
          </button>
        ))}
      </div>
      <input onKeyDown={addOther} placeholder="Autre matériel (Entrée pour ajouter)" data-testid={`${testId}-other`}
        className="w-full rounded-md bg-black/20 border border-white/10 px-3 py-1.5 text-xs" />
    </div>
  );
};
