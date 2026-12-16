import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "../ui/dialog";
import { Button } from "../ui/button";
import { Users, User, Lock } from "lucide-react";
import { checkSlotCompat } from "../../utils/formationCompatibility";

const ProjectButton = ({ testId, icon: Icon, title, subtitle, compat, onClick }) => (
  <Button
    variant="outline"
    className="w-full justify-start gap-3 h-auto py-4"
    disabled={!compat.compatible}
    onClick={onClick}
    data-testid={testId}
  >
    {compat.compatible ? <Icon className="w-5 h-5 text-primary" /> : <Lock className="w-5 h-5 text-muted-foreground" />}
    <div className="text-left flex-1">
      <div className="font-semibold">{title}</div>
      <div className="text-xs text-muted-foreground">{compat.compatible ? subtitle : compat.reason}</div>
    </div>
  </Button>
);

export default function BandSelectionModal({ isOpen, onClose, bands, onSelectBand, artistName, artistType, slot }) {
  const ok = { compatible: true, reason: null };
  const cats = slot?.artist_categories || [];
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Choisissez votre projet</DialogTitle>
          <DialogDescription>
            {cats.length ? `Formation recherchée : ${cats.join(", ")}` : "Avec quel groupe ou projet souhaitez-vous postuler ?"}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 mt-4">
          <ProjectButton
            testId="band-select-solo"
            icon={User}
            title={`En mon nom${artistName ? ` : ${artistName}` : ""}`}
            subtitle={artistType && artistType !== "Musicien" ? `Postuler comme ${artistType}, sans groupe` : "Candidater en tant qu'artiste solo"}
            compat={slot ? checkSlotCompat(null, slot, artistType) : ok}
            onClick={() => onSelectBand("solo")}
          />
          {(bands || []).map((band) => (
            <ProjectButton
              key={band.id}
              testId={`band-select-${band.id}`}
              icon={Users}
              title={`${band.name}${band.band_type ? ` (${band.band_type})` : ""}`}
              subtitle={(band.music_styles || []).join(", ")}
              compat={slot ? checkSlotCompat(band, slot, artistType) : ok}
              onClick={() => onSelectBand(band.id)}
            />
          ))}
        </div>

        <div className="flex justify-end gap-2 mt-6">
          <Button variant="outline" onClick={onClose}>Annuler</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
