from fastapi import APIRouter, HTTPException, Depends, Header
from datetime import datetime, timezone
from typing import List
import uuid
import logging

from models.melomane import MelomaneCreate, MelomaneUpdate, MelomaneResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/melomanes", tags=["Melomanes"])

# DB will be injected by the main server
db = None

def set_db(database):
    global db
    db = database

async def get_current_user_local(authorization: str = Header(None)):
    """Import get_current_user locally to avoid circular imports"""
    from utils import get_current_user
    return await get_current_user(request=None, authorization=authorization, db=db)

# Create melomane profile
@router.post("/", response_model=MelomaneResponse)
async def create_melomane_profile(
    data: MelomaneCreate,
    current_user: dict = Depends(get_current_user_local)
):
    user_id = current_user["id"]
    
    # Check if profile already exists
    existing = await db.melomanes.find_one({"user_id": user_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Melomane profile already exists")
    
    # Geocode city if provided
    latitude, longitude = None, None
    if data.city:
        from utils import geocode_city
        lat, lon = await geocode_city(data.city)
        latitude, longitude = lat, lon
    
    # Normalize profile_picture URL
    from utils.db import normalize_image_url
    profile_picture_url = normalize_image_url(data.profile_picture) if data.profile_picture else None
    
    melomane_doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "pseudo": data.pseudo,
        "bio": data.bio,
        "city": data.city,
        "region": data.region,
        "postal_code": data.postal_code,
        "country": data.country or "France",
        "latitude": latitude,
        "longitude": longitude,
        "favorite_styles": data.favorite_styles or [],
        "favorite_venues": [],
        "profile_picture": profile_picture_url,
        "cover_photo": None,
        "facebook": None,
        "instagram": None,
        "twitter": None,
        "notifications_enabled": data.notifications_enabled,
        "notification_radius_km": data.notification_radius_km or 50.0,
        "events_attended": 0,
        "favorite_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.melomanes.insert_one(melomane_doc)
    return MelomaneResponse(**melomane_doc)

# Get current melomane profile
@router.get("/me", response_model=MelomaneResponse)
async def get_my_melomane_profile(current_user: dict = Depends(get_current_user_local)):
    user_id = current_user["id"]
    melomane = await db.melomanes.find_one({"user_id": user_id}, {"_id": 0})
    
    if not melomane:
        raise HTTPException(status_code=404, detail="Melomane profile not found")
    
    # Convert datetime to ISO string for Pydantic
    melomane_dict = dict(melomane)
    
    # Handle legacy documents without 'id' field
    if 'id' not in melomane_dict:
        melomane_dict['id'] = str(uuid.uuid4())
        # Update the document in DB with the new id
        await db.melomanes.update_one(
            {"user_id": user_id},
            {"$set": {"id": melomane_dict['id']}}
        )
    
    if 'created_at' in melomane_dict:
        if isinstance(melomane_dict['created_at'], datetime):
            melomane_dict['created_at'] = melomane_dict['created_at'].isoformat()
        elif not isinstance(melomane_dict['created_at'], str):
            melomane_dict['created_at'] = str(melomane_dict['created_at'])
    
    # Ensure all required fields have default values
    melomane_dict.setdefault('favorite_styles', [])
    melomane_dict.setdefault('favorite_venues', [])
    melomane_dict.setdefault('notifications_enabled', True)
    melomane_dict.setdefault('notification_radius_km', 50.0)
    melomane_dict.setdefault('events_attended', 0)
    melomane_dict.setdefault('favorite_count', 0)
    from utils.age import age_info
    return MelomaneResponse(**{**melomane_dict, **await age_info(db, user_id)})

# Update melomane profile
@router.put("/me", response_model=MelomaneResponse)
async def update_melomane_profile(
    data: MelomaneUpdate,
    current_user: dict = Depends(get_current_user_local)
):
    user_id = current_user["id"]
    
    melomane = await db.melomanes.find_one({"user_id": user_id}, {"_id": 0})
    if not melomane:
        raise HTTPException(status_code=404, detail="Melomane profile not found")
    
    update_data = {k: v for k, v in data.dict().items() if v is not None}
    
    # Normalize profile_picture URL if provided
    if "profile_picture" in update_data and update_data["profile_picture"]:
        from utils.db import normalize_image_url
        update_data["profile_picture"] = normalize_image_url(update_data["profile_picture"])
    
    # Geocode city if changed
    if "city" in update_data and update_data["city"]:
        from utils import geocode_city
        lat, lon = await geocode_city(update_data["city"])
        update_data["latitude"] = lat
        update_data["longitude"] = lon
    
    if update_data:
        await db.melomanes.update_one(
            {"user_id": user_id},
            {"$set": update_data}
        )
    
    updated_melomane = await db.melomanes.find_one({"user_id": user_id}, {"_id": 0})
    
    # Convert datetime to ISO string
    updated_dict = dict(updated_melomane)
    
    # Handle legacy documents without 'id' field
    if 'id' not in updated_dict:
        updated_dict['id'] = str(uuid.uuid4())
        # Update the document in DB with the new id
        await db.melomanes.update_one(
            {"user_id": user_id},
            {"$set": {"id": updated_dict['id']}}
        )
    
    if 'created_at' in updated_dict:
        if isinstance(updated_dict['created_at'], datetime):
            updated_dict['created_at'] = updated_dict['created_at'].isoformat()
        elif not isinstance(updated_dict['created_at'], str):
            updated_dict['created_at'] = str(updated_dict['created_at'])
    
    # Ensure all required fields have default values
    updated_dict.setdefault('favorite_styles', [])
    updated_dict.setdefault('favorite_venues', [])
    updated_dict.setdefault('notifications_enabled', True)
    updated_dict.setdefault('notification_radius_km', 50.0)
    updated_dict.setdefault('events_attended', 0)
    updated_dict.setdefault('favorite_count', 0)
    
    return MelomaneResponse(**updated_dict)

# Get all melomanes (for map)
def _normalize_melomane(doc):
    """Sanitize legacy melomane records before Pydantic validation."""
    if not doc:
        return doc
    # Coerce datetime → ISO string for legacy records that stored python datetime
    for key in ("created_at", "updated_at", "last_login"):
        v = doc.get(key)
        if hasattr(v, "isoformat"):
            doc[key] = v.isoformat()
    return doc


@router.get("/", response_model=List[MelomaneResponse])
async def get_all_melomanes():
    try:
        # Fetch all melomanes with all fields
        melomanes = await db.melomanes.find(
            {},
            {"_id": 0}
        ).limit(1000).to_list(1000)
        return [MelomaneResponse(**_normalize_melomane(m)) for m in melomanes]
    except Exception as e:
        logger.error(f"Error fetching melomanes: {e}")
        raise HTTPException(status_code=500, detail="Erreur interne du serveur")

# Get melomane by ID
@router.get("/{melomane_id}", response_model=MelomaneResponse)
async def get_melomane_by_id(melomane_id: str):
    melomane = await db.melomanes.find_one({"id": melomane_id}, {"_id": 0})
    
    if not melomane:
        raise HTTPException(status_code=404, detail="Melomane not found")
    
    return MelomaneResponse(**_normalize_melomane(melomane))

# Mark participation to an event
@router.post("/events/{event_id}/participate")
async def mark_participation(
    event_id: str,
    event_type: str,  # jam, concert, karaoke, spectacle
    current_user: dict = Depends(get_current_user_local)
):
    user_id = current_user["id"]
    
    # Check if already participating
    existing = await db.event_participations.find_one({
        "event_id": event_id,
        "participant_id": user_id,
        "participant_type": "melomane"
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Already marked as participating")
    
    # Create participation
    participation_doc = {
        "id": str(uuid.uuid4()),
        "event_id": event_id,
        "event_type": event_type,
        "participant_id": user_id,
        "participant_type": "melomane",
        "active": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.event_participations.insert_one(participation_doc)
    
    # ✨ Émettre WS event vers le venue pour rafraîchissement temps réel
    try:
        from websocket import emit_to_user
        coll_map = {"jam": db.jams, "concert": db.concerts, "karaoke": db.karaoke, "spectacle": db.spectacle}
        coll = coll_map.get(event_type, db.concerts)
        evt = await coll.find_one({"id": event_id}, {"_id": 0, "venue_id": 1})
        if evt and evt.get("venue_id"):
            venue_doc = await db.venues.find_one({"id": evt["venue_id"]}, {"_id": 0, "user_id": 1})
            if venue_doc and venue_doc.get("user_id"):
                await emit_to_user(
                    venue_doc["user_id"],
                    "event_participation_changed",
                    {"event_id": event_id, "event_type": event_type, "action": "join"}
                )
    except Exception as ws_err:
        logger.debug(f"WebSocket emit failed (non-blocking): {ws_err}")
    
    # Increment events_attended counter
    await db.melomanes.update_one(
        {"user_id": user_id},
        {"$inc": {"events_attended": 1}}
    )
    
    # Check for new badges
    try:
        from utils.badge_checker import check_and_award_badges_internal
        await check_and_award_badges_internal(db, user_id)
    except Exception as e:
        logger.warning(f"Could not check badges: {e}")
    
    return {"message": "Participation marked successfully"}

# Remove participation
@router.delete("/events/{event_id}/participate")
async def remove_participation(
    event_id: str,
    current_user: dict = Depends(get_current_user_local)
):
    user_id = current_user["id"]
    
    result = await db.event_participations.delete_one({
        "event_id": event_id,
        "participant_id": user_id,
        "participant_type": "melomane"
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Participation not found")
    
    # Decrement events_attended counter
    await db.melomanes.update_one(
        {"user_id": user_id},
        {"$inc": {"events_attended": -1}}
    )
    
    # ✨ Émettre WS event vers le venue pour rafraîchissement temps réel
    try:
        from websocket import emit_to_user
        coll_map = {"jam": db.jams, "concert": db.concerts, "karaoke": db.karaoke, "spectacle": db.spectacle}
        evt = None
        evt_type = None
        for et, coll in coll_map.items():
            evt = await coll.find_one({"id": event_id}, {"_id": 0, "venue_id": 1})
            if evt:
                evt_type = et
                break
        if evt and evt.get("venue_id"):
            venue_doc = await db.venues.find_one({"id": evt["venue_id"]}, {"_id": 0, "user_id": 1})
            if venue_doc and venue_doc.get("user_id"):
                await emit_to_user(
                    venue_doc["user_id"],
                    "event_participation_changed",
                    {"event_id": event_id, "event_type": evt_type, "action": "leave"}
                )
    except Exception as ws_err:
        logger.debug(f"WebSocket emit failed (non-blocking): {ws_err}")
    
    return {"message": "Participation removed"}

# Get melomane participations
@router.get("/me/participations")
async def get_my_participations(current_user: dict = Depends(get_current_user_local)):
    user_id = current_user["id"]
    
    participations = await db.event_participations.find({
        "user_id": user_id,
        "user_role": "melomane"
    }, {"_id": 0}).to_list(1000)
    
    # Enrich with event and venue details
    enriched_participations = []
    for participation in participations:
        event_id = participation.get("event_id")
        event_type = participation.get("event_type")
        
        # Get event details based on type
        event = None
        if event_type == "jam":
            event = await db.jams.find_one({"id": event_id}, {"_id": 0})
        elif event_type == "concert":
            event = await db.concerts.find_one({"id": event_id}, {"_id": 0})
        elif event_type == "karaoke":
            event = await db.karaoke_events.find_one({"id": event_id}, {"_id": 0})
        elif event_type == "spectacle":
            event = await db.spectacle_events.find_one({"id": event_id}, {"_id": 0})
        
        if event:
            # Get venue details
            venue = await db.venues.find_one({"id": event.get("venue_id")}, {"_id": 0, "name": 1, "city": 1})
            
            # Merge all data
            enriched_participations.append({
                **participation,
                "venue_id": event.get("venue_id"),
                "venue_name": venue.get("name") if venue else "Établissement inconnu",
                "venue_city": venue.get("city") if venue else None,
                "event_date": event.get("date"),
                "event_time": event.get("start_time"),
                "event_title": event.get("title") if event_type == "concert" else None
            })
        else:
            enriched_participations.append(participation)
    
    return enriched_participations


# =============================================================================
# Build 214 — Sync mobile : Notification preferences pour MELOMANES
# Whitelist réduite (4 clés) : les mélomanes n'ont ni badges, ni candidatures, ni abo PRO.
# Le router a un prefix "/melomanes" → routes finales : /api/melomanes/me/notification-preferences.
# =============================================================================
MELOMANE_NOTIFICATION_KEYS = [
    "new_messages",       # Nouveaux messages
    "friend_requests",    # Demandes d'amis
    "upcoming_events",    # Rappels événements à venir
    "new_event_match",    # Nouveau bœuf/concert dans ma ville
]
_MELOMANE_DEFAULT_PREFS = {k: True for k in MELOMANE_NOTIFICATION_KEYS}


@router.get("/me/notification-preferences")
async def get_melomane_notification_preferences(current_user: dict = Depends(get_current_user_local)):
    """Get melomane's notification preferences (returns defaults if never saved)."""
    if current_user.get("role") != "melomane":
        raise HTTPException(status_code=403, detail="Accès réservé aux mélomanes")

    # Projection avec `id` pour éviter le piège "doc vide → falsy → 404"
    # quand le champ notification_preferences n'a jamais été initialisé.
    melomane = await db.melomanes.find_one(
        {"user_id": current_user["id"]},
        {"_id": 0, "id": 1, "notification_preferences": 1},
    )
    if melomane is None:
        raise HTTPException(status_code=404, detail="Profil mélomane introuvable")

    stored = melomane.get("notification_preferences") or {}
    prefs = {k: bool(stored.get(k, True)) for k in MELOMANE_NOTIFICATION_KEYS}
    return {"notification_preferences": prefs}


@router.put("/me/notification-preferences")
async def update_melomane_notification_preferences(
    preferences: dict,
    current_user: dict = Depends(get_current_user_local),
):
    """Replace melomane's notification preferences (whitelist stricte, PUT complet)."""
    if current_user.get("role") != "melomane":
        raise HTTPException(status_code=403, detail="Accès réservé aux mélomanes")

    notification_preferences = {}
    for key in MELOMANE_NOTIFICATION_KEYS:
        if key in (preferences or {}):
            notification_preferences[key] = bool(preferences[key])

    result = await db.melomanes.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"notification_preferences": notification_preferences}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Profil mélomane introuvable")

    logger.info(f"✅ Notification preferences updated for melomane {current_user['id']}")
    return {
        "message": "Préférences de notifications mises à jour",
        "notification_preferences": notification_preferences,
    }


# =============================================================================
# Build 215 (sync mobile) — PATCH partial /melomanes/me.
# Whitelist stricte + alias mobile → noms de champs canoniques DB.
# =============================================================================
# Alias mobile → nom canonique en DB (les 2 noms sont acceptés en input).
_MELOMANE_FIELD_ALIASES = {
    "profile_image": "profile_picture",       # mobile → DB
    "banner_image": "cover_photo",            # mobile → DB
    "cover_image": "cover_photo",             # legacy → DB
    "notification_radius": "notification_radius_km",
    "music_styles": "favorite_styles",        # mobile: styles écoutés
}
# Noms canoniques acceptés directement.
_MELOMANE_PATCH_WHITELIST = {
    # Identité
    "pseudo", "bio",
    # Localisation
    "city", "postal_code", "department", "region", "country",
    "latitude", "longitude",
    # Contact
    "phone", "phone_public",
    # Build 302 — date de naissance (une seule fois)
    "birth_date",
    # Musical
    "favorite_styles", "favorite_venues",
    # Notifications
    "notification_radius_km", "notifications_enabled",
    # Photos
    "profile_picture", "cover_photo",
    # Réseaux sociaux
    "facebook", "instagram", "twitter",
}


@router.patch("/me", response_model=MelomaneResponse)
async def patch_my_melomane_profile(payload: dict, current_user: dict = Depends(get_current_user_local)):
    """Partial update d'un profil mélomane (rôle melomane uniquement)."""
    if current_user.get("role") != "melomane":
        raise HTTPException(status_code=403, detail="Only melomane accounts can update this profile")

    melomane = await db.melomanes.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not melomane:
        raise HTTPException(status_code=404, detail="Melomane profile not found")

    # Résolution des alias : mobile envoie profile_image → on stocke sur profile_picture (etc.)
    updates = {}
    for key, value in (payload or {}).items():
        canonical = _MELOMANE_FIELD_ALIASES.get(key, key)
        if canonical in _MELOMANE_PATCH_WHITELIST:
            updates[canonical] = value
    from utils.age import apply_private_fields, age_info
    touched = await apply_private_fields(db, current_user, updates)

    if not updates and not touched:
        raise HTTPException(status_code=400, detail="No updatable field provided")

    # Normalisation URL images
    try:
        from utils.db import normalize_image_url
        for k in ("profile_picture", "cover_photo"):
            if k in updates and updates[k]:
                updates[k] = normalize_image_url(updates[k])
    except Exception:
        pass

    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    await db.melomanes.update_one({"user_id": current_user["id"]}, {"$set": updates})

    updated = await db.melomanes.find_one({"user_id": current_user["id"]}, {"_id": 0})
    updated.setdefault("favorite_styles", [])
    updated.setdefault("favorite_venues", [])
    updated.setdefault("notifications_enabled", True)
    updated.setdefault("notification_radius_km", 50.0)
    updated.setdefault("events_attended", 0)
    updated.setdefault("favorite_count", 0)
    if "created_at" in updated and hasattr(updated["created_at"], "isoformat"):
        updated["created_at"] = updated["created_at"].isoformat()

    return MelomaneResponse(**{**updated, **await age_info(db, current_user["id"])})
