import { MapPin } from "lucide-react";
import { Button } from "../../../components/ui/button";
import { GEAR_CATEGORIES, GEAR_CONDITIONS } from "../../../data/gear-ads";

const STATUS = { active: "En ligne", sold: "Vendu", expired: "Expirée" };
const price = (ad) => (ad.price_mode === "none" || ad.price == null ? "Sans prix" : `${ad.price} €${ad.price_mode === "negotiable" ? " · à débattre" : ""}`);

export default function GearAdCard({ ad, mine, onContact, onEdit, onSold, onRenew, onDelete }) {
  return (
    <div className="card-venue p-5 flex flex-col gap-2" data-testid={`gear-ad-card-${ad.id}`}>
      <div className="flex items-center gap-2 flex-wrap">
        <span className={`px-2 py-0.5 rounded-full text-xs ${ad.type === "sell" ? "bg-green-500/20 text-green-400" : "bg-blue-500/20 text-blue-300"}`}>
          {ad.type === "sell" ? "À vendre" : "Recherche"}
        </span>
        <span className="px-2 py-0.5 rounded-full text-xs bg-primary/20 text-primary">{GEAR_CATEGORIES[ad.category]}</span>
        {mine && <span className="px-2 py-0.5 rounded-full text-xs bg-white/10" data-testid={`gear-ad-status-${ad.id}`}>{STATUS[ad.status]}</span>}
      </div>
      <h3 className="font-heading font-semibold text-lg">{ad.title}</h3>
      <p className="text-xs text-muted-foreground">{ad.subcategory === "Autre" ? ad.subcategory_other : ad.subcategory}{ad.condition && ` · ${GEAR_CONDITIONS[ad.condition]}`}</p>
      <p className="font-semibold text-primary" data-testid={`gear-ad-price-${ad.id}`}>{price(ad)}</p>
      {ad.description && <p className="text-sm text-muted-foreground line-clamp-3 whitespace-pre-line">{ad.description}</p>}
      <p className="text-xs text-muted-foreground flex items-center gap-1"><MapPin className="w-3 h-3" />{[ad.city, ad.department && `(${ad.department})`, ad.region].filter(Boolean).join(" ")}</p>
      <p className="text-xs text-muted-foreground">Par {ad.author?.name} · expire le {new Date(ad.expires_at).toLocaleDateString("fr-FR")}</p>
      <div className="flex flex-wrap gap-2 mt-auto pt-2">
        {mine ? (
          <>
            <Button size="sm" variant="outline" className="rounded-full" onClick={() => onEdit(ad)} data-testid={`gear-ad-edit-${ad.id}`}>Modifier</Button>
            {ad.status === "active" && ad.type === "sell" && <Button size="sm" variant="outline" className="rounded-full" onClick={() => onSold(ad)} data-testid={`gear-ad-sold-${ad.id}`}>Vendu</Button>}
            {ad.status !== "active" && <Button size="sm" className="rounded-full" onClick={() => onRenew(ad)} data-testid={`gear-ad-renew-${ad.id}`}>Remettre en ligne</Button>}
            <Button size="sm" variant="outline" className="rounded-full text-red-400" onClick={() => onDelete(ad)} data-testid={`gear-ad-delete-${ad.id}`}>Supprimer</Button>
          </>
        ) : (
          <Button size="sm" className="rounded-full flex-1" onClick={() => onContact(ad)} data-testid={`gear-ad-contact-${ad.id}`}>Contacter</Button>
        )}
      </div>
    </div>
  );
}
