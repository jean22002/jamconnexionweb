"""Build 327 — festivals, associations et organisateurs d'événements (compte établissement + catégorie)."""
from typing import Optional

FESTIVAL = "Festival"
ASSOCIATION = "Association culturelle ou musicale"
ORGANIZER = "Organisateur d'événements"
ORGANIZER_TYPES = {FESTIVAL, ASSOCIATION, ORGANIZER}
# Catégories proposées à l'inscription (les anciennes valeurs restent valides)
VENUE_TYPES = ["Bar / café-concert", "Restaurant", "Salle de spectacle", FESTIVAL, ASSOCIATION, ORGANIZER]
CATEGORY_KEYS = {"festival": {FESTIVAL}, "association": {ASSOCIATION}, "organisateur": {ORGANIZER}}


def is_organizer(venue: Optional[dict]) -> bool:
    return bool(venue) and venue.get("venue_type") in ORGANIZER_TYPES


def category_key(venue: Optional[dict]) -> str:
    t = (venue or {}).get("venue_type")
    return {FESTIVAL: "festival", ASSOCIATION: "association", ORGANIZER: "organisateur"}.get(t, "etablissement")


def org_word(venue: Optional[dict]) -> str:
    """« votre festival », « votre association », « votre organisation » ou « votre établissement »."""
    return {"festival": "festival", "association": "association", "organisateur": "organisation"}.get(category_key(venue), "établissement")


def strip_private_address(venue: dict) -> dict:
    """Un organisateur sans lieu fixe : l'adresse administrative n'est jamais affichée comme une salle."""
    if is_organizer(venue) and not venue.get("show_admin_address"):
        venue = {**venue, "address": None, "latitude": None, "longitude": None}
    return venue


async def festival_fields(db, slot: dict) -> dict:
    """Champs copiés sur le concert / l'événement créé à l'acceptation d'une candidature liée à un événement."""
    eid = slot.get("organizer_event_id")
    if not eid:
        return {}
    ev = await db.organizer_events.find_one({"id": eid}, {"_id": 0})
    if not ev:
        return {}
    out = {
        "organizer_event_id": eid, "organizer_event_name": ev.get("name"), "stage": slot.get("stage"),
        "event_location_name": ev.get("location_name"), "event_address": ev.get("address"), "event_city": ev.get("city"),
        "event_latitude": ev.get("latitude"), "event_longitude": ev.get("longitude"),
        "unpublished": not ev.get("program_published"),
    }
    return {k: v for k, v in out.items() if v is not None}


PUBLIC_Q = {"unpublished": {"$ne": True}}
