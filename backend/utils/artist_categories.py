from typing import List, Optional

# Build 242 — catégories = types de projet du profil musicien (libellés exacts, accents compris)
ARTIST_CATEGORIES = [
    "Solo", "Duo acoustique", "Trio acoustique", "Quatuor acoustique",
    "Duo electro acoustique", "Trio electro acoustique", "Quatuor électro acoustique",
    "Groupe de reprise", "Groupe tribute", "Groupe de compos",
    # Build 287 — artistes non musiciens
    "DJ", "Animateur karaoké", "Artiste spectacle",
    "Autre",
]

# Build 288 — type de profil artiste (inscription / profil)
ARTIST_TYPES = ["Musicien", "DJ", "Animateur karaoké", "Artiste spectacle"]


def normalize_artist_type(value) -> str:
    return value if value in ARTIST_TYPES else "Musicien"


LEGACY_MAP = {
    "Duo": ["Duo acoustique", "Duo electro acoustique"],
    "Trio": ["Trio acoustique", "Trio electro acoustique"],
    "Groupe (3)": ["Trio acoustique", "Trio electro acoustique"],
    "Groupe (4+)": ["Quatuor acoustique", "Quatuor électro acoustique",
                    "Groupe de reprise", "Groupe tribute", "Groupe de compos"],
    "Groupe": ["Quatuor acoustique", "Quatuor électro acoustique",
               "Groupe de reprise", "Groupe tribute", "Groupe de compos"],
    "groupe reprise": ["Groupe de reprise"],
    "groupe compos": ["Groupe de compos"],
    "Musicien": ["Solo"],
    "Chanteur": ["Solo"],
    "Orchestre": ["Autre"],
    "DJ": ["DJ"],
    "Tous": [],
}


def normalize_artist_categories(values: Optional[List[str]]) -> List[str]:
    """Convertit les anciennes valeurs ; "Tous" → aucune restriction ([])."""
    if not values:
        return []
    if "Tous" in values:
        return []
    out: List[str] = []
    for v in values:
        for n in LEGACY_MAP.get(v, [v]):
            if n not in out:
                out.append(n)
    return out


# Build 304 — créneaux pour artistes non musiciens : un seul type par créneau
SPECIAL_KINDS = {"DJ": "dj", "Animateur karaoké": "karaoke", "Artiste spectacle": "spectacle"}
DJ_STYLES = ["Généraliste", "House", "Techno", "Électro", "Années 80", "Années 90", "Années 2000",
             "Disco / Funk", "Hip-hop / R&B", "Latino / Reggaeton", "Dance / Pop", "Drum & bass"]
SPECTACLE_GENRES = ["One man show / humour", "Magie / mentalisme", "Théâtre / impro",
                    "Cirque / jonglerie / feu", "Danse / cabaret"]


def normalize_spectacle_genres(values) -> List[str]:
    return [g for g in (values or []) if g in SPECTACLE_GENRES] if isinstance(values, list) else []


def slot_kind(slot: dict) -> str:
    for c in slot.get("artist_categories") or []:
        if c in SPECIAL_KINDS:
            return SPECIAL_KINDS[c]
    return "music"


def normalize_slot_kind(d: dict) -> None:
    """Refuse les mélanges ; force les champs inutiles pour DJ / karaoké / spectacle."""
    from fastapi import HTTPException
    if "artist_categories" not in d:
        return
    cats = d.get("artist_categories") or []
    special = [c for c in cats if c in SPECIAL_KINDS]
    if special and len(cats) > 1:
        raise HTTPException(status_code=400, detail={
            "code": "MIXED_ARTIST_CATEGORIES",
            "message": "DJ, Animateur karaoké ou Artiste spectacle : un seul type par créneau, sans autre catégorie.",
        })
    if not special:
        d["spectacle_genres"] = []
        return
    kind = SPECIAL_KINDS[special[0]]
    d.update({"num_bands_needed": 1, "application_type": "solo", "accepts_plateaus": False,
              "allow_plateau": False, "plateau_only": False})
    genres = [g for g in (d.get("spectacle_genres") or []) if g in SPECTACLE_GENRES]
    d["spectacle_genres"] = genres if kind == "spectacle" else []
    if kind in ("karaoke", "spectacle"):
        d["music_styles"] = []


async def sync_musician_event_copies(db, event_id: str, fields: dict, only_if_missing: str = None):
    """Build 308 — répercute un champ (statut de paiement, facture) sur la copie de l'événement chez l'artiste."""
    flt = {"c.id": event_id}
    if only_if_missing:
        flt[f"c.{only_if_missing}"] = {"$in": [None, ""]}
    await db.musicians.update_many(
        {"concerts.id": event_id},
        {"$set": {f"concerts.$[c].{k}": v for k, v in fields.items()}},
        array_filters=[flt],
    )
