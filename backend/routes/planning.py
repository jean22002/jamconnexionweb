"""
Planning router - Handles planning slots and concert applications
"""
from fastapi import APIRouter, HTTPException, Depends, Header, Request
from typing import List, Optional
from pydantic import BaseModel, Field
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import os
import logging
from pymongo.errors import DuplicateKeyError

# Build 152.9 — Emergent push helper (safe: never blocks main flow)
from routes.push import send_push

from models import (
    PlanningSlot, PlanningSlotResponse,
    ConcertApplication, ConcertApplicationResponse
)
from routes.audit import log_action  # Import audit logging
from utils.date_normalization import normalize_event_dates  # 🛡️ Build 95 date safety

router = APIRouter()
db = None
logger = logging.getLogger(__name__)

JWT_SECRET = os.environ['JWT_SECRET']
JWT_ALGORITHM = "HS256"

def set_db(database):
    global db
    db = database

async def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        user = await db.users.find_one({"id": payload["user_id"]}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


async def _check_artist_category(slot: dict, musician: dict, band_name: Optional[str], band_id: Optional[str] = None):
    """Build 291 — refuse si le type de projet ne fait pas partie des catégories recherchées ([] = tout)."""
    if slot.get("plateau_only"):
        raise HTTPException(status_code=400, detail={
            "code": "PLATEAU_ONLY",
            "message": "Cet établissement recherche uniquement un plateau : candidatez avec un plateau depuis l'onglet Plateaux.",
        })
    from utils.artist_categories import normalize_artist_categories
    cats = normalize_artist_categories(slot.get("artist_categories"))
    if not cats:
        return
    band = None
    for b in musician.get("bands") or []:
        if (band_id and band_id in (b.get("id"), b.get("band_id"), f"{musician.get('id')}-{b.get('name', '')}")) or (band_name and b.get("name") == band_name):
            band = b
            break
    if band is None and band_id:
        band = await db.bands.find_one({"id": band_id}, {"_id": 0, "band_type": 1, "name": 1, "artist_type": 1, "spectacle_genres": 1})
    category = (band.get("band_type") if band else "Solo") or None
    # Build 307 — projet Solo typé (DJ / karaoké / spectacle) ou candidature en son nom
    solo_type = (band.get("artist_type") if band else None) or musician.get("artist_type")
    if category == "Solo" and solo_type in cats:
        wanted = slot.get("spectacle_genres") or []
        mine = (band.get("spectacle_genres") if band else None) or musician.get("spectacle_genres") or []
        if solo_type == "Artiste spectacle" and wanted and mine and not set(wanted) & set(mine):
            raise HTTPException(status_code=400, detail={
                "code": "SPECTACLE_GENRE_MISMATCH",
                "message": f"Ce créneau recherche : {', '.join(wanted)}. Votre spectacle : {', '.join(mine)}.",
                "accepted_genres": wanted,
            })
        return
    project_types = normalize_artist_categories([category]) if category else []
    if not any(t in cats for t in project_types):
        raise HTTPException(
            status_code=400,
            detail={
                "message": (
                    f"Ce créneau recherche : {', '.join(cats)}. Votre projet est « {category} »."
                    if category else
                    f"Ce créneau recherche : {', '.join(cats)}. Indiquez d'abord le type de votre groupe (duo, trio…) dans votre profil."
                ),
                "code": "ARTIST_CATEGORY_MISMATCH",
                "project_category": category,
                "accepted_categories": cats,
            },
        )


def application_notif_data(app_id: str, slot: dict, plateau_id: Optional[str] = None) -> dict:
    """Build 238 — data ciblée pour ouvrir la candidature / le créneau côté mobile."""
    data = {
        "application_id": app_id,
        "planning_slot_id": (slot or {}).get("id"),
        "date": (slot or {}).get("date"),
        "venue_id": (slot or {}).get("venue_id"),
    }
    if plateau_id:
        data["plateau_id"] = plateau_id
    return data



_FR_DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
_FR_MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def fr_date(value) -> str:
    """'2027-04-13' → 'mardi 13 avril 2027' (notifications lisibles)."""
    try:
        d = datetime.strptime(str(value)[:10], "%Y-%m-%d")
        return f"{_FR_DAYS[d.weekday()]} {d.day} {_FR_MONTHS[d.month - 1]} {d.year}"
    except (ValueError, TypeError):
        return str(value or "date à venir")



def _email_application(user_id, status, venue, slot, app_id, plateau_title=None):
    """Email au candidat en arrière-plan (ne bloque jamais la réponse)."""
    import asyncio
    from utils.email import send_application_response_email

    async def _run():
        # Build 327b — festival / association : nom de l'événement dans l'email
        from routes.organizer_events import where_label
        from utils.organizers import is_organizer
        where, label = await where_label(slot, venue)
        await send_application_response_email(
            user_id, status, venue.get("name", "l'établissement"), fr_date(slot.get("date")),
            slot.get("title"), slot.get("time") or slot.get("start_time"), app_id, plateau_title,
            where=where, display_name=label, organizer=is_organizer(venue), stage=slot.get("stage"))
    asyncio.create_task(_run())


async def _email_plateau_members(app, status, venue, slot):
    """Build 320z — candidature de plateau : email à chaque membre accepté du plateau (admin compris)."""
    plateau = await db.plateaus.find_one({"id": app.get("plateau_id")}, {"_id": 0, "title": 1, "admin_user_id": 1, "members": 1})
    if not plateau:
        return
    users = {plateau.get("admin_user_id")} | {m.get("user_id") for m in plateau.get("members") or [] if m.get("status") == "accepted"}
    for uid in users - {None, ""}:
        _email_application(uid, status, venue, slot, f"{app['id']}-{uid}", plateau.get("title") or app.get("plateau_title"))


async def create_notification(user_id: str, notif_type: str, title: str, message: str, link: Optional[str] = None, data: Optional[dict] = None, push: bool = True):
    """Create a notification for a user"""
    notif_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    notif_doc = {
        "id": notif_id,
        "user_id": user_id,
        "type": notif_type,
        "title": title,
        "message": message,
        "link": link,
        "data": data,
        "read": False,
        "created_at": now
    }
    
    await db.notifications.insert_one(notif_doc)
    if push:  # Build 272 — bannière push native
        from utils.notification_push import push_doc
        push_doc(db, notif_doc)


async def notify_venue_subscribers(venue_id: str, notif_type: str, title: str, message: str, link: Optional[str] = None):
    """Notify all subscribers of a venue"""
    subs = await db.venue_subscriptions.find({"venue_id": venue_id}, {"_id": 0}).to_list(1000)
    for sub in subs:
        await create_notification(sub["subscriber_id"], notif_type, title, message, link)


# ============= PLANNING SLOTS =============

@router.post("/planning", response_model=PlanningSlotResponse)
async def create_planning_slot(data: PlanningSlot, request: Request, current_user: dict = Depends(get_current_user)):
    """Create a planning slot (venue only)"""
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Vous êtes connecté avec un compte qui n’est pas un établissement : reconnectez-vous avec le compte établissement pour créer un créneau")
    
    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=404, detail="Venue profile not found")
    
    # Build 327 — appel rattaché à une fiche Événement : elle doit appartenir à l'organisateur
    await _check_event_link(data.organizer_event_id, venue)
    # Check if slot already exists at this date
    existing_slot = None if data.organizer_event_id else await db.planning_slots.find_one({
        "venue_id": venue["id"],
        "date": data.date
    }, {"_id": 0})
    
    if existing_slot:
        raise HTTPException(
            status_code=400, 
            detail=f"Un créneau pour candidatures est déjà ouvert le {data.date}. Vous ne pouvez pas créer deux créneaux le même jour."
        )
    
    slot_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Build slot document (exclude venue_id from data to avoid overriding)
    data_dict = data.model_dump(exclude={"venue_id"})
    from utils.artist_categories import normalize_artist_categories
    data_dict["artist_categories"] = normalize_artist_categories(data_dict.get("artist_categories"))
    from utils.artist_categories import normalize_slot_kind
    normalize_slot_kind(data_dict)
    if data_dict.get("plateau_only"):
        data_dict["accepts_plateaus"] = True
    if data_dict.get("payment_method"):
        _normalize_payment(data_dict)
    if data_dict.get("payment_method") in ("facture", "guso") and not data_dict.get("payment_mode"):
        raise HTTPException(status_code=400, detail={"code": "PAYMENT_MODE_REQUIRED", "message": "Le mode de paiement est obligatoire avec Facture ou GUSO."})
    slot_doc = {
        "id": slot_id,
        "venue_id": venue["id"],
        "venue_name": venue["name"],
        **data_dict,
        "is_open": data_dict.get("is_open", True),  # Garantir le champ même si modèle modifié
        "created_at": now
    }
    
    await db.planning_slots.insert_one(slot_doc)
    
    # Remove MongoDB _id before returning
    slot_doc.pop("_id", None)
    if slot_doc.get("is_open", True):
        from routes.stage_alerts import trigger_stage_alerts
        trigger_stage_alerts(slot_id)
    
    # 🔔 Notification temps réel : Nouvelle offre disponible pour musiciens PRO
    try:
        from websocket import notify_new_slot
        # Récupérer tous les abonnés de cet établissement qui sont musiciens PRO
        subscriptions = await db.venue_subscriptions.find({
            "venue_id": venue["id"],
            "subscriber_role": "musician"
        }, {"_id": 0}).to_list(1000)
        
        for sub in subscriptions:
            # Vérifier si le musicien est PRO
            musician_user = await db.users.find_one(
                {"id": sub["subscriber_id"]},
                {"_id": 0, "id": 1}
            )
            if musician_user:
                musician_profile = await db.musicians.find_one(
                    {"user_id": musician_user["id"]},
                    {"_id": 0, "tier": 1}
                )
                if musician_profile and musician_profile.get("tier") == "pro":
                    await notify_new_slot(
                        musician_user["id"],
                        venue.get("name", "un établissement"),
                        data.date,
                        slot_id
                    )
    except Exception as e:
        logger.warning(f"Could not send WebSocket notifications for new slot: {e}")
    
    # Notify subscribers about open slot (legacy notification DB)
    styles = ", ".join(data.music_styles) if data.music_styles else "Tous styles"
    await notify_venue_subscribers(
        venue["id"], 
        "planning_slot", 
        f"Date disponible chez {venue['name']}", 
        f"Le {data.date} - {styles}", 
        f"/venue/{venue['id']}"
    )
    
    return PlanningSlotResponse(**slot_doc, applications_count=0, accepted_bands_count=0)


async def _wl(slot: dict, venue: dict) -> tuple:
    from routes.organizer_events import where_label
    return await where_label(slot, venue)


async def _check_event_link(event_id, venue: dict) -> None:
    if not event_id:
        return
    if not await db.organizer_events.find_one({"id": event_id, "venue_id": venue["id"]}, {"_id": 1}):
        raise HTTPException(status_code=400, detail="Cet événement n'appartient pas à votre organisation")


async def _apply_organizer_info(slots: list, venues_map: dict) -> None:
    """Build 327 — catégorie de l'organisateur + lieu réel de l'événement (géolocalisation des appels)."""
    from utils.organizers import category_key
    from utils.france_departments import department_info
    eids = list({s["organizer_event_id"] for s in slots if s.get("organizer_event_id")})
    evs = {e["id"]: e async for e in db.organizer_events.find({"id": {"$in": eids}}, {"_id": 0})} if eids else {}
    for s in slots:
        s["organizer_category"] = category_key(venues_map.get(s.get("venue_id")))
        ev = evs.get(s.get("organizer_event_id"))
        if not ev:
            continue
        s["organizer_event_name"], s["organizer_event_start"], s["organizer_event_end"] = ev.get("name"), ev.get("start_date"), ev.get("end_date")
        code, nom, region = department_info(ev.get("department") or str(ev.get("postal_code") or "")[:2])
        s["venue_city"] = ev.get("city") or s.get("venue_city")
        if code:
            s["venue_department"], s["venue_department_name"] = code, nom
        s["venue_region"] = ev.get("region") or region or s.get("venue_region")


def _apply_venue_location(s: dict, v: dict) -> None:
    """Build 243 — pays / région / département (code + nom) fiables."""
    from utils.france_departments import department_info
    s["venue_name"] = s.get("venue_name") or v.get("name")
    s["venue_city"] = s.get("venue_city") or v.get("city")
    code, nom, region = department_info(s.get("venue_department") or v.get("department"))
    if not code:
        code, nom, region = department_info(v.get("postal_code", "")[:3] if str(v.get("postal_code", "")).startswith(("97", "98")) else str(v.get("postal_code", ""))[:2])
    s["venue_department"] = code or s.get("venue_department") or v.get("department")
    s["venue_department_name"] = nom
    s["venue_region"] = s.get("venue_region") or v.get("region") or region
    s["venue_country"] = v.get("country") or "France"


def _match_slot_filters(s: dict, country, region, department, style, is_guso, artist_category) -> bool:
    from utils.artist_categories import normalize_artist_categories
    if country and (s.get("venue_country") or "France").lower() != country.lower():
        return False
    if region and (s.get("venue_region") or "").lower() != region.lower():
        return False
    if department:
        from utils.france_departments import department_code
        if s.get("venue_department") != (department_code(department) or department):
            return False
    if style and style.lower() not in [m.lower() for m in (s.get("music_styles") or []) + ([s["plateau_style"]] if s.get("plateau_style") else [])]:
        return False
    if is_guso is not None and bool(s.get("is_guso")) != is_guso:
        return False
    if artist_category:
        cats = normalize_artist_categories(s.get("artist_categories"))
        if cats and artist_category not in cats:
            return False
    return True


@router.get("/planning", response_model=List[PlanningSlotResponse])
async def list_planning_slots(
    venue_id: Optional[str] = None,
    is_open: bool = True,
    include_past: bool = False,
    accepts_plateaus: Optional[bool] = None,
    country: Optional[str] = None,
    region: Optional[str] = None,
    department: Optional[str] = None,
    style: Optional[str] = None,
    is_guso: Optional[bool] = None,
    artist_category: Optional[str] = None,
    plateau_only: Optional[bool] = None,
    spectacle_genre: Optional[str] = None,
    organizer_category: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = 100,
):
    """List planning slots (only future slots by default)"""
    from datetime import datetime, timezone
    
    query = {"is_open": is_open}
    if venue_id:
        query["venue_id"] = venue_id
    if accepts_plateaus is not None:
        query["accepts_plateaus"] = True if accepts_plateaus else {"$ne": True}
    if plateau_only:
        query["plateau_only"] = True
    if spectacle_genre:  # Build 305 — créneaux spectacle de ce genre (ou sans genre précisé)
        query["artist_categories"] = "Artiste spectacle"
        query["$or"] = [{"spectacle_genres": spectacle_genre}, {"spectacle_genres": {"$in": [None, []]}},
                        {"spectacle_genres": {"$exists": False}}]
    
    # By default, only show future slots
    if not include_past:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        query["date"] = {"$gte": today}
        # Build 327 — date limite de candidature dépassée : l'appel n'est plus proposé
        query["$and"] = [{"$or": [{"application_deadline": {"$in": [None, ""]}}, {"application_deadline": {"$exists": False}},
                                  {"application_deadline": {"$gte": today}}]}]
    if date_from:
        query["date"] = {**query.get("date", {}), "$gte": max(date_from, query.get("date", {}).get("$gte", ""))}
    
    has_filters = any(x is not None for x in (country, region, department, style, is_guso, artist_category, organizer_category))
    from utils.visibility import hide_test_venues
    await hide_test_venues(db, query)  # Build 322
    slots = await db.planning_slots.find(query, {"_id": 0}).sort("date", 1).to_list(2000 if has_filters else limit)

    # 🛡️ Build 95 — normalisation défensive YYYY-MM-DD
    normalize_event_dates(slots, fields=['date'])
    # Filtre de dates sur la date normalisée (gère les dates stockées avec heure ou dans un autre format)
    if date_from or date_to:
        slots = [x for x in slots if str(x.get("date") or "")[:10] and (not date_from or str(x["date"])[:10] >= date_from)
                 and (not date_to or str(x["date"])[:10] <= date_to)]

    # Build 227 — venue_name / venue_city / region / department (1 seule requête)
    venue_ids = list({s.get("venue_id") for s in slots if s.get("venue_id")})
    venues_map = {}
    if venue_ids:
        async for v in db.venues.find(
            {"id": {"$in": venue_ids}},
            {"_id": 0, "id": 1, "name": 1, "city": 1, "region": 1, "department": 1, "country": 1, "postal_code": 1, "venue_type": 1},
        ):
            venues_map[v["id"]] = v
    
    for s in slots:
        _apply_venue_location(s, venues_map.get(s.get("venue_id")) or {})
    await _apply_organizer_info(slots, venues_map)
    if organizer_category:
        wanted = set(organizer_category.split(","))
        slots = [s for s in slots if s.get("organizer_category") in wanted]
    if has_filters:
        slots = [s for s in slots if _match_slot_filters(s, country, region, department, style, is_guso, artist_category)][:limit]

    # Build 249 — compteurs en une seule agrégation
    counts = {}
    async for c in db.applications.aggregate([
        {"$match": {"planning_slot_id": {"$in": [x["id"] for x in slots]}}},
        {"$group": {
            "_id": "$planning_slot_id",
            "total": {"$sum": 1},
            "accepted": {"$sum": {"$cond": [{"$eq": ["$status", "accepted"]}, 1, 0]}},
            "plateau": {"$sum": {"$cond": [{"$or": [
                {"$eq": ["$band_type", "plateau"]},
                {"$not": [{"$in": [{"$ifNull": ["$plateau_id", None]}, [None]]}]},
            ]}, 1, 0]}},
        }},
    ]):
        counts[c["_id"]] = c
    result = []
    for s in slots:
        c = counts.get(s["id"], {})
        result.append(PlanningSlotResponse(
            **s,
            applications_count=c.get("total", 0),
            accepted_bands_count=c.get("accepted", 0),
            plateau_count=c.get("plateau", 0),
        ))
    
    return result


@router.get("/planning/search", response_model=List[PlanningSlotResponse])
async def search_planning_slots(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    region: Optional[str] = None,
    department: Optional[str] = None,
    music_style: Optional[str] = None,
    is_open: bool = True
):
    """Search planning slots with filters (for musicians)"""
    from datetime import datetime, timezone
    
    query = {"is_open": is_open}
    
    # Always filter out past dates - only show future slots
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Date filters
    if date_from or date_to:
        date_query = {}
        # Ensure date_from is at least today
        if date_from:
            date_query["$gte"] = max(date_from, today) if date_from else today
        else:
            date_query["$gte"] = today
        if date_to:
            date_query["$lte"] = date_to
        if date_query:
            query["date"] = date_query
    else:
        # No date filter specified - only show future slots
        query["date"] = {"$gte": today}
    
    # Get all matching slots
    slots = await db.planning_slots.find(query, {"_id": 0}).sort("date", 1).to_list(500)
    
    # 🛡️ Build 95 — normalisation défensive YYYY-MM-DD
    normalize_event_dates(slots, fields=['date'])
    
    # Filter by venue location (region/department) and music styles
    result = []
    for s in slots:
        try:
            # Get venue info for location filtering
            venue = await db.venues.find_one({"id": s["venue_id"]}, {"_id": 0})
            if not venue:
                logger.warning(f"Venue {s['venue_id']} not found for planning slot {s.get('id')}")
                continue
            
            # Filter by region
            if region and venue.get("region") != region:
                continue
            
            # Filter by department
            if department and venue.get("department") != department:
                continue
            
            # Filter by music style
            if music_style and music_style not in s.get("music_styles", []):
                continue
            
            # Add venue info to slot
            apps_count = await db.applications.count_documents({"planning_slot_id": s["id"]})
            accepted_count = await db.applications.count_documents({
                "planning_slot_id": s["id"],
                "status": "accepted"
            })
            
            # Convert expected_attendance to string if it's an int (legacy data)
            if "expected_attendance" in s and isinstance(s["expected_attendance"], int):
                s["expected_attendance"] = str(s["expected_attendance"])
            
            slot_with_venue = {
                **s,
                "venue_name": venue.get("name"),
                "venue_city": venue.get("city"),
                "venue_region": venue.get("region"),
                "venue_department": venue.get("department"),
                "applications_count": apps_count,
                "accepted_bands_count": accepted_count
            }
            result.append(PlanningSlotResponse(**slot_with_venue))
        except Exception as e:
            logger.error(f"Error processing planning slot {s.get('id')}: {str(e)}")
            continue
    
    return result


@router.get("/venues/{venue_id}/planning", response_model=List[PlanningSlotResponse])
async def get_venue_planning(venue_id: str, include_past: bool = False):
    """Get planning slots for a specific venue (only future slots by default)"""
    from datetime import datetime, timezone
    
    query = {"venue_id": venue_id, "archived": {"$ne": True}}
    
    # By default, only show future slots
    if not include_past:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        query["date"] = {"$gte": today}
    
    slots = await db.planning_slots.find(query, {"_id": 0}).sort("date", 1).to_list(100)

    # 🛡️ Build 95 — normalisation défensive YYYY-MM-DD
    normalize_event_dates(slots, fields=['date'])
    
    result = []
    for s in slots:
        apps_count = await db.applications.count_documents({"planning_slot_id": s["id"]})
        accepted_count = await db.applications.count_documents({
            "planning_slot_id": s["id"],
            "status": "accepted"
        })
        from utils.artist_categories import slot_kind
        result.append(PlanningSlotResponse(
            **s, 
            applications_count=apps_count,
            accepted_bands_count=accepted_count,
            converted_kind=(slot_kind(s) if slot_kind(s) in ("karaoke", "spectacle") else "concert") if accepted_count else None,
        ))
    
    return result


async def _is_musician_pro(user: dict) -> bool:
    if user.get("role") != "musician":
        return False
    m = await db.musicians.find_one({"user_id": user["id"]}, {"_id": 0, "subscription_tier": 1, "subscription_status": 1, "subscription_started": 1})
    if not m or m.get("subscription_tier") != "pro":
        return False
    if m.get("subscription_status") in ("active", "trialing"):
        return True
    try:
        started = datetime.fromisoformat(m.get("subscription_started"))
        return datetime.now(timezone.utc) < started + timedelta(days=60)
    except Exception:
        return False


@router.get("/planning/find-stage", response_model=List[PlanningSlotResponse])
async def find_stage(
    country: Optional[str] = None,
    region: Optional[str] = None,
    department: Optional[str] = None,
    style: Optional[str] = None,
    is_guso: Optional[bool] = None,
    artist_category: Optional[str] = None,
    plateau_only: Optional[bool] = None,
    spectacle_genre: Optional[str] = None,
    organizer_category: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    """Build 243 — « 🔎 Trouver une scène » : créneaux ouverts à venir, réservé aux musiciens PRO."""
    if not await _is_musician_pro(current_user):
        raise HTTPException(status_code=403, detail={
            "code": "PRO_REQUIRED",
            "message": "« Trouver une scène » est réservé aux musiciens PRO",
        })
    return await list_planning_slots(
        is_open=True, country=country, region=region, department=department, style=style,
        is_guso=is_guso, artist_category=artist_category, plateau_only=plateau_only, spectacle_genre=spectacle_genre,
        organizer_category=organizer_category, date_from=date_from, date_to=date_to, limit=300,
    )


@router.get("/planning/{slot_id}", response_model=PlanningSlotResponse)
async def get_planning_slot(slot_id: str):
    """Build 233 — Détail d'un créneau."""
    slot = await db.planning_slots.find_one({"id": slot_id}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=404, detail="Planning slot not found")
    normalize_event_dates([slot], fields=['date'])
    v = await db.venues.find_one(
        {"id": slot.get("venue_id")},
        {"_id": 0, "name": 1, "city": 1, "region": 1, "department": 1, "country": 1, "postal_code": 1},
    ) or {}
    _apply_venue_location(slot, v)
    return PlanningSlotResponse(
        **slot,
        applications_count=await db.applications.count_documents({"planning_slot_id": slot_id}),
        accepted_bands_count=await db.applications.count_documents({"planning_slot_id": slot_id, "status": "accepted"}),
        plateau_count=await db.applications.count_documents({
            "planning_slot_id": slot_id,
            "$or": [{"band_type": "plateau"}, {"plateau_id": {"$ne": None}}],
        }),
    )


async def backfill_artist_categories() -> int:
    """Build 242 — Migration idempotente : anciennes catégories → types de projet."""
    from utils.artist_categories import LEGACY_MAP, normalize_artist_categories
    n = 0
    async for sl in db.planning_slots.find({"artist_categories": {"$in": list(LEGACY_MAP)}}, {"_id": 0, "id": 1, "artist_categories": 1}):
        await db.planning_slots.update_one(
            {"id": sl["id"]}, {"$set": {"artist_categories": normalize_artist_categories(sl["artist_categories"])}}
        )
        n += 1
    return n


@router.get("/meta/artist-categories")
async def get_artist_categories():
    """Build 242 — liste de référence partagée Web / mobile."""
    from utils.artist_categories import ARTIST_CATEGORIES, ARTIST_TYPES
    from utils.artist_categories import SPECTACLE_GENRES, SPECIAL_KINDS, DJ_STYLES
    return {"categories": ARTIST_CATEGORIES, "artist_types": ARTIST_TYPES,
            "spectacle_genres": SPECTACLE_GENRES, "special_categories": list(SPECIAL_KINDS),
            "dj_styles": DJ_STYLES}


async def backfill_accepts_plateaus() -> int:
    """Build 233 — Migration idempotente : accepts_plateaus=true sur les créneaux ayant déjà une candidature plateau."""
    slot_ids = await db.applications.distinct(
        "planning_slot_id", {"$or": [{"band_type": "plateau"}, {"plateau_id": {"$ne": None}}]}
    )
    if not slot_ids:
        return 0
    res = await db.planning_slots.update_many(
        {"id": {"$in": slot_ids}, "accepts_plateaus": {"$ne": True}}, {"$set": {"accepts_plateaus": True}}
    )
    return res.modified_count


@router.put("/planning/{slot_id}", response_model=PlanningSlotResponse)
async def update_planning_slot(slot_id: str, data: PlanningSlot, request: Request, current_user: dict = Depends(get_current_user)):
    """Update a planning slot (venue only)"""
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Vous êtes connecté avec un compte qui n’est pas un établissement : reconnectez-vous avec le compte établissement pour modifier ce créneau")
    
    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=404, detail="Venue profile not found")
    
    # Verify the slot belongs to this venue
    existing_slot = await db.planning_slots.find_one({"id": slot_id, "venue_id": venue["id"]}, {"_id": 0})
    if not existing_slot:
        raise HTTPException(status_code=404, detail="Planning slot not found")
    
    await _check_event_link(data.organizer_event_id, venue)
    # Update the slot with new data
    from utils.artist_categories import normalize_artist_categories
    update_data = {
        **data.model_dump(),
        "venue_id": venue["id"],
        "venue_name": venue["name"]
    }
    update_data["artist_categories"] = normalize_artist_categories(update_data.get("artist_categories"))
    from utils.artist_categories import normalize_slot_kind
    normalize_slot_kind(update_data)
    _normalize_payment(update_data)
    if update_data.get("plateau_only"):
        update_data["accepts_plateaus"] = True
    
    await db.planning_slots.update_one(
        {"id": slot_id, "venue_id": venue["id"]},
        {"$set": update_data}
    )
    
    # Get updated slot
    updated_slot = await db.planning_slots.find_one({"id": slot_id}, {"_id": 0})
    from utils.concert_sync import sync_slot_events
    await sync_slot_events(db, updated_slot)  # Build 320d
    if updated_slot.get("is_open", True) and not existing_slot.get("is_open", True):
        from routes.stage_alerts import trigger_stage_alerts
        trigger_stage_alerts(slot_id)
    
    # Count applications
    apps_count = await db.applications.count_documents({"planning_slot_id": slot_id})
    accepted_count = await db.applications.count_documents({
        "planning_slot_id": slot_id,
        "status": "accepted"
    })
    
    return PlanningSlotResponse(**updated_slot, applications_count=apps_count, accepted_bands_count=accepted_count)


# =============================================================================
# Build 215 (sync mobile) — PATCH partial /planning/{slot_id}.
# Résout le silent-fail des PUT complets pour les clients qui n'envoient que quelques champs.
# =============================================================================
_PLANNING_PATCH_WHITELIST = {
    # Temporel
    "type", "date", "time", "start_time", "end_time",
    # Contenu
    "title", "description", "spectacle_genres",
    # Musical
    "music_styles", "expected_band_style",
    # Configuration
    "max_participants", "expected_attendance", "artist_categories",
    "num_bands_needed", "application_type", "is_guso",
    "formation_type", "max_musicians",
    "organizer_event_id", "stage", "performance_duration", "application_deadline",
    # Paiement
    "payment", "payment_type",
    # Catering (boissons)
    "has_catering", "catering_drinks", "catering_respect", "catering_tbd", "catering_drinks_tbd",
    "has_meals", "meals_count", "meals_tbd",
    # Hébergement
    "has_accommodation", "accommodation_capacity", "accommodation_tbd",
    # Statut du slot (toggle manuel côté venue)
    "is_open",
    # Build 233 — ouvert aux plateaux
    "accepts_plateaus",
    # Build 297 — plateau uniquement
    "plateau_only", "plateau_bands_count", "plateau_style",
    # Build 300 — rémunération alignée app
    "payment_method", "payment_mode",
}


def _normalize_payment(d: dict) -> None:
    """Build 300 — facture|guso|promotion ; mode especes|cheque|virement."""
    from models.event import VALID_PAYMENT_METHODS, VALID_PAYMENT_MODES
    if "payment_method" in d:
        m = d.get("payment_method") or None
        if m is not None and m not in VALID_PAYMENT_METHODS:
            raise HTTPException(status_code=400, detail={"code": "INVALID_PAYMENT_METHOD", "message": "Type de revenu invalide"})
        d["payment_method"] = m
        if m == "promotion":
            d["payment"] = None
            d["payment_mode"] = None
        if m == "guso":
            d["is_guso"] = True
        elif "is_guso" not in d or m in ("facture", "promotion"):
            d["is_guso"] = False
    if "payment_mode" in d:
        mode = d.get("payment_mode") or None
        if mode is not None and mode not in VALID_PAYMENT_MODES:
            raise HTTPException(status_code=400, detail={"code": "INVALID_PAYMENT_MODE", "message": "Mode de paiement invalide"})
        d["payment_mode"] = mode


@router.patch("/planning/{slot_id}", response_model=PlanningSlotResponse)
async def patch_planning_slot(slot_id: str, payload: dict, current_user: dict = Depends(get_current_user)):
    """Partial update d'un créneau de planning (venue only). Whitelist stricte."""
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Vous êtes connecté avec un compte qui n’est pas un établissement : reconnectez-vous avec le compte établissement pour modifier ce créneau")

    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=404, detail="Venue profile not found")

    existing_slot = await db.planning_slots.find_one(
        {"id": slot_id, "venue_id": venue["id"]}, {"_id": 0}
    )
    if not existing_slot:
        raise HTTPException(status_code=404, detail="Planning slot not found")

    updates = {k: v for k, v in (payload or {}).items() if k in _PLANNING_PATCH_WHITELIST}
    if "artist_categories" in updates:
        from utils.artist_categories import normalize_artist_categories
        updates["artist_categories"] = normalize_artist_categories(updates["artist_categories"])
    if not updates:
        raise HTTPException(status_code=400, detail="No updatable field provided")
    if updates.get("plateau_only"):
        updates["accepts_plateaus"] = True
    from utils.artist_categories import normalize_slot_kind
    normalize_slot_kind(updates)
    _normalize_payment(updates)
    # Build 285 — mêmes types que le modèle (le site envoie un nombre pour l'affluence)
    for k in ("expected_attendance", "payment"):
        if k in updates and updates[k] is not None and not isinstance(updates[k], str):
            updates[k] = str(updates[k])

    await db.planning_slots.update_one({"id": slot_id, "venue_id": venue["id"]}, {"$set": updates})
    if {"date", "time", "start_time", "end_time"} & set(updates):
        from utils.concert_sync import sync_slot_events
        await sync_slot_events(db, await db.planning_slots.find_one({"id": slot_id}, {"_id": 0}))  # Build 320d
    if updates.get("is_open") is True and not existing_slot.get("is_open", True):
        from routes.stage_alerts import trigger_stage_alerts
        trigger_stage_alerts(slot_id)

    updated_slot = await db.planning_slots.find_one({"id": slot_id}, {"_id": 0})
    apps_count = await db.applications.count_documents({"planning_slot_id": slot_id})
    accepted_count = await db.applications.count_documents(
        {"planning_slot_id": slot_id, "status": "accepted"}
    )
    return PlanningSlotResponse(
        **updated_slot,
        applications_count=apps_count,
        accepted_bands_count=accepted_count,
    )


@router.delete("/planning/{slot_id}")
async def delete_planning_slot(slot_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Delete a planning slot (venue only)"""
    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    slot = await db.planning_slots.find_one({"id": slot_id, "venue_id": venue["id"]}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=404, detail="Planning slot not found")
    # créneau déjà transformé en événement : on le retire de l'onglet sans toucher l'événement ni la candidature acceptée
    converted = await db.applications.count_documents({"planning_slot_id": slot_id, "status": "accepted"}) > 0
    # Build 289 — prévenir les candidats en attente puis retirer leurs candidatures
    pending = await db.applications.find({"planning_slot_id": slot_id, "status": {"$ne": "accepted"}} if converted else {"planning_slot_id": slot_id},
                                         {"_id": 0, "musician_id": 1, "status": 1}).to_list(500)
    if converted:
        pending = [a for a in pending if a.get("status") == "pending"]
    for app in pending:
        musician = await db.musicians.find_one({"id": app["musician_id"]}, {"_id": 0, "user_id": 1})
        if musician:
            await create_notification(
                musician["user_id"], "slot_deleted", "Créneau supprimé",
                f"Le créneau du {fr_date(slot.get('date'))} chez {venue['name']} a été supprimé par l'établissement.",
                None,
            )
    if converted:
        await db.applications.update_many({"planning_slot_id": slot_id, "status": "pending"}, {"$set": {"status": "rejected"}})
        await db.planning_slots.update_one({"id": slot_id, "venue_id": venue["id"]}, {"$set": {"archived": True, "is_open": False}})
        return {"message": "Planning slot archived", "archived": True, "removed_applications": len(pending)}
    await db.applications.delete_many({"planning_slot_id": slot_id})
    await db.planning_slots.delete_one({"id": slot_id, "venue_id": venue["id"]})
    return {"message": "Planning slot deleted", "removed_applications": len(pending)}


# ============= CONCERT APPLICATIONS =============

@router.post("/planning/{slot_id}/apply")
async def apply_to_slot(slot_id: str, band_id: Optional[str] = None, request: Request = None, current_user: dict = Depends(get_current_user)):
    """Apply to a planning slot with optional band selection"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can apply")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Verify slot exists and is open
    slot = await db.planning_slots.find_one({"id": slot_id}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=404, detail="Planning slot not found")
    if not slot.get("is_open", True):
        raise HTTPException(status_code=400, detail="This slot is closed")
    
    # Check if already applied
    existing = await db.applications.find_one({
        "planning_slot_id": slot_id,
        "musician_id": musician["id"]
    })
    if existing:
        raise HTTPException(status_code=400, detail="Vous avez déjà postulé à ce créneau")
    
    await _check_artist_category(slot, musician, None, band_id if band_id and band_id != "solo" else None)

    # Determine band name based on band_id or use solo profile
    band_name = musician.get("pseudo", current_user["name"])  # Default to solo
    band_info = None
    
    if band_id and band_id != "solo":
        # Find the band in musician's bands list
        from utils.band_admin import find_own_band
        band_info = await find_own_band(db, musician, current_user["id"], band_id)
        
        if not band_info:
            # Try to find in bands collection
            band_doc = await db.bands.find_one({"id": band_id}, {"_id": 0})
            if band_doc and band_doc.get("leader_id") == musician["id"]:
                band_info = band_doc
            else:
                raise HTTPException(status_code=403, detail="Vous ne pouvez candidater qu'avec vos propres groupes")
        
        band_name = band_info.get("name", band_name)
    
    # Build 290 — corps JSON facultatif {message, contact_email, contact_phone}
    body = {}
    try:
        if request is not None and (await request.body()):
            body = await request.json()
    except Exception:
        body = {}
    if not isinstance(body, dict):
        body = {}
    custom_message = str(body.get("message") or "").strip()[:2000]

    app_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    app_doc = {
        "id": app_id,
        "planning_slot_id": slot_id,
        "musician_id": musician["id"],
        "musician_name": musician.get("pseudo", current_user["name"]),
        "band_id": band_id if band_id and band_id != "solo" else None,
        "band_name": band_name,
        "message": custom_message or f"Candidature de {band_name}",
        # Build 302 — coordonnées saisies volontairement ; aucune pour un mineur (contact via la messagerie)
        **(await _application_contact(current_user["id"], body.get("contact_email"), body.get("contact_phone"))),
        "status": "pending",
        "created_at": now
    }
    
    await db.applications.insert_one(app_doc)
    
    # 🔔 Notification temps réel : Nouvelle candidature
    try:
        from websocket import notify_new_application
        venue = await db.venues.find_one({"id": slot.get("venue_id")}, {"_id": 0})
        if venue and venue.get("user_id"):
            await notify_new_application(
                venue["user_id"],
                band_name,
                f"Créneau du {fr_date(slot.get('date'))}",
                app_id
            )
            # Legacy notification DB
            from routes.organizer_events import event_label
            await create_notification(
                venue["user_id"], 
                "application_received",
                "Nouvelle candidature" + await event_label(slot, venue),
                f"{band_name} a postulé pour le {fr_date(slot.get('date'))}",
                "/venue",
                data=application_notif_data(app_id, slot),
            )
    except Exception as e:
        logger.warning(f"Could not send WebSocket notification: {e}")
    
    return {"message": "Candidature envoyée avec succès", "application_id": app_id}


async def _application_contact(user_id: str, email, phone) -> dict:
    """Build 302 — mineur : jamais de coordonnées transmises à l'établissement."""
    from utils.age import is_minor
    if await is_minor(db, user_id):
        return {"contact_email": None, "contact_phone": None, "contact_via_messages_only": True}
    email = (str(email).strip()[:200] or None) if email else None
    phone = (str(phone).strip()[:50] or None) if phone else None
    return {"contact_email": email, "contact_phone": phone, "contact_via_messages_only": not (email or phone)}


@router.post("/applications", response_model=ConcertApplicationResponse)
async def create_application(data: ConcertApplication, request: Request, current_user: dict = Depends(get_current_user)):
    """Create an application to a planning slot (musician only).

    Build 218 — Support de la candidature en tant que plateau :
      - Si `plateau_id` est fourni → l'utilisateur doit être admin du plateau
        ET le plateau doit être `active`. La candidature est enregistrée comme
        une entité unique avec `plateau_id`, `plateau_title`, `plateau_members[]`.
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can apply")

    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")

    # Build 152.12 — Normalisation slot_id (accepte concert_id OU planning_slot_id)
    slot_id = data.planning_slot_id or data.concert_id
    if not slot_id:
        raise HTTPException(status_code=422, detail="Missing planning_slot_id or concert_id")

    # Build 218 — Branche "candidature de plateau"
    plateau = None
    plateau_title = None
    plateau_members = []
    if data.plateau_id:
        plateau = await db.plateaus.find_one({"id": data.plateau_id}, {"_id": 0})
        if not plateau:
            raise HTTPException(status_code=404, detail="Plateau introuvable")
        if plateau.get("admin_user_id") != current_user["id"]:
            raise HTTPException(status_code=403, detail="Seul l'admin du plateau peut le proposer à un créneau")
        if plateau.get("status") != "active":
            raise HTTPException(status_code=400, detail="Le plateau doit être complet et validé pour candidater")
        plateau_title = plateau.get("title")
        plateau_members = [
            {
                "musician_id": m.get("musician_id"),
                "project_name": m.get("project_name"),
                "music_styles": m.get("music_styles", []),
                "band_id": m.get("band_id"),
                "project_kind": m.get("project_kind"),
            }
            for m in (plateau.get("members") or []) if m.get("status") == "accepted"
        ]
        # band_name et band_id du doc candidature = titre + id du plateau (affichage côté venue)
        band_name = plateau_title
    else:
        # Build 152.15 — Fallback band_name → pseudo du musicien (mode Solo par défaut)
        band_name = data.band_name or musician.get("pseudo") or "Solo"
        is_solo = band_name == musician.get("pseudo") or "solo" in band_name.lower()

        # Build 320w — seul l'administrateur (créateur) d'un groupe peut postuler avec lui
        from utils.band_admin import find_own_band
        own_band = await find_own_band(db, musician, current_user["id"], data.band_id, None if is_solo and not data.band_id else band_name)
        if not is_solo:
            if not own_band:
                raise HTTPException(
                    status_code=403,
                    detail="Vous ne pouvez postuler qu'avec vos propres groupes ou votre profil solo"
                )

    slot = await db.planning_slots.find_one({"id": slot_id}, {"_id": 0})
    if not slot or not slot.get("is_open", True):
        raise HTTPException(status_code=404, detail="Planning slot not found or closed")
    if data.plateau_id and not slot.get("accepts_plateaus"):
        raise HTTPException(status_code=400, detail="Ce créneau n'est pas ouvert aux plateaux")
    wanted = slot.get("plateau_bands_count")
    if data.plateau_id and slot.get("plateau_only") and wanted and len(plateau_members) != int(wanted):
        raise HTTPException(status_code=400, detail={
            "code": "PLATEAU_SIZE_MISMATCH",
            "message": f"Cet établissement recherche un plateau de {wanted} groupes (le vôtre en compte {len(plateau_members)}).",
        })
    wanted_style = (slot.get("plateau_style") or "").strip().lower()
    if data.plateau_id and slot.get("plateau_only") and wanted_style:
        off = [m.get("project_name") or "?" for m in plateau_members
               if wanted_style not in [x.lower() for x in (m.get("music_styles") or [])]]
        if off:
            raise HTTPException(status_code=400, detail={
                "code": "PLATEAU_STYLE_MISMATCH",
                "message": f"Cet établissement recherche un plateau « {slot['plateau_style']} » : {', '.join(off)} ne joue{'nt' if len(off) > 1 else ''} pas ce style.",
                "projects": off,
            })
    if not data.plateau_id:
        await _check_artist_category(slot, musician, band_name, data.band_id)

    # Build 152.12 — Check if already applied → HTTP 409 avec detail structuré
    # Pour les plateaux : on dédoublonne par (slot, plateau_id) au lieu de (slot, musician_id)
    duplicate_filter = (
        {"planning_slot_id": slot_id, "plateau_id": data.plateau_id}
        if data.plateau_id else
        {"planning_slot_id": slot_id, "musician_id": musician["id"], "plateau_id": None}
    )
    existing = await db.applications.find_one(duplicate_filter)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Candidature déjà envoyée sur ce créneau",
                "code": "APPLICATION_ALREADY_EXISTS",
                "existing_application_id": existing.get("id"),
            }
        )

    app_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    # Build 152.12 — dump only known fields, force planning_slot_id normalisé
    payload_dump = data.model_dump()
    payload_dump.pop("concert_id", None)
    payload_dump["planning_slot_id"] = slot_id
    payload_dump["band_name"] = band_name
    # Build 218 — Enrichissement champs plateau
    if data.plateau_id:
        payload_dump["plateau_id"] = data.plateau_id
        payload_dump["plateau_title"] = plateau_title
        payload_dump["plateau_members"] = plateau_members
        payload_dump["band_type"] = "plateau"

    payload_dump.update(await _application_contact(current_user["id"], payload_dump.get("contact_email"), payload_dump.get("contact_phone")))
    app_doc = {
        "id": app_id,
        "musician_id": musician["id"],
        "musician_name": musician.get("pseudo") or current_user.get("name") or "Musicien",
        **payload_dump,
        "status": "pending",
        "created_at": now
    }

    try:
        await db.applications.insert_one(app_doc)
        app_doc.pop("_id", None)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Candidature déjà envoyée sur ce créneau",
                "code": "APPLICATION_ALREADY_EXISTS",
            }
        )

    # Notify venue owner
    venue = await db.venues.find_one({"id": slot["venue_id"]}, {"_id": 0})
    if venue:
        notif_msg = (
            f"🎸 Plateau \"{plateau_title}\" ({len(plateau_members)} artistes) a postulé pour le {fr_date(slot.get('date'))}"
            if data.plateau_id else
            f"{band_name} a postulé pour le {fr_date(slot.get('date'))}"
        )
        from routes.organizer_events import event_label
        await create_notification(
            venue["user_id"],
            "application_received",
            ("Nouvelle candidature" + (" (Plateau)" if data.plateau_id else "")) + await event_label(slot, venue),
            notif_msg,
            "/venue",
            data=application_notif_data(app_doc["id"], slot, data.plateau_id),
        )

    return ConcertApplicationResponse(**app_doc)


@router.get("/applications/my")
async def get_my_applications(request: Request, current_user: dict = Depends(get_current_user)):
    """Get all my applications (musician only)"""
    from fastapi import Response as FastAPIResponse
    import json as _json

    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can view their applications")

    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        empty = FastAPIResponse(content="[]", media_type="application/json")
        empty.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        empty.headers["CDN-Cache-Control"] = "no-cache"
        return empty

    applications = await db.applications.find({"musician_id": musician["id"]}, {"_id": 0}).to_list(100)

    # Pré-charger les bands du musicien (embedded) pour résoudre band_type rapidement
    embedded_bands = {b.get("id"): b for b in (musician.get("bands") or []) if b.get("id")}

    # Build 260 — préchargement en lot (créneaux, lieux, groupes) au lieu d'une requête par candidature
    slot_ids = list({a.get("planning_slot_id") for a in applications if a.get("planning_slot_id")})
    slots_map = {x["id"]: x for x in await db.planning_slots.find({"id": {"$in": slot_ids}}, {"_id": 0}).to_list(len(slot_ids) or 1)} if slot_ids else {}
    venue_ids = list({x.get("venue_id") for x in slots_map.values() if x.get("venue_id")})
    venues_map = {v["id"]: v for v in await db.venues.find({"id": {"$in": venue_ids}}, {"_id": 0, "id": 1, "name": 1, "city": 1}).to_list(len(venue_ids) or 1)} if venue_ids else {}
    band_ids = list({a.get("band_id") for a in applications if a.get("band_id") and not (embedded_bands.get(a.get("band_id")) or {}).get("band_type")})
    bands_map = {b["id"]: b for b in await db.bands.find({"id": {"$in": band_ids}}, {"_id": 0, "id": 1, "band_type": 1}).to_list(len(band_ids) or 1)} if band_ids else {}

    result = []
    for app in applications:
        slot = slots_map.get(app.get("planning_slot_id"))
        if slot:
            venue = venues_map.get(slot.get("venue_id"))

            # Slot + venue display fields
            app["slot_venue_name"] = slot.get("venue_name") or (venue.get("name") if venue else None)
            app["slot_venue_city"] = venue.get("city") if venue else None
            app["slot_date"] = slot.get("date")
            app["slot_start_time"] = slot.get("time") or slot.get("start_time")
            app["slot_end_time"] = slot.get("end_time")
            app["music_styles"] = slot.get("music_styles", [])

            # Légacy
            app["venue_name"] = slot.get("venue_name")

            # Build 152.15 — expose venue_id (et slot_venue_id) pour permettre au mobile
            # de rebrancher la candidature vers /venues/{id} sans passer par le nom.
            app["venue_id"] = slot.get("venue_id")
            app["slot_venue_id"] = slot.get("venue_id")

        # Résolution band_type (groupe vs Solo)
        bid = app.get("band_id")
        bt = None
        if bid:
            if bid in embedded_bands:
                bt = embedded_bands[bid].get("band_type")
            if not bt:
                band_doc = bands_map.get(bid)
                if band_doc:
                    bt = band_doc.get("band_type")
            if not bt:
                bt = "group"
        else:
            # Pas de band_id → considéré Solo (legacy + nouveau)
            bt = "Solo"
        app["band_type"] = bt

        result.append(app)

    # 🛡️ Build 95 — normaliser slot_date au format YYYY-MM-DD
    normalize_event_dates(result, fields=['slot_date', 'date'])

    response = FastAPIResponse(content=_json.dumps(result, default=str), media_type="application/json")
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["CDN-Cache-Control"] = "no-cache"
    response.headers["Pragma"] = "no-cache"
    return response


@router.get("/applications/sent")
async def get_sent_applications(request: Request, current_user: dict = Depends(get_current_user)):
    """Alias of /applications/my for REST symmetry — applications sent by the connected musician."""
    return await get_my_applications(request=request, current_user=current_user)


@router.get("/applications/received")
async def get_received_applications(request: Request, current_user: dict = Depends(get_current_user)):
    """All applications received across the venue's planning slots (venue only)."""
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venues can view received applications")

    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        return []

    # Build 276 — préchargement groupé (avant : 2 requêtes par candidature → 12 s, l'app abandonnait)
    slots = {
        s["id"]: s
        for s in await db.planning_slots.find(
            {"venue_id": venue["id"]},
            {"_id": 0, "id": 1, "date": 1, "time": 1, "start_time": 1, "end_time": 1, "music_styles": 1},
        ).to_list(2000)
    }
    if not slots:
        return []

    applications = await db.applications.find(
        {"planning_slot_id": {"$in": list(slots)}}, {"_id": 0}
    ).to_list(2000)
    musician_ids = list({a.get("musician_id") for a in applications if a.get("musician_id")})
    musicians = {
        m["id"]: m
        for m in await db.musicians.find(
            {"id": {"$in": musician_ids}}, {"_id": 0, "id": 1, "pseudo": 1, "city": 1}
        ).to_list(len(musician_ids) or 1)
    }

    result = []
    for app in applications:
        slot = slots.get(app["planning_slot_id"])
        if slot:
            app["slot_date"] = slot.get("date")
            app["slot_start_time"] = slot.get("time") or slot.get("start_time")
            app["slot_end_time"] = slot.get("end_time")
            app["music_styles"] = slot.get("music_styles", [])
        musician = musicians.get(app.get("musician_id"))
        if musician:
            app["musician_pseudo"] = musician.get("pseudo")
            app["musician_city"] = musician.get("city")
        result.append(app)

    # 🛡️ Build 95 — défense en profondeur : tronquer toute date ISO datetime à YYYY-MM-DD
    normalize_event_dates(result, fields=['date', 'slot_date'])

    return result


@router.get("/planning/{slot_id}/applications")
async def get_slot_applications(slot_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Get all applications for a planning slot (venue only)"""
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venues can view applications")
    
    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    slot = await db.planning_slots.find_one({"id": slot_id, "venue_id": venue["id"]}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=404, detail="Planning slot not found")
    
    applications = await db.applications.find({"planning_slot_id": slot_id}, {"_id": 0}).to_list(100)
    # Robust serialization : on tolère les vieux docs incomplets pour ne jamais renvoyer un 500
    result = []
    for a in applications:
        try:
            result.append(ConcertApplicationResponse(**a))
        except Exception as e:
            logger.warning(f"Skipping malformed application {a.get('id')}: {e}")
            # Fallback : on renvoie le doc brut (FastAPI gère via Pydantic permissive)
            result.append(a)
    return result


def auto_concert_title(app: dict, plateau_title: Optional[str] = None) -> str:
    """Build 240 — « Concert <plateau | groupe | musicien> »."""
    name = plateau_title or app.get("plateau_title") or app.get("band_name") or app.get("musician_name")
    return f"Concert {name}" if name else "Concert"


async def rename_auto_concert_titles() -> int:
    """Build 240 — Migration idempotente : concerts auto dont le titre est encore celui du créneau."""
    renamed = 0
    async for c in db.concerts.find(
        {"application_id": {"$exists": True}, "planning_slot_id": {"$exists": True}},
        {"_id": 0, "id": 1, "title": 1, "planning_slot_id": 1, "application_id": 1, "plateau_title": 1},
    ):
        slot = await db.planning_slots.find_one({"id": c["planning_slot_id"]}, {"_id": 0, "title": 1})
        if not slot or not slot.get("title") or c.get("title") != slot["title"]:
            continue
        app = await db.applications.find_one({"id": c["application_id"]}, {"_id": 0}) or {}
        new_title = auto_concert_title(app, c.get("plateau_title"))
        if new_title == c.get("title"):
            continue
        await db.concerts.update_one({"id": c["id"]}, {"$set": {"title": new_title}})
        await db.musicians.update_many(
            {"concerts": {"$elemMatch": {"id": c["id"], "title": slot["title"]}}},
            {"$set": {"concerts.$[e].title": new_title}},
            array_filters=[{"e.id": c["id"], "e.title": slot["title"]}],
        )
        renamed += 1
    return renamed


def _amount_of(payment) -> Optional[float]:
    import re
    m = re.search(r"\d+(?:[.,]\d+)?", str(payment or ""))
    return float(m.group(0).replace(",", ".")) if m else None


async def ensure_special_event(app: dict, slot: dict, venue: dict, kind: str) -> str:
    """Build 304 — karaoké / spectacle accepté → événement de l'onglet correspondant (idempotent)."""
    artist = app.get("band_name") or app.get("musician_name") or "Artiste"
    base = {
        "venue_id": venue["id"], "venue_name": venue.get("name", ""),
        "date": slot.get("date"), "start_time": slot.get("time") or slot.get("start_time") or "",
        "end_time": slot.get("end_time"), "description": slot.get("description"),
        "payment_method": slot.get("payment_method"), "payment_mode": slot.get("payment_mode"),
        "amount": _amount_of(slot.get("payment")), "payment_status": "pending",
        "application_id": app["id"], "planning_slot_id": slot.get("id"),
        "musician_id": app.get("musician_id"), "source": "application_accepted",
    }
    if kind == "karaoke":
        event_id, coll = f"{app['id']}_karaoke", db.karaoke
        doc = {**base, "title": slot.get("title") or "Karaoké", "music_styles": [], "host_name": artist}
    else:
        event_id, coll = f"{app['id']}_spectacle", db.spectacle
        genres = slot.get("spectacle_genres") or []
        doc = {**base, "type": genres[0] if genres else "Spectacle", "artist_name": artist, "price": None,
               "title": slot.get("title")}
    from utils.organizers import festival_fields
    doc.update(await festival_fields(db, slot))  # Build 327
    await coll.update_one({"id": event_id},
                          {"$set": doc, "$setOnInsert": {"id": event_id, "created_at": datetime.now(timezone.utc).isoformat()}},
                          upsert=True)
    # Build 308 — copie chez l'artiste : planning, comptabilité et factures comme un concert
    if app.get("musician_id"):
        await db.musicians.update_one(
            {"id": app["musician_id"], "concerts.id": {"$ne": event_id}},
            {"$push": {"concerts": {
                "id": event_id, "event_kind": kind,
                "venue_name": venue.get("name"), "venue_id": venue.get("id"), "city": venue.get("city", ""),
                "region": venue.get("region", ""),
                "date": slot.get("date"), "start_time": base["start_time"], "end_time": slot.get("end_time"),
                "title": doc.get("title") or ("Karaoké" if kind == "karaoke" else "Spectacle"),
                "band_name": artist, "cachet": base["amount"], "is_guso": slot.get("is_guso", False),
                "payment_status": "pending", "planning_slot_id": slot.get("id"),
                "application_id": app["id"], "source": "application_accepted",
            }}},
        )
    return event_id


async def ensure_application_concert(app: dict, slot: dict, venue: dict):
    """Build 239 — Garantit le concert `<application_id>_concert` d'une candidature acceptée (idempotent).

    Retourne (concert_id, resolved_band_id).
    """
    app_id = app["id"]
    # 🎵 INSERT INTO db.concerts (single source of truth pour /api/bands/{band_id}/events)
    #
    # Build 152.22 — Résolution du band_id fiable pour le mobile :
    #   • On donne PRIORITÉ à l'inline `musicians.bands[]` (source de vérité mobile)
    #   • Si app.band_id matche un inline band → on le garde
    #   • Sinon on cherche l'inline band ayant le même NAME que app.band_name
    #     (utile pour app.band_id vide ou pointant vers un doublon db.bands legacy)
    #   • En dernier recours, fallback sur db.bands + Solo comme avant
    resolved_band_id = app.get("band_id")
    resolved_band_type = None

    musician_for_band = await db.musicians.find_one({"id": app["musician_id"]}, {"_id": 0}) if app.get("musician_id") else None
    inline_bands = (musician_for_band or {}).get("bands") or []

    def _find_inline_by_id(bid):
        for b in inline_bands:
            if b.get("id") == bid or b.get("band_id") == bid:
                return b
        return None

    def _find_inline_by_name(name):
        if not name:
            return None
        target = name.strip().lower()
        for b in inline_bands:
            if (b.get("name") or "").strip().lower() == target:
                return b
        return None

    if musician_for_band:
        # 1) L'app pointe déjà vers un inline band → OK
        inline_match = _find_inline_by_id(resolved_band_id) if resolved_band_id else None
        # 2) Sinon fallback par NAME (band_id vide OU pointe vers un doublon legacy db.bands)
        if not inline_match:
            inline_match = _find_inline_by_name(app.get("band_name"))
        # 3) Sinon (Solo sans band_name explicite) : premier inline band Solo
        if not inline_match:
            for b in inline_bands:
                if b.get("band_type") == "Solo":
                    inline_match = b
                    break

        if inline_match:
            resolved_band_id = inline_match.get("id") or inline_match.get("band_id")
            resolved_band_type = inline_match.get("band_type") or resolved_band_type

    # 4) Dernier recours : db.bands Solo (rétrocompat)
    if not resolved_band_id and musician_for_band:
        solo_band = await db.bands.find_one(
            {"leader_id": musician_for_band["id"], "band_type": "Solo"},
            {"_id": 0, "id": 1}
        )
        if solo_band:
            resolved_band_id = solo_band["id"]
            resolved_band_type = "Solo"

    if not resolved_band_type and resolved_band_id:
        # Lookup band_type pour info
        band_doc = await db.bands.find_one({"id": resolved_band_id}, {"_id": 0, "band_type": 1})
        if band_doc:
            resolved_band_type = band_doc.get("band_type") or "group"

    concert_doc_id = app_id + "_concert"
    existing_concert = await db.concerts.find_one(
        {"$or": [{"id": concert_doc_id}, {"application_id": app_id}]}, {"_id": 0, "id": 1}
    )
    if existing_concert:
        concert_doc_id = existing_concert["id"]
    else:
        concert_doc = {
            "id": concert_doc_id,
            "venue_id": venue.get("id"),
            "venue_name": venue.get("name"),
            "band_id": resolved_band_id,  # peut être None si vraiment aucun band trouvé
            "band_name": app.get("band_name"),
            "band_type": resolved_band_type,
            "musician_id": app.get("musician_id"),
            "date": slot.get("date"),
            "start_time": slot.get("time") or slot.get("start_time"),
            "end_time": slot.get("end_time"),
            "title": auto_concert_title(app),
            "description": slot.get("description"),
            "music_styles": slot.get("music_styles", []),
            "payment": slot.get("payment"),
            "is_guso": slot.get("is_guso", False),
            "has_catering": slot.get("has_catering"),
            "catering_drinks": slot.get("catering_drinks"),
            "catering_drinks_tbd": slot.get("catering_drinks_tbd", False),
            "catering_respect": slot.get("catering_respect"),
            "catering_tbd": slot.get("catering_tbd"),
            "has_meals": slot.get("has_meals"),
            "meals_count": slot.get("meals_count"),
            "has_accommodation": slot.get("has_accommodation"),
            "accommodation_capacity": slot.get("accommodation_capacity"),
            "accommodation_tbd": slot.get("accommodation_tbd"),
            "payment_type": slot.get("payment_type"),
            "bands": [{
                "name": app.get("band_name") or app.get("musician_name") or "Artiste",
                "id": resolved_band_id,
                "musician_id": app.get("musician_id"),
                "members_count": 1,
            }],
            "status": "confirmed",
            "source": "application_accepted",
            "planning_slot_id": slot["id"],
            "application_id": app_id,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        # Build 239b — pas de None (sinon ConcertEventResponse rejette les bool/int non-Optional)
        concert_doc = {k: v for k, v in concert_doc.items() if v is not None}
        from utils.organizers import festival_fields
        concert_doc.update(await festival_fields(db, slot))  # Build 327 — lieu réel + programmation non publiée
        try:
            await db.concerts.insert_one(concert_doc)
            concert_doc.pop("_id", None)
            from utils.nearby_alert import schedule as alert_nearby
            if not concert_doc.get("unpublished"):
                alert_nearby(db, dict(concert_doc))  # Build 320zv
        except Exception as e:
            logger.warning(f"Failed to insert concert from accepted application {app_id}: {e}")

    # Copie planning musicien (reste visible même si le créneau est supprimé) — hors plateau
    if musician_for_band and not app.get("plateau_id"):
        await db.musicians.update_one(
            {"id": musician_for_band["id"], "concerts.id": {"$ne": concert_doc_id}},
            {"$push": {"concerts": {
                "id": concert_doc_id,
                "venue_name": venue.get("name"),
                "venue_id": venue.get("id"),
                "city": venue.get("city", ""),
                "date": slot.get("date"),
                "start_time": slot.get("time") or slot.get("start_time"),
                "end_time": slot.get("end_time"),
                "title": auto_concert_title(app),
                "band_name": app.get("band_name"),
                "band_id": resolved_band_id,
                "is_guso": slot.get("is_guso", False),
                "payment_status": "pending",
                "planning_slot_id": slot["id"],
                "application_id": app_id,
                "source": "application_accepted",
            }}},
        )
    return concert_doc_id, resolved_band_id



async def backfill_missing_application_concerts() -> int:
    """Build 239 — Migration idempotente : concert manquant pour les candidatures acceptées à venir."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    # Build 239b — répare les concerts auto-créés contenant des champs null
    async for c in db.concerts.find({"source": "application_accepted"}, {"_id": 0}):
        nulls = {k: "" for k, v in c.items() if v is None}
        if nulls:
            await db.concerts.update_one({"id": c["id"]}, {"$unset": nulls})
    created = 0
    async for app in db.applications.find({"status": "accepted"}, {"_id": 0}):
        if await db.concerts.find_one({"$or": [{"id": f"{app['id']}_concert"}, {"application_id": app["id"]}]}, {"_id": 1}):
            continue
        slot = await db.planning_slots.find_one({"id": app.get("planning_slot_id")}, {"_id": 0})
        if not slot or str(slot.get("date") or "") < today:
            continue
        from utils.artist_categories import slot_kind
        if slot_kind(slot) in ("karaoke", "spectacle"):
            continue
        mid = app.get("musician_id")
        if mid and await db.concerts.find_one({
            "venue_id": slot.get("venue_id"), "date": slot.get("date"),
            "$or": [{"musician_id": mid}, {"bands.musician_id": mid}],
        }, {"_id": 1}):
            continue
        venue = await db.venues.find_one({"id": slot.get("venue_id")}, {"_id": 0})
        if not venue:
            continue
        try:
            await ensure_application_concert(app, slot, venue)
            created += 1
        except Exception as e:
            logger.warning(f"Backfill concert failed for {app['id']}: {e}")
    return created


@router.post("/applications/{app_id}/accept")
async def accept_application(app_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Build 327 — acceptations simultanées : un verrou par appel, puis contrôle des places restantes."""
    app = await db.applications.find_one({"id": app_id}, {"_id": 0, "planning_slot_id": 1, "status": 1})
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    slot_id = app["planning_slot_id"]
    now = datetime.now(timezone.utc)
    await db.slot_locks.delete_many({"_id": f"accept:{slot_id}", "at": {"$lt": (now - timedelta(seconds=60)).isoformat()}})
    try:
        await db.slot_locks.insert_one({"_id": f"accept:{slot_id}", "at": now.isoformat()})
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Une autre acceptation est en cours pour cet appel : réessayez dans un instant")
    try:
        if app.get("status") != "accepted":
            slot = await db.planning_slots.find_one({"id": slot_id}, {"_id": 0, "num_bands_needed": 1})
            places = max(int((slot or {}).get("num_bands_needed") or 1), 1)
            if await db.applications.count_documents({"planning_slot_id": slot_id, "status": "accepted"}) >= places:
                raise HTTPException(status_code=409, detail=f"Toutes les places de cet appel sont déjà attribuées ({places}/{places})")
        return await _accept_application_impl(app_id, request, current_user)
    finally:
        await db.slot_locks.delete_one({"_id": f"accept:{slot_id}"})


async def _accept_application_impl(app_id: str, request: Request, current_user: dict):
    """Accept an application (venue only).

    Side-effects garantis :
      1. applications.status = "accepted"
      2. Si num_bands_needed est atteint → planning_slots.is_open = False
      3. INSERT db.concerts (band_id rempli — pour Solo, on résout via musicians.bands[band_type=Solo] ou db.bands[band_type=Solo])
      4. push musicians.upcoming_concerts (legacy mobile)
      5. WebSocket notify_application_status + DB notification
      6. Si band_name → notification au band admin
    """
    from fastapi import Response as FastAPIResponse
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venues can accept applications")

    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=403, detail="Not authorized")

    app = await db.applications.find_one({"id": app_id}, {"_id": 0})
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    slot = await db.planning_slots.find_one({"id": app["planning_slot_id"], "venue_id": venue["id"]}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=403, detail="Not authorized")


    # Update application status
    await db.applications.update_one({"id": app_id}, {"$set": {"status": "accepted"}})
    
    # Audit log: Application accepted
    await log_action(
        user_id=current_user["id"],
        user_role=current_user["role"],
        action="accept_application",
        resource_type="concert_application",
        resource_id=app_id,
        details={
            "slot_date": slot.get("date"),
            "musician_id": app.get("musician_id"),
            "band_name": app.get("band_name")
        },
        request=request,
        status="success"
    )
    
    # Count accepted applications for this slot
    accepted_count = await db.applications.count_documents({
        "planning_slot_id": slot["id"],
        "status": "accepted"
    })
    
    # Get number of bands needed (default to 1 if not set)
    # Build 152.16 — normalisation `max(..., 1)` pour rester cohérent avec la logique de
    # réouverture dans routes/cancellation.py (évite le cas num_bands_needed=0).
    num_bands_needed = max(int(slot.get("num_bands_needed") or 1), 1)
    
    # Close slot only if we have enough accepted bands
    if accepted_count >= num_bands_needed:
        await db.planning_slots.update_one({"id": slot["id"]}, {"$set": {"is_open": False}})
        # Build 320x — créneau complet : les autres candidatures en attente sont closes et les candidats prévenus
        others = await db.applications.find(
            {"planning_slot_id": slot["id"], "status": "pending", "id": {"$ne": app_id}}, {"_id": 0}
        ).to_list(200)
        for other in others:
            await db.applications.update_one(
                {"id": other["id"], "status": "pending"},
                {"$set": {"status": "rejected", "auto_rejected": True, "rejected_reason": "slot_filled"}},
            )
            other_musician = await db.musicians.find_one({"id": other.get("musician_id")}, {"_id": 0, "user_id": 1})
            if not other_musician:
                continue
            try:
                from websocket import notify_application_status
                await notify_application_status(other_musician["user_id"], "rejected", f"Créneau du {fr_date(slot.get('date'))}", venue.get("name", "un établissement"))
            except Exception as e:
                logger.warning(f"Could not send WebSocket notification: {e}")
            from routes.organizer_events import where_label
            await create_notification(
                other_musician["user_id"],
                "application_rejected",
                "Créneau pourvu",
                f"Le créneau du {fr_date(slot.get('date'))} {(await where_label(slot, venue))[0]} a été pourvu : votre candidature n'a pas été retenue",
                None,
                data=application_notif_data(other["id"], slot),
            )
            if other.get("plateau_id"):
                await _email_plateau_members(other, "slot_filled", venue, slot)
            else:
                _email_application(other_musician["user_id"], "slot_filled", venue, slot, other["id"])

    # Build 304 — karaoké / spectacle : événement de l'onglet dédié ; DJ et musiciens : concert
    from utils.artist_categories import slot_kind
    kind = slot_kind(slot)
    if kind in ("karaoke", "spectacle"):
        await ensure_special_event(app, slot, venue, kind)
        concert_doc_id, resolved_band_id = None, None
    else:
        # 🎵 Build 239 — concert garanti (idempotent, même si déjà accepté)
        concert_doc_id, resolved_band_id = await ensure_application_concert(app, slot, venue)

    # Build 237 — candidature plateau : concert rattaché au plateau + plannings membres (sans notif membres)
    if app.get("plateau_id"):
        try:
            from routes.plateaus import book_plateau_concert
            plateau_doc = await db.plateaus.find_one({"id": app["plateau_id"]}, {"_id": 0})
            if plateau_doc:
                await db.concerts.update_one(
                    {"id": concert_doc_id},
                    {"$set": {"plateau_id": plateau_doc["id"], "plateau_title": plateau_doc.get("title"),
                              "title": auto_concert_title(app, plateau_doc.get("title")),
                              "band_name": plateau_doc.get("title"), "band_id": None, "band_type": "plateau",
                              "bands": [{"name": plateau_doc.get("title"), "id": None, "plateau_id": plateau_doc["id"],
                                         "members_count": len([m for m in plateau_doc.get("members", []) if m.get("status") == "accepted"])}]}},
                )
                linked = await db.concerts.find_one({"id": concert_doc_id}, {"_id": 0})
                if linked:
                    await book_plateau_concert(linked, venue, plateau_doc, notify=False)
        except Exception as e:
            logger.warning(f"Plateau concert link failed for {app_id}: {e}")
    
    # Notify musician
    musician = await db.musicians.find_one({"id": app["musician_id"]}, {"_id": 0})
    if musician:
        # 🔔 Notification temps réel : Candidature acceptée
        try:
            from websocket import notify_application_status
            await notify_application_status(
                musician["user_id"],
                "accepted",
                f"Créneau du {fr_date(slot.get('date'))}",
                venue.get("name", "un établissement")
            )
        except Exception as e:
            logger.warning(f"Could not send WebSocket notification: {e}")
        
        if app.get("plateau_id"):
            from routes.plateaus import notify_plateau_application_response
            await notify_plateau_application_response(app, slot, venue, accepted=True)
            await _email_plateau_members(app, "accepted", venue, slot)
        else:
            # Legacy notification DB
            await create_notification(
                musician["user_id"],
                "application_accepted",
                "Candidature acceptée!",
                f"Votre candidature pour le {fr_date(slot.get('date'))} {(await _wl(slot, venue))[0]} a été acceptée!",
                f"/venue/{venue['id']}",
                data=application_notif_data(app_id, slot),
                push=False,
            )
            # Build 152.9 — Push notif (never block main flow)
            try:
                await send_push(
                    recipients=[musician["user_id"]],
                    data={
                        "title": "🎉 Candidature acceptée !",
                        "message": f"{(await _wl(slot, venue))[1]} a accepté votre candidature du {fr_date(slot.get('date'))}",
                        "action_url": "/(tabs)/applications",
                        # Build 152.18 — deeplink explicite pour SuprSend (route liste mobile)
                        "deeplink": "jamconnexion:///(tabs)/applications",
                        "type": "application_accepted",
                        **application_notif_data(app_id, slot),
                    },
                    idempotency_key=f"app-accept-{app_id}",
                )
            except Exception as e:
                logger.warning(f"Push failed (application_accepted): {e}")
            _email_application(musician["user_id"], "accepted", venue, slot, app_id)
        
        # 🎵 ADD CONCERT TO MUSICIAN'S PLANNING
        # Create concert entry for the accepted application
        concert_entry = {
            "id": app_id + "_concert",  # Unique ID based on application
            "venue_name": venue.get("name"),
            "venue_id": venue.get("id"),
            "city": venue.get("city", ""),
            "date": slot.get("date"),
            "time": slot.get("time"),
            "title": slot.get("title", "Concert"),
            "description": slot.get("description"),
            "payment": slot.get("payment"),
            "is_guso": slot.get("is_guso", False),
            "source": "application_accepted",
            "planning_slot_id": slot["id"]
        }
        
        # Add to musician's upcoming concerts/events
        await db.musicians.update_one(
            {"id": app["musician_id"]},
            {"$push": {"upcoming_concerts": concert_entry}}
        )
    
    # Find and notify the band admin if applicable
    band_name = app.get("band_name")
    if band_name:
        # Search for the band across all musicians
        all_musicians = await db.musicians.find({}, {"_id": 0, "bands": 1, "user_id": 1, "pseudo": 1, "id": 1}).to_list(1000)
        
        for m in all_musicians:
            if m.get("bands"):
                for band in m["bands"]:
                    if band.get("name") == band_name and band.get("admin_id"):
                        # Found the band admin!
                        admin_id = band["admin_id"]
                        
                        # Get admin's full profile
                        admin_musician = await db.musicians.find_one({"id": admin_id}, {"_id": 0})
                        if admin_musician:
                            # Send notification to the band admin
                            await create_notification(
                                admin_musician["user_id"], 
                                "band_concert_confirmed",
                                f"🎉 Concert confirmé pour {band_name}",
                                f"{venue['name']} a validé votre groupe pour le {fr_date(slot.get('date'))}. Vous pouvez maintenant communiquer avec l'établissement.",
                                f"/venue/{venue['id']}"
                            )
                            
                            # 🎵 ADD CONCERT TO BAND ADMIN'S PLANNING
                            # Also add to the band admin's upcoming concerts
                            band_concert_entry = {
                                "id": app_id + "_band_concert",
                                "venue_name": venue.get("name"),
                                "venue_id": venue.get("id"),
                                "city": venue.get("city", ""),
                                "date": slot.get("date"),
                                "time": slot.get("time"),
                                "title": slot.get("title", f"Concert {band_name}"),
                                "description": slot.get("description"),
                                "payment": slot.get("payment"),
                                "is_guso": slot.get("is_guso", False),
                                "band_name": band_name,
                                "source": "band_application_accepted",
                                "planning_slot_id": slot["id"]
                            }
                            
                            await db.musicians.update_one(
                                {"id": admin_id},
                                {"$push": {"upcoming_concerts": band_concert_entry}}
                            )
                        break

    # Réponse + Cache-Control no-cache (Cloudflare)
    response = FastAPIResponse(
        content=__import__("json").dumps({
            "message": "Application accepted", "concert_id": concert_doc_id,
            "band_id": resolved_band_id if resolved_band_id and not app.get("plateau_id") else None,
            "event_kind": kind,  # Build 304 — music | dj | karaoke | spectacle
            "event_id": f"{app_id}_{kind}" if kind in ("karaoke", "spectacle") else concert_doc_id,
        }),
        media_type="application/json"
    )
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["CDN-Cache-Control"] = "no-cache"
    response.headers["Pragma"] = "no-cache"
    return response


@router.post("/applications/{app_id}/reject")
async def reject_application(app_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Reject an application (venue only)"""
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venues can reject applications")
    
    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    app = await db.applications.find_one({"id": app_id}, {"_id": 0})
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    slot = await db.planning_slots.find_one({"id": app["planning_slot_id"], "venue_id": venue["id"]}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.applications.update_one({"id": app_id}, {"$set": {"status": "rejected"}})
    
    # Audit log: Application rejected
    await log_action(
        user_id=current_user["id"],
        user_role=current_user["role"],
        action="reject_application",
        resource_type="concert_application",
        resource_id=app_id,
        details={
            "slot_date": slot.get("date"),
            "musician_id": app.get("musician_id"),
            "band_name": app.get("band_name")
        },
        request=request,
        status="success"
    )
    
    # Notify musician
    musician = await db.musicians.find_one({"id": app["musician_id"]}, {"_id": 0})
    if musician:
        # 🔔 Notification temps réel : Candidature refusée
        try:
            from websocket import notify_application_status
            await notify_application_status(
                musician["user_id"],
                "rejected",
                f"Créneau du {fr_date(slot.get('date'))}",
                venue.get("name", "un établissement")
            )
        except Exception as e:
            logger.warning(f"Could not send WebSocket notification: {e}")
        
        if app.get("plateau_id"):
            from routes.plateaus import notify_plateau_application_response
            await notify_plateau_application_response(app, slot, venue, accepted=False)
            await _email_plateau_members(app, "rejected", venue, slot)
        else:
            # Legacy notification DB
            await create_notification(
                musician["user_id"], 
                "application_rejected",
                "Candidature non retenue",
                f"Votre candidature pour le {fr_date(slot.get('date'))} {(await _wl(slot, venue))[0]} n'a pas été retenue",
                None,
                data=application_notif_data(app_id, slot),
            )
        _email_application(musician["user_id"], "rejected", venue, slot, app_id)
    
    return {"message": "Application rejected"}


@router.delete("/applications/my/{app_id}")
async def cancel_my_application(app_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Cancel own application (musician only, pending status only)"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can cancel their applications")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    app = await db.applications.find_one({"id": app_id}, {"_id": 0})
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Verify the application belongs to this musician
    if app["musician_id"] != musician["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to cancel this application")
    
    # Only pending applications can be cancelled by musicians
    if app.get("status") != "pending":
        raise HTTPException(
            status_code=400, 
            detail="Seules les candidatures en attente peuvent être annulées"
        )
    
    # Delete the application
    await db.applications.delete_one({"id": app_id})
    
    # Notify venue about cancellation
    slot = await db.planning_slots.find_one({"id": app["planning_slot_id"]}, {"_id": 0})
    if slot:
        venue = await db.venues.find_one({"id": slot["venue_id"]}, {"_id": 0})
        if venue and venue.get("user_id"):
            # Check notification preferences
            from utils.notification_preferences import should_send_notification
            should_notify = await should_send_notification(venue["user_id"], "application_cancellation", "venue")
            
            if should_notify:
                await create_notification(
                    venue["user_id"],
                    "application_cancelled",
                    "Candidature annulée",
                    f"{app.get('musician_name', 'Un musicien')} a annulé sa candidature pour le créneau du {fr_date(slot.get('date'))}",
                    None,
                    data=application_notif_data(app_id, slot, app.get("plateau_id")),
                )
                logger.info(f"✓ Cancellation notification sent to venue {venue['user_id']}")
            else:
                logger.info(f"Notification skipped for venue {venue['user_id']} (application_cancellation disabled)")
    
    return {"message": "Candidature annulée avec succès"}


@router.delete("/applications/{app_id}")
async def delete_application(app_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Delete an application (venue can cancel an accepted application)"""
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venues can delete applications")
    
    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    app = await db.applications.find_one({"id": app_id}, {"_id": 0})
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    slot = await db.planning_slots.find_one({"id": app["planning_slot_id"], "venue_id": venue["id"]}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # If the application was accepted, notify the musician about cancellation
    if app.get("status") == "accepted":
        musician = await db.musicians.find_one({"id": app["musician_id"]}, {"_id": 0})
        if musician:
            await create_notification(
                musician["user_id"],
                "application_cancelled",
                "Candidature annulée",
                f"Votre candidature acceptée pour le {fr_date(slot.get('date'))} chez {venue['name']} a été annulée par l'établissement.",
                None,
                data=application_notif_data(app_id, slot, app.get("plateau_id")),
            )
        
        # Reopen slot if it was closed due to this application
        accepted_count = await db.applications.count_documents({
            "planning_slot_id": slot["id"],
            "status": "accepted"
        })
        
        # After deleting this one, check if we need to reopen
        if accepted_count - 1 < slot.get("num_bands_needed", 1):
            await db.planning_slots.update_one(
                {"id": slot["id"]},
                {"$set": {"is_open": True}}
            )
    
    # Delete the application
    await db.applications.delete_one({"id": app_id})
    
    return {"message": "Application deleted"}

# Build 217 (sync mobile) — Reconsidérer une candidature (accepted/rejected → pending).
# Endpoint canonique : PATCH /applications/{id}
# Alias historique demandé par le mobile en fallback : POST /applications/{id}/reset
async def _reset_application_to_pending(app_id: str, current_user: dict):
    """Repasse une candidature à `pending` (venue only) et nettoie proprement les side-effects
    créés par accept_application : suppression du concert auto-créé + réouverture du slot si besoin.

    Ne re-notifie pas le musicien (choix produit : l'action reste discrète — le passage à pending
    déclenche déjà l'affichage "En attente" côté musicien via son écran de candidatures).
    """
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venues can reset applications")

    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=403, detail="Not authorized")

    app = await db.applications.find_one({"id": app_id}, {"_id": 0})
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    slot = await db.planning_slots.find_one(
        {"id": app.get("planning_slot_id"), "venue_id": venue["id"]}, {"_id": 0}
    )
    if not slot:
        raise HTTPException(status_code=403, detail="Not authorized")

    previous_status = app.get("status")
    if previous_status == "pending":
        return {"message": "Application already pending", "status": "pending"}

    # 1) Reset du statut
    await db.applications.update_one({"id": app_id}, {"$set": {"status": "pending"}})

    # 2) Si l'app était acceptée : supprimer le concert auto-créé + rouvrir le slot si besoin
    if previous_status == "accepted":
        # Concert créé par accept_application (id = app_id + "_concert" OU application_id == app_id)
        removed_ids = await db.concerts.distinct("id", {"$or": [{"id": f"{app_id}_concert"}, {"application_id": app_id}]})
        await db.concerts.delete_many({
            "$or": [
                {"id": f"{app_id}_concert"},
                {"application_id": app_id},
            ]
        })
        from routes.plateaus import purge_concert_copies
        await purge_concert_copies(removed_ids + [f"{app_id}_concert"])
        await db.karaoke.delete_one({"id": f"{app_id}_karaoke"})  # Build 304
        await db.spectacle.delete_one({"id": f"{app_id}_spectacle"})
        await db.musicians.update_many(  # Build 308 — copie chez l'artiste
            {"concerts.id": {"$in": [f"{app_id}_karaoke", f"{app_id}_spectacle"]}},
            {"$pull": {"concerts": {"id": {"$in": [f"{app_id}_karaoke", f"{app_id}_spectacle"]}}}},
        )

        # Réouverture du slot si l'acceptation avait rempli les places
        remaining_accepted = await db.applications.count_documents({
            "planning_slot_id": slot["id"],
            "status": "accepted",
        })
        num_needed = max(int(slot.get("num_bands_needed") or 1), 1)
        if remaining_accepted < num_needed:
            await db.planning_slots.update_one(
                {"id": slot["id"]}, {"$set": {"is_open": True}}
            )

    # Audit
    try:
        await log_action(
            user_id=current_user["id"],
            user_role=current_user["role"],
            action="reset_application",
            resource_type="concert_application",
            resource_id=app_id,
            details={"previous_status": previous_status, "slot_date": slot.get("date")},
            status="success",
        )
    except Exception as e:
        logger.warning(f"log_action failed for reset_application {app_id}: {e}")

    return {"message": "Application reset to pending", "status": "pending", "previous_status": previous_status}


@router.patch("/applications/{app_id}")
async def patch_application(app_id: str, payload: dict, current_user: dict = Depends(get_current_user)):
    """Update partiel d'une candidature (venue only).

    Champ supporté aujourd'hui : `status`.
      - `status: "pending"`  → reconsidérer (undo accept/reject) — voir _reset_application_to_pending
      - `status: "accepted"` → rediriger vers l'endpoint dédié /accept
      - `status: "rejected"` → rediriger vers l'endpoint dédié /reject
    """
    status_value = (payload or {}).get("status")
    if not status_value:
        raise HTTPException(status_code=400, detail="Field 'status' is required")

    if status_value == "pending":
        return await _reset_application_to_pending(app_id, current_user)

    # Pour accepted/rejected, on redirige vers les endpoints dédiés qui gèrent les side-effects.
    raise HTTPException(
        status_code=400,
        detail=(
            "Pour passer à 'accepted' ou 'rejected', utiliser respectivement "
            "POST /applications/{id}/accept ou POST /applications/{id}/reject. "
            "Le PATCH n'accepte que status='pending' (reconsidérer)."
        ),
    )


@router.post("/applications/{app_id}/reset")
async def reset_application(app_id: str, current_user: dict = Depends(get_current_user)):
    """Alias explicite du PATCH → { status: 'pending' } (mobile fallback)."""
    return await _reset_application_to_pending(app_id, current_user)


@router.get("/musician/calendar-events")
async def get_musician_calendar_events(request: Request, current_user: dict = Depends(get_current_user)):
    """Get all calendar events for a musician (accepted applications + confirmed concerts)"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can view their calendar")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        return {"events": [], "eventsByDate": {}}
    
    events = []
    events_by_date = {}
    
    # 1. Get accepted applications (candidatures acceptées)
    accepted_apps = await db.applications.find({
        "musician_id": musician["id"],
        "status": "accepted"
    }, {"_id": 0}).to_list(1000)
    
    # Build 260 — préchargement en lot des créneaux et lieux
    _sids = list({a.get("planning_slot_id") for a in accepted_apps if a.get("planning_slot_id")})
    _slots = {x["id"]: x for x in await db.planning_slots.find({"id": {"$in": _sids}}, {"_id": 0}).to_list(len(_sids) or 1)} if _sids else {}
    _vids = list({x.get("venue_id") for x in _slots.values() if x.get("venue_id")})
    _venues = {v["id"]: v for v in await db.venues.find({"id": {"$in": _vids}}, {"_id": 0, "id": 1, "name": 1, "city": 1, "department": 1, "latitude": 1, "longitude": 1}).to_list(len(_vids) or 1)} if _vids else {}

    from utils.concert_sync import enrich, _dj_bands
    dj_set = _dj_bands(musician)
    for app in accepted_apps:
        slot = _slots.get(app.get("planning_slot_id"))
        if not slot:
            continue
        venue = _venues.get(slot.get("venue_id"))
        if not venue:
            continue
        
        date = slot.get("date")
        if not date:
            continue
            
        event = {
            "type": "accepted_application",
            "date": date,
            "time": slot.get("time") or slot.get("start_time"),
            "venue_name": venue.get("name"),
            "venue_city": venue.get("city"),
            "venue_department": venue.get("department"),
            "venue_id": venue.get("id"),
            "venue_latitude": venue.get("latitude"),
            "venue_longitude": venue.get("longitude"),
            "band_name": app.get("band_name"),
            "title": f"Concert - {venue.get('name')}",
            "description": slot.get("description"),
            "slot_id": slot.get("id"),
            "application_id": app.get("id"),
            # Build 323
            "event_kind": enrich({"band_name": app.get("band_name")}, musician, dj_set)["event_kind"],
            "role": "artist",
            "cachet": enrich({"payment": slot.get("payment"), "amount": slot.get("amount")}, musician, dj_set).get("cachet"),
            "payment_status": "pending",
        }
        events.append(event)
        
        # Add to events_by_date for calendar coloring
        if date not in events_by_date:
            events_by_date[date] = []
        events_by_date[date].append(event)
    
    # 2. Get confirmed concerts from musician's concerts list
    from utils.concert_sync import enrich_all
    concerts = enrich_all(musician.get("concerts", []), musician)  # Build 323 — event_kind / role / cachet
    for concert in concerts:
        date = concert.get("date")
        if not date:
            continue
            
        event = {
            "type": "confirmed_concert",
            "date": date,
            "time": concert.get("time") or concert.get("start_time"),
            "venue_name": concert.get("venue_name"),
            "venue_city": concert.get("city"),
            "band_name": concert.get("band_name"),
            "plateau_id": concert.get("plateau_id"),
            "plateau_title": concert.get("plateau_title"),
            "venue_department": concert.get("department"),
            "venue_id": concert.get("venue_id"),
            "venue_latitude": concert.get("latitude"),
            "venue_longitude": concert.get("longitude"),
            "title": f"Concert - {concert.get('venue_name', 'Lieu non spécifié')}",
            "description": concert.get("description"),
            "concert_id": concert.get("id"),
            # Build 323 — même format pour concerts, DJ, animations et spectacles
            "event_kind": concert["event_kind"],
            "role": concert["role"],
            "cachet": concert.get("cachet"),
            "payment_status": concert.get("payment_status"),
            "payment_method": concert.get("payment_method"),
            "invoice_url": concert.get("invoice_url"),
            "series_id": concert.get("series_id"),
            "status": concert.get("status"),
        }
        if concert["event_kind"] != "concert" and concert["event_kind"] != "dj":
            event["title"] = f"{concert.get('title') or concert['event_kind'].capitalize()} - {concert.get('venue_name', '')}"
        events.append(event)
        
        # Add to events_by_date
        if date not in events_by_date:
            events_by_date[date] = []
        events_by_date[date].append(event)
    
    # Sort events by date
    events.sort(key=lambda x: x["date"])
    
    return {
        "events": events,
        "eventsByDate": events_by_date
    }




@router.delete("/venues/me/cleanup-old-applications")
async def cleanup_old_applications(request: Request, current_user: dict = Depends(get_current_user)):
    """
    Delete all applications for planning slots with past dates (venue only)
    Returns the number of applications deleted
    """
    from datetime import datetime, timezone
    
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venues can cleanup applications")
    
    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not venue:
        raise HTTPException(status_code=404, detail="Venue profile not found")
    
    # Get today's date
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Find all planning slots from this venue with past dates
    past_slots = await db.planning_slots.find({
        "venue_id": venue["id"],
        "date": {"$lt": today}
    }, {"_id": 0, "id": 1}).to_list(1000)
    
    if not past_slots:
        return {
            "message": "Aucune candidature obsolète à supprimer",
            "deleted_count": 0,
            "past_slots_count": 0
        }
    
    # Get all slot IDs
    past_slot_ids = [slot["id"] for slot in past_slots]
    
    # Delete all applications for these past slots
    delete_result = await db.applications.delete_many({
        "planning_slot_id": {"$in": past_slot_ids}
    })
    
    deleted_count = delete_result.deleted_count
    
    return {
        "message": f"{deleted_count} candidature(s) obsolète(s) supprimée(s) avec succès",
        "deleted_count": deleted_count,
        "past_slots_count": len(past_slots)
    }
