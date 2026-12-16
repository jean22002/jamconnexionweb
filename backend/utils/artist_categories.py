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
