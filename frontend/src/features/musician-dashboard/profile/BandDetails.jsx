import { MapPin, Users, Clock, Music2, Headphones, Building2, Disc3, Receipt, Search, Eye, EyeOff, Mic2 } from "lucide-react";

const Chip = ({ children, tone = "default", testId }) => {
  const tones = {
    default: "bg-white/5 border-white/10 text-foreground/80",
    primary: "bg-primary/10 border-primary/30 text-primary",
    green: "bg-green-500/10 border-green-500/30 text-green-400",
    amber: "bg-amber-500/10 border-amber-500/30 text-amber-300",
  };
  return (
    <span data-testid={testId} className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs ${tones[tone]}`}>
      {children}
    </span>
  );
};

const Row = ({ icon: Icon, children }) => (
  <p className="flex items-center gap-2 text-sm text-muted-foreground">
    <Icon className="w-3.5 h-3.5 shrink-0" />
    <span>{children}</span>
  </p>
);

const PAYMENT_LABELS = { facture: "Facture", guso: "GUSO" };

export const BandDetails = ({ band, index }) => {
  const place = [band.city, band.department ? `(${band.department})` : null, band.region].filter(Boolean).join(" ");
  const payments = (band.payment_methods || []).map((p) => PAYMENT_LABELS[p] || p);
  return (
    <div className="mt-2 space-y-1.5" data-testid={`band-details-${index}`}>
      {place && <Row icon={MapPin}>{place}</Row>}
      {band.band_type !== "Solo" && band.members_count ? (
        <Row icon={Users}>{band.members_count} membre{band.members_count > 1 ? "s" : ""}</Row>
      ) : null}
      {band.repertoire_type && <Row icon={Music2}>Répertoire : {band.repertoire_type}</Row>}
      {band.show_duration && <Row icon={Clock}>Durée du show : {band.show_duration}</Row>}
      {band.is_association && <Row icon={Building2}>Association{band.association_name ? ` : ${band.association_name}` : ""}</Row>}
      {band.has_label && <Row icon={Disc3}>Label{band.label_name ? ` : ${band.label_name}` : ""}{band.label_city ? ` (${band.label_city})` : ""}</Row>}
      {payments.length > 0 && <Row icon={Receipt}>Paiement : {payments.join(", ")}</Row>}

      <div className="flex flex-wrap gap-1.5 pt-1">
        {(band.music_styles || []).map((s) => <Chip key={s}>{s}</Chip>)}
        {band.looking_for_concerts && <Chip tone="green" testId={`band-looking-concerts-${index}`}><Mic2 className="w-3 h-3" />Cherche des concerts</Chip>}
        {band.looking_for_members && (
          <Chip tone="amber" testId={`band-looking-members-${index}`}>
            <Search className="w-3 h-3" />Cherche : {(band.looking_for_profiles || []).length ? band.looking_for_profiles.join(", ") : "des membres"}
          </Chip>
        )}
        {band.has_sound_engineer && <Chip><Headphones className="w-3 h-3" />Ingé son</Chip>}
        <Chip tone={band.is_public === false ? "default" : "primary"}>
          {band.is_public === false ? <><EyeOff className="w-3 h-3" />Privé</> : <><Eye className="w-3 h-3" />Public</>}
        </Chip>
      </div>
    </div>
  );
};
