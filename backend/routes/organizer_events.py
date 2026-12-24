"""Build 327 — fiches « Événement » des festivals / associations / organisateurs, programmation et publication."""
import uuid
import logging
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from utils import get_current_user
from utils.db import db
from utils.organizers import is_organizer, org_word

router = APIRouter()
logger = logging.getLogger(__name__)
CONFIRMED = {"$nin": ["cancelled", "canceled"]}


class EventBody(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    start_date: str
    end_date: Optional[str] = None
    location_name: Optional[str] = Field(None, max_length=120)
    address: Optional[str] = Field(None, max_length=200)
    city: str = Field(min_length=1, max_length=80)
    postal_code: Optional[str] = Field(None, max_length=10)
    department: Optional[str] = Field(None, max_length=60)
    region: Optional[str] = Field(None, max_length=60)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    description: Optional[str] = Field(None, max_length=3000)
    stages: List[str] = []
    music_styles: List[str] = []

    @field_validator("stages")
    @classmethod
    def _stages(cls, v):
        return [s.strip()[:60] for s in v if isinstance(s, str) and s.strip()][:12]

    @field_validator("end_date")
    @classmethod
    def _end(cls, v, info):
        start = info.data.get("start_date")
        if v and start and v < start:
            raise ValueError("La date de fin doit être après la date de début")
        return v


async def _my_venue(user: dict) -> dict:
    if user.get("role") != "venue":
        raise HTTPException(403, "Réservé aux comptes organisateurs")
    venue = await db.venues.find_one({"user_id": user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(404, "Profil introuvable")
    if not is_organizer(venue):
        raise HTTPException(403, "Les fiches Événement sont réservées aux festivals, associations et organisateurs d'événements")
    return venue


async def _my_event(user: dict, event_id: str) -> tuple:
    venue = await _my_venue(user)
    ev = await db.organizer_events.find_one({"id": event_id, "venue_id": venue["id"]}, {"_id": 0})
    if not ev:
        raise HTTPException(404, "Événement introuvable")
    return venue, ev


async def _geocode(body: dict) -> dict:
    if body.get("latitude") and body.get("longitude"):
        return body
    from routes.venues import geocode_city
    lat, lng = await geocode_city(body.get("city"), body.get("address"), body.get("postal_code"))
    return {**body, "latitude": lat, "longitude": lng}


def _summary(ev: dict) -> dict:
    keep = ("id", "venue_id", "name", "start_date", "end_date", "location_name", "address", "city", "postal_code",
            "department", "region", "latitude", "longitude", "description", "stages", "music_styles", "program_published", "published_at")
    return {k: ev.get(k) for k in keep}


@router.get("/organizer-events/mine")
async def my_events(current_user: dict = Depends(get_current_user)):
    venue = await _my_venue(current_user)
    evs = await db.organizer_events.find({"venue_id": venue["id"]}, {"_id": 0}).sort("start_date", 1).to_list(200)
    return [_summary(e) for e in evs]


@router.post("/organizer-events")
async def create_event(body: EventBody, current_user: dict = Depends(get_current_user)):
    venue = await _my_venue(current_user)
    now = datetime.now(timezone.utc).isoformat()
    doc = {**await _geocode(body.model_dump()), "id": str(uuid.uuid4()), "venue_id": venue["id"],
           "program_published": False, "created_at": now, "updated_at": now}
    await db.organizer_events.insert_one(doc)
    return _summary(doc)


@router.put("/organizer-events/{event_id}")
async def update_event(event_id: str, body: EventBody, current_user: dict = Depends(get_current_user)):
    _venue, ev = await _my_event(current_user, event_id)
    data = body.model_dump()
    moved = any(data.get(k) != ev.get(k) for k in ("city", "address", "postal_code"))
    if moved and not (body.latitude and body.longitude):
        data["latitude"] = data["longitude"] = None
    data = await _geocode(data) if moved or not ev.get("latitude") else {**data, "latitude": data.get("latitude") or ev.get("latitude"), "longitude": data.get("longitude") or ev.get("longitude")}
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.organizer_events.update_one({"id": event_id}, {"$set": data})
    # Lieu réel recopié sur les prestations déjà confirmées (géolocalisation agenda / alertes)
    loc = {"organizer_event_name": data["name"], "event_location_name": data.get("location_name"), "event_address": data.get("address"),
           "event_city": data.get("city"), "event_latitude": data.get("latitude"), "event_longitude": data.get("longitude")}
    for col in ("concerts", "karaoke", "spectacle"):
        await db[col].update_many({"organizer_event_id": event_id}, {"$set": loc})
    return _summary({**ev, **data})


@router.delete("/organizer-events/{event_id}")
async def delete_event(event_id: str, current_user: dict = Depends(get_current_user)):
    _venue, ev = await _my_event(current_user, event_id)
    slot_ids = [s["id"] async for s in db.planning_slots.find({"organizer_event_id": event_id}, {"_id": 0, "id": 1})]
    if slot_ids and await db.applications.count_documents({"planning_slot_id": {"$in": slot_ids}, "status": "accepted"}):
        raise HTTPException(409, "Des artistes sont déjà confirmés pour cet événement : annulez d'abord leurs prestations")
    if slot_ids:
        await db.planning_slots.update_many({"id": {"$in": slot_ids}}, {"$unset": {"organizer_event_id": "", "stage": ""}})
    await db.organizer_events.delete_one({"id": event_id})
    return {"deleted": True}


async def _program(ev: dict, public: bool) -> dict:
    slots = await db.planning_slots.find({"organizer_event_id": ev["id"]}, {"_id": 0}).sort([("date", 1), ("time", 1)]).to_list(500)
    ids = [s["id"] for s in slots]
    apps = await db.applications.find({"planning_slot_id": {"$in": ids}}, {"_id": 0, "id": 1, "planning_slot_id": 1, "status": 1,
                                       "band_name": 1, "musician_name": 1, "musician_id": 1, "band_id": 1}).to_list(5000) if ids else []
    lineup, calls = [], []
    for s in slots:
        mine = [a for a in apps if a["planning_slot_id"] == s["id"]]
        accepted = [a for a in mine if a.get("status") == "accepted"]
        places = max(int(s.get("num_bands_needed") or 1), 1)
        for a in accepted:
            lineup.append({"application_id": None if public else a["id"], "artist": a.get("band_name") or a.get("musician_name") or "Artiste",
                           "date": s.get("date"), "time": s.get("time"), "stage": s.get("stage"), "slot_id": s["id"]})
        if not public:
            calls.append({"slot_id": s["id"], "title": s.get("title"), "date": s.get("date"), "time": s.get("time"), "stage": s.get("stage"),
                          "is_open": bool(s.get("is_open")), "places": places, "accepted": len(accepted),
                          "pending": sum(1 for a in mine if a.get("status") == "pending"), "deadline": s.get("application_deadline")})
    lineup.sort(key=lambda x: (x["date"] or "", x["time"] or "", x["stage"] or ""))
    out = {"event": _summary(ev), "lineup": lineup if (not public or ev.get("program_published")) else []}
    if not public:
        out["calls"] = calls
        out["stats"] = {"open_calls": sum(1 for c in calls if c["is_open"]), "pending": sum(c["pending"] for c in calls),
                        "confirmed": len(lineup), "places": sum(c["places"] for c in calls)}
    return out


@router.get("/organizer-events/{event_id}/program")
async def event_program(event_id: str, current_user: dict = Depends(get_current_user)):
    _venue, ev = await _my_event(current_user, event_id)
    return await _program(ev, public=False)


class PublishBody(BaseModel):
    published: bool


@router.post("/organizer-events/{event_id}/publish")
async def publish_program(event_id: str, body: PublishBody, current_user: dict = Depends(get_current_user)):
    venue, ev = await _my_event(current_user, event_id)
    now = datetime.now(timezone.utc).isoformat()
    first_time = body.published and not ev.get("published_at")
    await db.organizer_events.update_one({"id": event_id}, {"$set": {
        "program_published": body.published, **({"published_at": now} if body.published else {}), "updated_at": now}})
    for col in ("concerts", "karaoke", "spectacle"):
        await db[col].update_many({"organizer_event_id": event_id}, {"$set": {"unpublished": not body.published}})
    if first_time:
        # Alerte locale unique pour toute la programmation (pas une alerte par artiste)
        first = await db.concerts.find_one({"organizer_event_id": event_id, "status": CONFIRMED}, {"_id": 0}, sort=[("date", 1)])
        if first:
            dates = sorted({c["date"] async for c in db.concerts.find({"organizer_event_id": event_id, "status": CONFIRMED}, {"_id": 0, "date": 1})})
            from utils.nearby_alert import schedule as alert_nearby
            alert_nearby(db, {**first, "title": ev.get("name")}, "concert", dates)
    return {"program_published": body.published, "message": (
        f"Programmation publiée : elle apparaît dans l'agenda de Jam Connexion." if body.published
        else f"Programmation masquée : elle n'est plus visible publiquement.")}


@router.get("/organizer-events/public")
async def public_events(venue_id: Optional[str] = None, upcoming: bool = True):
    q = {**({"venue_id": venue_id} if venue_id else {})}
    if upcoming:
        today = datetime.now(timezone.utc).date().isoformat()
        q["$or"] = [{"end_date": {"$gte": today}}, {"end_date": None, "start_date": {"$gte": today}}, {"end_date": {"$exists": False}, "start_date": {"$gte": today}}]
    from utils.visibility import test_venue_ids
    hidden = await test_venue_ids(db)
    if hidden:
        q["venue_id"] = {"$nin": hidden, **({"$eq": venue_id} if venue_id else {})}
    evs = await db.organizer_events.find(q, {"_id": 0}).sort("start_date", 1).to_list(300)
    vids = list({e["venue_id"] for e in evs})
    venues = {v["id"]: v async for v in db.venues.find({"id": {"$in": vids}}, {"_id": 0, "id": 1, "name": 1, "venue_type": 1, "profile_image": 1})}
    return [{**_summary(e), "organizer_name": venues.get(e["venue_id"], {}).get("name"), "organizer_type": venues.get(e["venue_id"], {}).get("venue_type"),
             "organizer_image": venues.get(e["venue_id"], {}).get("profile_image")} for e in evs]


@router.get("/organizer-events/{event_id}/public")
async def public_event(event_id: str):
    ev = await db.organizer_events.find_one({"id": event_id}, {"_id": 0})
    if not ev:
        raise HTTPException(404, "Événement introuvable")
    return await _program(ev, public=True)


async def event_label(slot: dict, venue: dict) -> str:
    """« pour votre festival Jazz en Vignes » / « pour votre association » / « » (établissement)."""
    from utils.organizers import is_organizer as _is_org
    if not _is_org(venue):
        return ""
    name = None
    if slot.get("organizer_event_id"):
        ev = await db.organizer_events.find_one({"id": slot["organizer_event_id"]}, {"_id": 0, "name": 1})
        name = (ev or {}).get("name")
    return f" pour votre {org_word(venue)} {name or venue.get('name') or ''}".rstrip()


async def where_label(slot: dict, venue: dict) -> tuple:
    """Build 327b — (« chez Le Bar » | « pour le festival « Jazz en Vignes » », nom affiché) pour les réponses aux candidatures."""
    from utils.organizers import is_organizer as _is_org, category_key
    name = (venue or {}).get("name") or "l'établissement"
    if not _is_org(venue):
        return f"chez {name}", name
    if slot.get("organizer_event_id"):
        ev = await db.organizer_events.find_one({"id": slot["organizer_event_id"]}, {"_id": 0, "name": 1})
        name = (ev or {}).get("name") or name
    art = {"festival": "le festival", "association": "l'association", "organisateur": "l'événement"}[category_key(venue)]
    return f"pour {art} « {name} »", name
