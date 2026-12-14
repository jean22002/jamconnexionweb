import { MapPin } from "lucide-react";
import { Button } from "../../../components/ui/button";
import { AD_JOIN_TYPES, AD_LEVELS } from "../../../data/musician-ads";

const STATUS = { active: "En ligne", found: "Formation trouvée", expired: "Expirée" };

export default function MusicianAdCard({ ad, mine, onContact, onEdit, onFound, onRenew, onDelete }) {
  return (
    <div className="card-venue p-5 flex flex-col gap-2" data-testid={`musician-ad-card-${ad.id}`}>
      <div className="flex items-center gap-2 flex-wrap">
        <span className="px-2 py-0.5 rounded-full text-xs bg-primary/20 text-primary">{ad.profile === "Autre" ? ad.profile_other : ad.profile}</span>
        {ad.level && <span className="px-2 py-0.5 rounded-full text-xs bg-white/10">{AD_LEVELS[ad.level]}</span>}
        {mine && <span className="px-2 py-0.5 rounded-full text-xs bg-white/10" data-testid={`musician-ad-status-${ad.id}`}>{STATUS[ad.status]}</span>}
      </div>
      <h3 className="font-heading font-semibold text-lg">{ad.title}</h3>
      <p className="text-xs text-muted-foreground">Cherche à intégrer : {(ad.join_types || []).map((j) => AD_JOIN_TYPES[j]).join(", ")}</p>
      <div className="flex flex-wrap gap-1">
        {(ad.styles || []).map((s) => <span key={s} className="px-2 py-0.5 rounded-full text-[11px] bg-blue-500/15 text-blue-300">{s}</span>)}
      </div>
      {ad.description && <p className="text-sm text-muted-foreground line-clamp-3 whitespace-pre-line">{ad.description}</p>}
      <p className="text-xs text-muted-foreground flex items-center gap-1"><MapPin className="w-3 h-3" />{[ad.city, ad.department && `(${ad.department})`, ad.region].filter(Boolean).join(" ")}</p>
      <p className="text-xs text-muted-foreground">Par {ad.author?.name} · expire le {new Date(ad.expires_at).toLocaleDateString("fr-FR")}</p>
      <div className="flex flex-wrap gap-2 mt-auto pt-2">
        {mine ? (
          <>
            <Button size="sm" variant="outline" className="rounded-full" onClick={() => onEdit(ad)} data-testid={`musician-ad-edit-${ad.id}`}>Modifier</Button>
            {ad.status === "active" && <Button size="sm" variant="outline" className="rounded-full" onClick={() => onFound(ad)} data-testid={`musician-ad-found-${ad.id}`}>Formation trouvée</Button>}
            {ad.status !== "active" && <Button size="sm" className="rounded-full" onClick={() => onRenew(ad)} data-testid={`musician-ad-renew-${ad.id}`}>Remettre en ligne</Button>}
            <Button size="sm" variant="outline" className="rounded-full text-red-400" onClick={() => onDelete(ad)} data-testid={`musician-ad-delete-${ad.id}`}>Supprimer</Button>
          </>
        ) : (
          <Button size="sm" className="rounded-full flex-1" onClick={() => onContact(ad)} data-testid={`musician-ad-contact-${ad.id}`}>Contacter</Button>
        )}
      </div>
    </div>
  );
}
