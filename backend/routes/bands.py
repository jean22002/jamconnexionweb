from utils.artist_categories import normalize_artist_type, normalize_spectacle_genres
"""
Bands router - Handles bands directory and join requests
"""
from fastapi import APIRouter, HTTPException, Depends, Header, Response
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from math import radians, sin, cos, sqrt, atan2
import jwt
import os
import logging
import secrets  # Use secrets instead of random for secure tokens
import string
from models.band_invite import (
    BandInviteCodeResponse, 
    JoinBandRequest, 
    JoinBandResponse, 
    InviteCodeMember
)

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


# ============= HELPER FUNCTIONS =============

async def is_band_member(band_id: str, user_id: str) -> bool:
    """Vérifie si un utilisateur est membre d'un groupe.

    Cherche d'abord dans `musicians.bands[]` (embedded), puis dans la collection `db.bands`
    (notamment pour les profils Solo migrés où le leader est seul membre).
    """
    # Build 327s — membre ayant rejoint par code : le groupe est copié dans SON profil
    if await db.musicians.find_one({"user_id": user_id, "$or": [{"bands.band_id": band_id}, {"bands.id": band_id}]}, {"_id": 1}):
        return True

    # 1) Embedded check (legacy)
    musician = await db.musicians.find_one(
        {"bands.band_id": band_id},
        {"_id": 0, "user_id": 1, "bands": 1}
    )

    if musician:
        band = next((b for b in musician.get("bands", []) if b.get("band_id") == band_id), None)
        if band:
            if musician["user_id"] == user_id:
                return True
            members = band.get("members", [])
            if any(m.get("user_id") == user_id for m in members):
                return True

    # 2) db.bands fallback (collection bands, incluant les Solo migrés)
    band_doc = await db.bands.find_one({"id": band_id}, {"_id": 0})
    if band_doc:
        # Leader ?
        leader_id = band_doc.get("leader_id")
        if leader_id:
            leader_musician = await db.musicians.find_one({"id": leader_id}, {"_id": 0, "user_id": 1})
            if leader_musician and leader_musician.get("user_id") == user_id:
                return True
        # Membres ?
        for m in (band_doc.get("members") or []):
            if m.get("user_id") == user_id:
                return True
            mid = m.get("id") or m.get("musician_id")
            if mid:
                mmusician = await db.musicians.find_one({"id": mid}, {"_id": 0, "user_id": 1})
                if mmusician and mmusician.get("user_id") == user_id:
                    return True

    return False


# ============= BANDS DIRECTORY =============

@router.get("/bands/{band_id}/events")
async def get_band_events(
    band_id: str,
    response: Response,
    month: Optional[int] = None,
    year: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    """Récupère les événements (concerts) d'un groupe pour ses membres"""

    # Pas de cache CDN — la liste évolue dès qu'un venue accepte une candidature
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["CDN-Cache-Control"] = "no-cache"
    response.headers["Pragma"] = "no-cache"

    # Vérifier que l'utilisateur est membre du groupe
    if not await is_band_member(band_id, current_user["id"]):
        raise HTTPException(
            status_code=403, 
            detail="Vous n'êtes pas membre de ce groupe"
        )
    
    # Construire le filtre de date si spécifié
    date_filter = {}
    if month and year:
        # Format: "2026-04-15"
        start_date = f"{year:04d}-{month:02d}-01"
        # Dernier jour du mois
        if month == 12:
            end_date = f"{year+1:04d}-01-01"
        else:
            end_date = f"{year:04d}-{month+1:02d}-01"
        
        date_filter = {
            "date": {
                "$gte": start_date,
                "$lt": end_date
            }
        }
    
    # Récupérer les concerts du groupe
    concerts = await db.concerts.find(
        {
            "$or": [{"band_id": band_id}, {"band_ids": band_id}, {"bands.id": band_id}, {"bands.band_id": band_id}],
            "status": {"$ne": "cancelled"},
            **date_filter
        },
        {"_id": 0}
    ).to_list(1000)
    
    # Enrichir avec les infos de l'établissement
    for concert in concerts:
        venue = await db.venues.find_one(
            {"id": concert.get("venue_id")},
            {"_id": 0, "name": 1, "city": 1}
        )
        if venue:
            concert["venue_name"] = venue.get("name", "Établissement")
            concert["venue_city"] = venue.get("city", "")
        concert.setdefault("source", "jam_connexion")
        concert["band_confirmation"] = (concert.pop("band_confirmations", None) or {}).get(band_id)  # Build 327x

    # Build 255 — événements manuels (ajoutés par l'admin, hors Jam Connexion)
    manual = await db.band_events.find({"band_id": band_id, **date_filter}, {"_id": 0}).to_list(1000)
    return concerts + [manual_event_out(e) for e in manual]


@router.get("/bands/{band_id}/calendar.ics")
async def get_band_calendar(
    band_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Export du calendrier du groupe au format iCalendar (.ics)"""
    from fastapi.responses import Response
    
    # Vérifier que l'utilisateur est membre du groupe
    if not await is_band_member(band_id, current_user["id"]):
        raise HTTPException(
            status_code=403, 
            detail="Vous n'êtes pas membre de ce groupe"
        )
    
    # Récupérer le nom du groupe
    musician = await db.musicians.find_one(
        {"bands.band_id": band_id},
        {"_id": 0, "bands": 1}
    )
    band = next((b for b in musician.get("bands", []) if b.get("band_id") == band_id), None)
    band_name = band.get("name", "Groupe") if band else "Groupe"
    
    # Récupérer tous les concerts futurs
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    concerts = await db.concerts.find(
        {
            "band_id": band_id,
            "date": {"$gte": today}
        },
        {"_id": 0}
    ).sort("date", 1).to_list(1000)
    
    # Construire le fichier .ics
    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Jam Connexion//Band Calendar//FR",
        f"X-WR-CALNAME:{band_name} - Planning",
        "X-WR-TIMEZONE:Europe/Paris",
        "CALSCALE:GREGORIAN"
    ]
    
    for concert in concerts:
        # Récupérer les infos de l'établissement
        venue = await db.venues.find_one(
            {"id": concert.get("venue_id")},
            {"_id": 0, "name": 1, "city": 1, "address": 1}
        )
        venue_name = venue.get("name", "Établissement") if venue else "Établissement"
        venue_city = venue.get("city", "") if venue else ""
        venue_address = venue.get("address", "") if venue else ""
        
        # Format date pour iCal (YYYYMMDD)
        event_date = concert["date"].replace("-", "")
        event_uid = f"{concert.get('id', uuid.uuid4())}@jamconnexion.com"
        
        ics_lines.extend([
            "BEGIN:VEVENT",
            f"UID:{event_uid}",
            f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
            f"DTSTART;VALUE=DATE:{event_date}",
            f"SUMMARY:Concert {band_name} @ {venue_name}",
            f"LOCATION:{venue_address}, {venue_city}",
            f"DESCRIPTION:Concert de {band_name} à {venue_name}",
            "STATUS:CONFIRMED",
            "END:VEVENT"
        ])
    
    ics_lines.append("END:VCALENDAR")
    
    ics_content = "\r\n".join(ics_lines)
    
    return Response(
        content=ics_content,
        media_type="text/calendar",
        headers={
            "Content-Disposition": f'attachment; filename="{band_name.replace(" ", "_")}_planning.ics"'
        }
    )


@router.get("/bands")
async def get_bands_directory(
    response: Response,
    department: Optional[str] = None, 
    city: Optional[str] = None,
    music_style: Optional[str] = None,
    band_type: Optional[str] = None,
    repertoire_type: Optional[str] = None,
    looking_for_members: Optional[bool] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    radius: Optional[float] = None
):
    """Get public bands directory with optional filters or geolocation"""
    # Empêche Cloudflare/proxies de servir un cache obsolète (sinon délai 5min après création)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["CDN-Cache-Control"] = "no-cache"
    response.headers["Pragma"] = "no-cache"
    # Get all musicians with bands
    musicians = await db.musicians.find(await __import__("utils.visibility", fromlist=["x"]).public_musicians_filter(db), {"_id": 0}).to_list(2000)
    
    from routes.performance_proposals import shared_band_keys  # Build 325
    _shared = await shared_band_keys()
    # Build 327w — une seule carte par groupe : la copie de l'administrateur, pas celles des membres entrés par code
    from utils.band_copies import joined_members, is_member_copy, band_key
    _joined = await joined_members(db)
    _seen = set()
    # Extract all bands from all musicians
    all_bands = []
    for musician in musicians:
        # Check new format (multiple bands)
        if musician.get("bands"):
            for band in musician["bands"]:
                _key = band_key(band)
                if is_member_copy(band, musician, _joined) or (_key and _key in _seen):
                    continue
                if band.get("is_public", True):  # Only public bands
                    if _key:
                        _seen.add(_key)
                    # Apply text filters (only if not using geolocation)
                    if not (latitude and longitude and radius):
                        if department and band.get("department") != department:
                            continue
                        if city and band.get("city", "").lower() != city.lower():
                            continue
                    
                    if music_style and music_style not in band.get("music_styles", []):
                        continue
                    if band_type and band.get("band_type") != band_type:
                        continue
                    if repertoire_type and band.get("repertoire_type") != repertoire_type:
                        continue
                    if looking_for_members is not None and band.get("looking_for_members", False) != looking_for_members:
                        continue
                    
                    band_data = {
                        "id": f"{musician['id']}-{band.get('name', '')}",
                        "availability_shared": bool({band.get("id"), band.get("band_id")} & _shared),
                        "musician_id": musician["id"],
                        "musician_user_id": musician["user_id"],
                        "musician_name": musician.get("pseudo", ""),
                        "name": band.get("name"),
                        "photo": band.get("photo"),
                        "description": band.get("description"),
                        "members_count": max(int(band.get("members_count") or 0), 1 + len(_joined.get(_key, ()))) if _key else band.get("members_count"),
                        "music_styles": band.get("music_styles", []),
                        "band_type": band.get("band_type"),
                        "repertoire_type": band.get("repertoire_type"),
                        "show_duration": band.get("show_duration"),
                        # Build 326k — localisation du projet, sinon celle du musicien (ex. DJ solo sans ville de projet)
                        "city": band.get("city") or musician.get("city"),
                        "postal_code": band.get("postal_code") or (None if band.get("city") else musician.get("postal_code")),
                        "department": band.get("department") or (None if band.get("city") else musician.get("department")),
                        "department_name": band.get("department_name"),
                        "region": band.get("region") or (None if band.get("city") else musician.get("region")),
                        "facebook": band.get("facebook"),
                        "instagram": band.get("instagram"),
                        "youtube": band.get("youtube"),
                        "website": band.get("website"),
                        "bandcamp": band.get("bandcamp"),
                        "looking_for_concerts": band.get("looking_for_concerts", True),
                        "looking_for_members": band.get("looking_for_members", False),
                        "looking_for_profiles": band.get("looking_for_profiles", []),
                        "has_sound_engineer": band.get("has_sound_engineer", False),
                        "admin_id": band.get("admin_id"),
                        "is_association": band.get("is_association", False),
                        "association_name": band.get("association_name"),
                        "has_label": band.get("has_label", False),
                        "label_name": band.get("label_name"),
                        "label_city": band.get("label_city"),
                        # Build 326g — types d'artistes (onglet « Groupes & artistes »)
                        "country": band.get("country") or musician.get("country"),
                        "artist_type": band.get("artist_type"),
                        "spectacle_genres": band.get("spectacle_genres", []),
                        "jam_host": bool(band.get("jam_host")),
                        "karaoke_host": bool(band.get("karaoke_host")),
                        "spectacle_host": bool(band.get("spectacle_host")),
                    }
                    
                    # Calculate distance if geolocation mode
                    if latitude and longitude and radius:
                        # Try to get band location first, fallback to musician location
                        band_lat = band.get("latitude") or musician.get("latitude")
                        band_lon = band.get("longitude") or musician.get("longitude")
                        
                        if band_lat and band_lon:
                            lat1, lon1 = radians(latitude), radians(longitude)
                            lat2, lon2 = radians(band_lat), radians(band_lon)
                            
                            dlat = lat2 - lat1
                            dlon = lon2 - lon1
                            
                            a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
                            c = 2 * atan2(sqrt(a), sqrt(1-a))
                            distance_km = 6371 * c
                            
                            if distance_km <= radius:
                                band_data["distance_km"] = round(distance_km, 1)
                                all_bands.append(band_data)
                        else:
                            # Skip bands without any location in geolocation mode
                            continue
                    else:
                        all_bands.append(band_data)
    
    # Sort by distance if in geolocation mode
    if latitude and longitude and radius:
        all_bands.sort(key=lambda x: x.get("distance_km", 999))
    
    return all_bands


@router.get("/bands/departments")
async def get_available_departments():
    """Get list of departments where bands are available"""
    musicians = await db.musicians.find(await __import__("utils.visibility", fromlist=["x"]).public_musicians_filter(db), {"_id": 0, "bands": 1, "department": 1}).to_list(2000)
    
    departments = set()
    for musician in musicians:
        if musician.get("bands"):
            for band in musician["bands"]:
                dept = band.get("department")
                if dept:
                    departments.add(dept)
        # Fallback to musician's department
        elif musician.get("department"):
            departments.add(musician["department"])
    
    return {"departments": sorted(list(departments))}


# ============= BAND INVITE CODES =============

def generate_invite_code() -> str:
    """Génère un code d'invitation unique de 6 caractères (cryptographiquement sécurisé)"""
    characters = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(characters) for _ in range(6))


@router.post("/bands/{band_id}/invite-code", response_model=BandInviteCodeResponse)
async def create_band_invite_code(
    band_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Génère un code d'invitation pour rejoindre un groupe.
    Seul l'admin du groupe peut générer un code.
    Le code est valable 7 jours.
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can create band invite codes")
    
    # Vérifier que le groupe existe
    band = await db.bands.find_one({"id": band_id}, {"_id": 0})
    if not band:
        raise HTTPException(status_code=404, detail="Band not found")
    
    # Vérifier que l'utilisateur est l'admin du groupe
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Vérifier si le musicien est le leader ou admin du groupe
    is_admin = False
    for musician_band in musician.get("bands", []):
        if musician_band.get("band_id") == band_id or musician_band.get("id") == band_id:
            if musician_band.get("admin_id") == current_user["id"]:
                is_admin = True
                break
    
    # Vérifier aussi dans la collection bands
    if not is_admin and band.get("leader_id") == musician.get("id"):
        is_admin = True
    
    if not is_admin:
        raise HTTPException(status_code=403, detail="Only band admin can create invite codes")
    
    # Désactiver les anciens codes actifs
    await db.band_invite_codes.update_many(
        {"band_id": band_id, "is_active": True},
        {"$set": {"is_active": False}}
    )
    
    # Générer un nouveau code unique
    code = generate_invite_code()
    while await db.band_invite_codes.find_one({"code": code, "is_active": True}):
        code = generate_invite_code()
    
    # Créer le code d'invitation
    invite_code = {
        "id": str(uuid.uuid4()),
        "band_id": band_id,
        "code": code,
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc),
        "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
        "is_active": True,
        "used_by": []
    }
    
    await db.band_invite_codes.insert_one(invite_code)
    
    return BandInviteCodeResponse(
        code=code,
        band_id=band_id,
        band_name=band.get("name", ""),
        expires_at=invite_code["expires_at"],
        members_joined=0
    )


@router.get("/bands/{band_id}/invite-code", response_model=BandInviteCodeResponse)
async def get_band_invite_code(
    band_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Récupère le code d'invitation actif pour un groupe.
    Seul l'admin du groupe peut voir le code.
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access band invite codes")
    
    # Vérifier que le groupe existe
    band = await db.bands.find_one({"id": band_id}, {"_id": 0})
    if not band:
        raise HTTPException(status_code=404, detail="Band not found")
    
    # Vérifier que l'utilisateur est l'admin du groupe
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Vérifier les permissions
    is_admin = False
    for musician_band in musician.get("bands", []):
        if musician_band.get("band_id") == band_id or musician_band.get("id") == band_id:
            if musician_band.get("admin_id") == current_user["id"]:
                is_admin = True
                break
    
    if not is_admin and band.get("leader_id") == musician.get("id"):
        is_admin = True
    
    if not is_admin:
        raise HTTPException(status_code=403, detail="Only band admin can view invite codes")
    
    # Chercher le code actif
    invite_code = await db.band_invite_codes.find_one(
        {"band_id": band_id, "is_active": True},
        {"_id": 0}
    )
    
    if not invite_code:
        raise HTTPException(status_code=404, detail="No active invite code found")
    
    # Vérifier si le code est expiré
    expires_at = invite_code["expires_at"]
    if not expires_at.tzinfo:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        await db.band_invite_codes.update_one(
            {"id": invite_code["id"]},
            {"$set": {"is_active": False}}
        )
        raise HTTPException(status_code=404, detail="Invite code has expired")
    
    return BandInviteCodeResponse(
        code=invite_code["code"],
        band_id=band_id,
        band_name=band.get("name", ""),
        expires_at=invite_code["expires_at"],
        members_joined=len(invite_code.get("used_by", []))
    )


async def _band_leader_user_id(band):
    leader = await db.musicians.find_one({"id": band.get("leader_id")}, {"_id": 0, "user_id": 1}) if band.get("leader_id") else None
    return (leader or {}).get("user_id")


@router.post("/bands/join", response_model=JoinBandResponse)
async def join_band_with_code(
    request: JoinBandRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Permet à un musicien de rejoindre un groupe via un code d'invitation.
    Le musicien est automatiquement ajouté au groupe.
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can join bands")
    
    # Chercher le code d'invitation
    invite_code = await db.band_invite_codes.find_one(
        {"code": request.code.upper(), "is_active": True},
        {"_id": 0}
    )
    
    band = None
    if not invite_code:
        # Build 293 — code permanent affiché sur la carte projet (identique à l'app mobile)
        code = request.code.upper()
        band = await db.bands.find_one({"invite_code": code}, {"_id": 0})
        if not band:
            owner = await db.musicians.find_one({"bands.invite_code": code}, {"_id": 0, "bands": 1})
            band = next((b for b in (owner or {}).get("bands", []) if b.get("invite_code") == code), None)
        if not band:
            raise HTTPException(status_code=404, detail="Code invalide : vérifiez-le auprès de l'administrateur du groupe")
        invite_code = {"id": None, "band_id": band.get("id") or band.get("band_id")}
    else:
        expires_at = invite_code["expires_at"]
        if not expires_at.tzinfo:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            await db.band_invite_codes.update_one(
                {"id": invite_code["id"]},
                {"$set": {"is_active": False}}
            )
            raise HTTPException(status_code=400, detail="This invite code has expired")
        band = await db.bands.find_one({"id": invite_code["band_id"]}, {"_id": 0})
        if not band:
            raise HTTPException(status_code=404, detail="Band not found")
    
    # Récupérer le profil du musicien
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Vérifier si le musicien est déjà dans le groupe
    is_already_member = False
    for musician_band in musician.get("bands", []):
        if musician_band.get("band_id") == invite_code["band_id"] or musician_band.get("id") == invite_code["band_id"]:
            is_already_member = True
            break
    
    if is_already_member:
        raise HTTPException(status_code=400, detail="You are already a member of this band")
    
    # Ajouter le musicien au groupe dans la collection musicians
    band_data = {
        "id": invite_code["band_id"],
        "band_id": invite_code["band_id"],
        "name": band.get("name", ""),
        "photo": band.get("photo"),
        "description": band.get("description"),
        "members_count": band.get("members_count"),
        "music_styles": band.get("music_styles", []),
        "facebook": band.get("facebook"),
        "instagram": band.get("instagram"),
        "youtube": band.get("youtube"),
        "website": band.get("website"),
        "bandcamp": band.get("bandcamp"),
        "looking_for_concerts": band.get("looking_for_concerts", True),
        "looking_for_members": band.get("looking_for_members", False),
        "looking_for_profiles": band.get("looking_for_profiles", []),
        "is_public": band.get("is_public", True),
        "band_type": band.get("band_type"),
        "repertoire_type": band.get("repertoire_type"),
        "show_duration": band.get("show_duration"),
        "admin_id": band.get("admin_id") or await _band_leader_user_id(band),
        "has_sound_engineer": band.get("has_sound_engineer", False),
        "is_association": band.get("is_association", False),
        "association_name": band.get("association_name"),
        "has_label": band.get("has_label", False),
        "label_name": band.get("label_name"),
        "label_city": band.get("label_city"),
        "city": band.get("city"),
        "postal_code": band.get("postal_code"),
        "department": band.get("department"),
        "department_name": band.get("department_name"),
        "region": band.get("region"),
        "payment_methods": band.get("payment_methods", [])
    }
    
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$push": {"bands": band_data}}
    )
    
    if invite_code["id"]:
        await db.band_invite_codes.update_one(
            {"id": invite_code["id"]},
            {"$addToSet": {"used_by": current_user["id"]}}
        )
    
    return JoinBandResponse(
        success=True,
        message=f"You have successfully joined {band.get('name', 'the band')}!",
        band_id=invite_code["band_id"],
        band_name=band.get("name", "")
    )


@router.get("/bands/{band_id}/invite-code/members", response_model=List[InviteCodeMember])
async def get_invite_code_members(
    band_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Récupère la liste des membres ayant rejoint le groupe via code d'invitation.
    Seul l'admin du groupe peut voir cette liste.
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access this")
    
    # Vérifier que le groupe existe
    band = await db.bands.find_one({"id": band_id}, {"_id": 0})
    if not band:
        raise HTTPException(status_code=404, detail="Band not found")
    
    # Vérifier que l'utilisateur est l'admin du groupe
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Vérifier les permissions
    is_admin = False
    for musician_band in musician.get("bands", []):
        if musician_band.get("band_id") == band_id or musician_band.get("id") == band_id:
            if musician_band.get("admin_id") == current_user["id"]:
                is_admin = True
                break
    
    if not is_admin and band.get("leader_id") == musician.get("id"):
        is_admin = True
    
    if not is_admin:
        raise HTTPException(status_code=403, detail="Only band admin can view this information")
    
    # Récupérer tous les codes du groupe
    invite_codes = await db.band_invite_codes.find(
        {"band_id": band_id},
        {"_id": 0}
    ).to_list(100)
    
    # Collecter tous les user_id qui ont utilisé un code
    all_user_ids = set()
    for code in invite_codes:
        all_user_ids.update(code.get("used_by", []))
    
    if not all_user_ids:
        return []
    
    # Récupérer les profils des musiciens
    members = []
    for user_id in all_user_ids:
        member_musician = await db.musicians.find_one({"user_id": user_id}, {"_id": 0})
        if member_musician:
            # Trouver quand le membre a rejoint
            joined_at = None
            for code in invite_codes:
                if user_id in code.get("used_by", []):
                    joined_at = code.get("created_at")
                    break
            
            members.append(InviteCodeMember(
                user_id=user_id,
                pseudo=member_musician.get("pseudo", "Unknown"),
                profile_image=member_musician.get("profile_image"),
                joined_at=joined_at or datetime.now(timezone.utc)
            ))
    
    return members



# ============= BAND CRUD ENDPOINTS (mobile + web) =============

def _parse_band_id(band_id: str):
    """
    Parse a composite band_id of the form '{musician_uuid}-{band_name}'.
    UUID is 36 chars (8-4-4-4-12), followed by '-' then the band name (which may contain dashes).
    Returns (musician_id, band_name).
    """
    if not band_id or len(band_id) < 38 or band_id[36] != "-":
        return None, None
    return band_id[:36], band_id[37:]


async def _resolve_band(band_id: str):
    """
    Resolve a band_id to (musician_doc, band_dict).

    Build 152.17 — accepte deux formats d'ID pour rétro-compat mobile :
      1) Composite `{musician_uuid}-{band_name}` (format legacy web)
      2) ID direct du band (`band.id`) stocké dans `musicians.bands[].id`
         (format legacy mobile : `band_<timestamp>_<hex>` ou UUID pur)

    Returns (musician_doc, band_dict) or (None, None) si introuvable.
    """
    # Format 1 : composite {uuid}-{name}
    musician_id, band_name = _parse_band_id(band_id)
    if musician_id:
        musician = await db.musicians.find_one({"id": musician_id}, {"_id": 0})
        if musician:
            # Build 323d — nom comparé sans espaces de début / fin
            band = next((b for b in musician.get("bands", []) if (b.get("name") or "").strip() == band_name.strip()), None)
            if band:
                return musician, band

    # Format 2 : id direct — chercher via db.musicians dont bands.id matche
    # Build 320k — le créateur d'abord : les membres ont aussi une copie avec le même id
    doc = await db.bands.find_one({"id": band_id}, {"_id": 0, "leader_id": 1})
    musician = None
    if doc and doc.get("leader_id"):
        musician = await db.musicians.find_one({"id": doc["leader_id"], "bands.id": band_id}, {"_id": 0})
    if not musician:
        musician = await db.musicians.find_one({"bands.id": band_id}, {"_id": 0})
    # Build 322a — accepte aussi l'id du groupe (bands[].band_id = db.bands.id)
    if not musician and doc and doc.get("leader_id"):
        musician = await db.musicians.find_one({"id": doc["leader_id"], "bands.band_id": band_id}, {"_id": 0})
    if not musician:
        musician = await db.musicians.find_one({"bands.band_id": band_id}, {"_id": 0})
    if musician:
        band = next((b for b in musician.get("bands", []) if b.get("id") == band_id), None) \
            or next((b for b in musician.get("bands", []) if b.get("band_id") == band_id), None)
        if band:
            return musician, band

    return None, None


def _build_band_payload(data: dict) -> dict:
    """Whitelist of fields a user can set on a band, with defaults."""
    return {
        "name": data.get("name", "").strip(),
        "photo": data.get("photo", ""),
        "description": data.get("description", ""),
        "members_count": data.get("members_count", 1),
        "music_styles": data.get("music_styles", []),
        "band_type": data.get("band_type", ""),
        "repertoire_type": data.get("repertoire_type", ""),
        "show_duration": data.get("show_duration", ""),
        "city": data.get("city", ""),
        "postal_code": data.get("postal_code", ""),
        "department": data.get("department", ""),
        "department_name": data.get("department_name", ""),
        "region": data.get("region", ""),
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "facebook": data.get("facebook", ""),
        "instagram": data.get("instagram", ""),
        "youtube": data.get("youtube", ""),
        "website": data.get("website", ""),
        "bandcamp": data.get("bandcamp", ""),
        "looking_for_concerts": data.get("looking_for_concerts", True),
        "looking_for_members": data.get("looking_for_members", False),
        "looking_for_profiles": data.get("looking_for_profiles", []),
        "has_sound_engineer": data.get("has_sound_engineer", False),
        "is_association": data.get("is_association", False),
        "association_name": data.get("association_name"),
        "has_label": data.get("has_label", False),
        "label_name": data.get("label_name"),
        "label_city": data.get("label_city"),
        "payment_methods": data.get("payment_methods", []),
        "equipment": data.get("equipment", []),
        "is_public": data.get("is_public", True),
        # Build 307 — projet Solo : type d'artiste + genres de spectacle
        "artist_type": normalize_artist_type(data.get("artist_type")),
        "spectacle_genres": normalize_spectacle_genres(data.get("spectacle_genres")),
        # Build 322a — options du projet Solo
        "jam_host": bool(data.get("jam_host", False)),
        "karaoke_host": bool(data.get("karaoke_host", False)),
        "spectacle_host": bool(data.get("spectacle_host", False)),
    }


def _serialize_band(musician: dict, band: dict) -> dict:
    """Build the public band representation expected by the clients."""
    band_id = f"{musician['id']}-{band.get('name', '')}"
    return {
        "id": band_id,
        "musician_id": musician["id"],
        "musician_user_id": musician["user_id"],
        "musician_name": musician.get("pseudo", ""),
        "name": band.get("name"),
        "photo": band.get("photo"),
        "description": band.get("description"),
        "members_count": band.get("members_count"),
        "music_styles": band.get("music_styles", []),
        "band_type": band.get("band_type"),
        "repertoire_type": band.get("repertoire_type"),
        "show_duration": band.get("show_duration"),
        "city": band.get("city"),
        "postal_code": band.get("postal_code"),
        "department": band.get("department"),
        "department_name": band.get("department_name"),
        "region": band.get("region"),
        "latitude": band.get("latitude"),
        "longitude": band.get("longitude"),
        "facebook": band.get("facebook"),
        "instagram": band.get("instagram"),
        "youtube": band.get("youtube"),
        "website": band.get("website"),
        "bandcamp": band.get("bandcamp"),
        "looking_for_concerts": band.get("looking_for_concerts", True),
        "looking_for_members": band.get("looking_for_members", False),
        "looking_for_profiles": band.get("looking_for_profiles", []),
        "has_sound_engineer": band.get("has_sound_engineer", False),
        "admin_id": band.get("admin_id"),
        "invite_code": band.get("invite_code"),
        "is_association": band.get("is_association", False),
        "association_name": band.get("association_name"),
        "has_label": band.get("has_label", False),
        "label_name": band.get("label_name"),
        "label_city": band.get("label_city"),
        "payment_methods": band.get("payment_methods", []),
        "equipment": band.get("equipment", []),
        "is_public": band.get("is_public", True),
        # Build 322a — identifiants directs + projet Solo (type d'artiste, animateur / artiste)
        "band_id": band.get("band_id") or band.get("id"),
        "inline_id": band.get("id"),
        "artist_type": band.get("artist_type"),
        "spectacle_genres": band.get("spectacle_genres", []),
        "jam_host": bool(band.get("jam_host")),
        "karaoke_host": bool(band.get("karaoke_host")),
        "spectacle_host": bool(band.get("spectacle_host")),
    }


@router.post("/bands", status_code=201)
async def create_band(payload: dict, current_user: dict = Depends(get_current_user)):
    """Create a new band for the currently logged-in musician."""
    if current_user.get("role") != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can create bands")

    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")

    band_payload = _build_band_payload(payload)
    if not band_payload["name"]:
        raise HTTPException(status_code=400, detail="Band name is required")
    # Build 326l — localisation obligatoire à la création (ville choisie dans la liste : département renseigné)
    if not str(band_payload.get("city") or "").strip() or not str(band_payload.get("department") or "").strip():
        raise HTTPException(status_code=422, detail="Choisissez la ville du projet dans la liste proposée")

    # Prevent duplicate band name for the same musician
    for existing in musician.get("bands", []):
        if existing.get("name", "").strip().lower() == band_payload["name"].lower():
            raise HTTPException(status_code=400, detail="You already have a band with this name")

    band_payload["id"] = f"band_{uuid.uuid4().hex[:16]}"
    band_payload["admin_id"] = current_user["id"]
    band_payload["invite_code"] = musician["id"][:8].upper()
    band_payload["created_at"] = datetime.now(timezone.utc).isoformat()

    # Build 320 — atomique : un double clic ne peut pas ajouter deux fois le même nom
    import re as _re
    same_name = {"$regex": f"^\\s*{_re.escape(' '.join(band_payload['name'].split()))}\\s*$", "$options": "i"}
    res = await db.musicians.update_one(
        {"user_id": current_user["id"], "bands": {"$not": {"$elemMatch": {"name": same_name}}}},
        {"$push": {"bands": band_payload}}
    )
    if res.modified_count == 0:
        raise HTTPException(status_code=400, detail="You already have a band with this name")

    return _serialize_band(musician, band_payload)


@router.post("/musicians/me/ensure-solo-band")
async def ensure_solo_band(current_user: dict = Depends(get_current_user)):
    """Crée (si absent) le Solo band du musicien connecté dans `db.bands`.

    Idempotent : retourne le Solo band existant si déjà présent.
    Utile pour garantir que toute candidature solo génère un concert visible dans
    `GET /api/bands/{band_id}/events` après acceptation.
    """
    if current_user.get("role") != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can create a Solo band")

    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")

    # 1) Si un Solo band existe déjà dans db.bands → on le retourne
    existing = await db.bands.find_one(
        {"leader_id": musician["id"], "band_type": "Solo"},
        {"_id": 0}
    )
    if existing:
        return {"band": existing, "created": False}

    # 2) Sinon, on en crée un
    pseudo = musician.get("pseudo") or current_user.get("name") or "Solo"
    band_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    solo_band = {
        "id": band_id,
        "name": f"{pseudo} (Solo)",
        "leader_id": musician["id"],
        "leader_name": pseudo,
        "admin_id": current_user["id"],
        "band_type": "Solo",
        "description": f"Profil solo de {pseudo}",
        "music_styles": musician.get("music_styles", []),
        "city": musician.get("city", ""),
        "members_count": 1,
        "members": [{
            "id": musician["id"],
            "user_id": current_user["id"],
            "name": pseudo,
            "role": "leader"
        }],
        "is_public": False,  # Solo n'apparaît pas dans le directory groupes
        "created_at": now
    }
    await db.bands.insert_one(solo_band)
    # Re-fetch sans _id (insert_one mute le dict)
    solo_band.pop("_id", None)
    logger.info(f"Solo band auto-created for musician {musician['id']} (band_id={band_id})")
    return {"band": solo_band, "created": True}




@router.get("/musicians/bands/{band_id}")
async def get_band_by_id(band_id: str):
    """Retrieve a single band by composite id '{musician_id}-{band_name}' OR inline `band.id`."""
    musician, band = await _resolve_band(band_id)
    if not musician or not band:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")

    out = _serialize_band(musician, band)
    out.pop("invite_code", None)  # Build 322a — fiche publique : le code d'invitation reste privé
    return out


@router.put("/musicians/bands/{band_id}")
async def update_band(band_id: str, payload: dict, current_user: dict = Depends(get_current_user)):
    """Update a band. Only the band admin can update."""
    musician, band = await _resolve_band(band_id)
    if not musician or not band:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")

    musician_id = musician["id"]
    band_name = band.get("name")

    from utils.band_admin import is_band_admin
    if musician.get("user_id") != current_user["id"] or not await is_band_admin(db, musician, band, current_user["id"]):
        raise HTTPException(status_code=403, detail="Seul l'administrateur du groupe peut le modifier")

    # Partial merge: only update fields present in payload, keep the rest.
    allowed = _build_band_payload(payload)
    update_fields = {k: v for k, v in allowed.items() if k in payload}

    # Handle band rename: name change requires new array entry placement
    new_name = update_fields.get("name", band_name)

    set_ops = {f"bands.$.{k}": v for k, v in update_fields.items()}
    if set_ops:
        await db.musicians.update_one(
            {"id": musician_id, "bands.name": band_name},
            {"$set": set_ops}
        )

    # Re-fetch the updated musician/band
    musician = await db.musicians.find_one({"id": musician_id}, {"_id": 0})
    band = next((b for b in musician.get("bands", []) if b.get("name") == new_name), None)
    if not band:
        raise HTTPException(status_code=500, detail="Update failed")
    if "name" in update_fields:
        from utils.band_names import sync_band_name
        await sync_band_name(db, band.get("id") or band.get("band_id") or band_id, new_name)
    from utils.band_admin import sync_band_to_members
    await sync_band_to_members(db, musician, band)

    return _serialize_band(musician, band)


@router.delete("/musicians/bands/{band_id}")
async def delete_band(band_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a band. Only the band admin can delete."""
    musician, band = await _resolve_band(band_id)
    if not musician or not band:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")

    musician_id = musician["id"]
    band_name = band.get("name")

    from utils.band_admin import is_band_admin
    if musician.get("user_id") != current_user["id"] or not await is_band_admin(db, musician, band, current_user["id"]):
        raise HTTPException(status_code=403, detail="Seul l'administrateur du groupe peut le supprimer")

    await db.musicians.update_one(
        {"id": musician_id},
        {"$pull": {"bands": {"name": band_name}}}
    )

    return {"message": "Groupe supprimé", "id": band_id}



@router.delete("/musicians/bands/{band_id}/leave")
async def leave_band(band_id: str, current_user: dict = Depends(get_current_user)):
    """Leave a band as a non-admin member.

    Removes the band entry from the current user's `db.musicians.bands[]` array.
    The admin cannot leave their own band — they must DELETE /musicians/bands/{band_id}
    instead. Accepts composite id '{musician_creator_id}-{band_name}' OR inline `band.id`.
    """
    creator, band = await _resolve_band(band_id)
    if not creator or not band:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")

    musician_id = creator["id"]
    band_name = band.get("name")

    # Find the current user's own musician profile
    me = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not me:
        raise HTTPException(status_code=404, detail="Profil musicien introuvable")

    # Find the band entry in the user's own bands list (matching by name)
    my_band = next((b for b in me.get("bands", []) if b.get("name") == band_name), None)
    if not my_band:
        raise HTTPException(status_code=404, detail="Vous n'êtes pas membre de ce groupe")

    # Refuse if the user IS the admin — they must use DELETE instead
    if my_band.get("admin_id") == current_user["id"]:
        raise HTTPException(
            status_code=403,
            detail="L'administrateur ne peut pas quitter son groupe. Utilisez la suppression à la place.",
        )

    # Remove the band from the user's array
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$pull": {"bands": {"name": band_name}}},
    )

    # Best-effort cleanup: decrement members_count on the creator's copy and remove
    # the user from band_invite_codes.used_by so they can re-join with a fresh code
    try:
        await db.musicians.update_one(
            {"id": musician_id, "bands.name": band_name},
            {"$inc": {"bands.$.members_count": -1}},
        )
        await db.band_invite_codes.update_many(
            {"band_id": band_id},
            {"$pull": {"used_by": current_user["id"]}},
        )
    except Exception:
        # non-blocking
        pass

    return {"message": "Vous avez quitté le groupe", "id": band_id}


# ============= Build 254 — Notifier les membres d'un événement manuel (relais mobile) =============

async def _band_people(band_id: str) -> tuple[str, set, set]:
    """Retourne (nom, user_ids admins, user_ids membres) depuis db.bands + musicians.bands[]."""
    name, admins, members = "", set(), set()

    async def _uid_of_musician(mid):
        m = await db.musicians.find_one({"id": mid}, {"_id": 0, "user_id": 1}) if mid else None
        return (m or {}).get("user_id")

    doc = await db.bands.find_one({"id": band_id}, {"_id": 0})
    if doc:
        name = doc.get("name") or name
        if doc.get("admin_id"):
            admins.add(doc["admin_id"])
        leader = await _uid_of_musician(doc.get("leader_id"))
        if leader:
            admins.add(leader)
        for m in doc.get("members") or []:
            uid = m.get("user_id") or await _uid_of_musician(m.get("id") or m.get("musician_id"))
            if uid:
                members.add(uid)
                if m.get("is_admin") or m.get("role") == "leader":
                    admins.add(uid)
    # Build 327s — un membre entré par code n'est jamais administrateur, même si sa copie n'a pas d'admin_id
    joined = set()
    async for c in db.band_invite_codes.find({"band_id": band_id}, {"_id": 0, "used_by": 1}):
        joined |= set(c.get("used_by") or [])
    async for mus in db.musicians.find({"$or": [{"bands.band_id": band_id}, {"bands.id": band_id}]}, {"_id": 0, "user_id": 1, "bands": 1}):
        b = next((x for x in mus.get("bands") or [] if band_id in (x.get("band_id"), x.get("id"))), None)
        if not b:
            continue
        name = name or b.get("name") or ""
        members.add(mus["user_id"])
        if b.get("admin_id") == mus["user_id"] or (not b.get("admin_id") and mus["user_id"] not in joined):
            admins.add(mus["user_id"])
        elif b.get("admin_id"):
            admins.add(b["admin_id"])
        for m in b.get("members") or []:
            if m.get("user_id"):
                members.add(m["user_id"])
    members |= admins
    return name, admins, members


@router.post("/bands/{band_id}/notify-members")
async def notify_band_members(band_id: str, payload: dict, current_user: dict = Depends(get_current_user)):

    action = (payload or {}).get("action")
    event = (payload or {}).get("event") or {}
    if action not in ("created", "updated", "deleted"):
        raise HTTPException(status_code=400, detail={"code": "INVALID_ACTION", "message": "action doit être created, updated ou deleted"})
    name, admins, members = await _require_band_admin(band_id, current_user)
    return {"notified": await _notify_band(band_id, name, members, current_user["id"], action, event)}


async def _require_band_admin(band_id: str, current_user: dict):
    name, admins, members = await _band_people(band_id)
    if not members:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")
    if current_user["id"] not in admins:
        raise HTTPException(status_code=403, detail={"code": "NOT_BAND_ADMIN", "message": "Seul l'administrateur du groupe peut faire cette action"})
    return name, admins, members


async def _notify_band(band_id: str, name: str, members: set, caller_id: str, action: str, event: dict) -> int:
    from routes.planning import create_notification
    from routes.push import send_push

    titles = {"created": "📅 Nouvel événement", "updated": "✏️ Événement modifié", "deleted": "🗑️ Événement annulé"}
    title = f"{titles[action]} — {name}" if name else titles[action]
    msg = str(event.get("title") or "Événement")
    date = str(event.get("date") or "")
    if len(date) >= 10:
        msg += f" le {date[8:10]}/{date[5:7]}"
    if event.get("time"):
        msg += f" à {event['time']}"
    place = ", ".join(str(x) for x in (event.get("venue_name"), event.get("city")) if x)
    if place:
        msg += f" ({place})"
    data = {"band_id": band_id, "band_name": name, "event_id": event.get("id"), "date": date[:10] or None, "action": action}

    targets = [u for u in members if u != caller_id]
    for uid in targets:
        await create_notification(uid, "band_event", title, msg, "/musician?tab=bands", data=data, push=False)
    if targets:
        try:
            await send_push(recipients=targets, data={"title": title, "message": msg, "type": "band_event", **data},
                            idempotency_key=f"band-event-{band_id}-{event.get('id')}-{action}-{uuid.uuid4().hex[:8]}")
        except Exception as e:
            logger.warning(f"Push band_event failed: {e}")
    return len(targets)


# ============= Build 255 — Événements manuels hébergés sur le serveur =============

MANUAL_FIELDS = ("date", "title", "type", "venue_name", "city", "time", "end_time", "description")


def _clean_manual(data: dict, base: dict | None = None) -> dict:
    import re as _re
    d = {**{k: (base or {}).get(k) for k in MANUAL_FIELDS}, **{k: data.get(k) for k in MANUAL_FIELDS if k in data}}
    d = {k: (str(v).strip() or None) if v is not None else None for k, v in d.items()}
    if not d["date"] or not _re.match(r"^\d{4}-\d{2}-\d{2}$", d["date"]):
        raise HTTPException(status_code=400, detail={"code": "INVALID_DATE", "message": "Date au format AAAA-MM-JJ obligatoire"})
    if not d["title"] or len(d["title"]) > 100:
        raise HTTPException(status_code=400, detail={"code": "INVALID_TITLE", "message": "Titre obligatoire (100 caractères max)"})
    for k in ("time", "end_time"):
        if d[k] and not _re.match(r"^\d{2}:\d{2}$", d[k]):
            raise HTTPException(status_code=400, detail={"code": "INVALID_TIME", "message": "Heure au format HH:MM"})
    if d["description"] and len(d["description"]) > 1000:
        raise HTTPException(status_code=400, detail={"code": "INVALID_DESCRIPTION", "message": "Description limitée à 1000 caractères"})
    d["type"] = (d["type"] or "concert")[:30]
    return d


def manual_event_out(ev: dict) -> dict:
    """Forme commune avec les concerts (start_time / venue_city) + champs du relais mobile."""
    return {**ev, "source": "manual", "status": "confirmed", "start_time": ev.get("time"), "venue_city": ev.get("city")}


@router.get("/bands/{band_id}/me")
async def band_me(band_id: str, current_user: dict = Depends(get_current_user)):
    name, admins, members = await _band_people(band_id)
    if current_user["id"] not in members:
        raise HTTPException(status_code=403, detail="Vous n'êtes pas membre de ce groupe")
    return {"band_id": band_id, "band_name": name, "is_admin": current_user["id"] in admins}


@router.post("/bands/{band_id}/events", status_code=201)
async def create_manual_event(band_id: str, payload: dict, current_user: dict = Depends(get_current_user)):
    name, _, members = await _require_band_admin(band_id, current_user)
    now = datetime.now(timezone.utc).isoformat()
    ev = {"id": f"bev_{uuid.uuid4().hex[:16]}", "band_id": band_id, **_clean_manual(payload or {}),
          "source": "manual", "created_by": current_user["id"], "created_at": now, "updated_at": now}
    await db.band_events.insert_one(ev)
    ev.pop("_id", None)
    if (payload or {}).get("notify", True):
        await _notify_band(band_id, name, members, current_user["id"], "created", ev)
    return manual_event_out(ev)


async def _get_manual(band_id: str, event_id: str) -> dict:
    ev = await db.band_events.find_one({"id": event_id, "band_id": band_id}, {"_id": 0})
    if not ev:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Événement introuvable ou non modifiable (seuls les événements manuels le sont)"})
    return ev


@router.put("/bands/{band_id}/events/{event_id}")
async def update_manual_event(band_id: str, event_id: str, payload: dict, current_user: dict = Depends(get_current_user)):
    name, _, members = await _require_band_admin(band_id, current_user)
    ev = await _get_manual(band_id, event_id)
    upd = {**_clean_manual(payload or {}, ev), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.band_events.update_one({"id": event_id, "band_id": band_id}, {"$set": upd})
    ev.update(upd)
    if (payload or {}).get("notify", True):
        await _notify_band(band_id, name, members, current_user["id"], "updated", ev)
    return manual_event_out(ev)


@router.delete("/bands/{band_id}/events/{event_id}")
async def delete_manual_event(band_id: str, event_id: str, notify: bool = True, current_user: dict = Depends(get_current_user)):
    name, _, members = await _require_band_admin(band_id, current_user)
    ev = await _get_manual(band_id, event_id)
    await db.band_events.delete_one({"id": event_id, "band_id": band_id})
    if notify:
        await _notify_band(band_id, name, members, current_user["id"], "deleted", ev)
    return {"message": "Événement supprimé", "id": event_id}


@router.post("/bands/{band_id}/concerts/{concert_id}/confirmation")
async def answer_band_confirmation(band_id: str, concert_id: str, body: dict, current_user: dict = Depends(get_current_user)):
    """Build 327x — l'administrateur confirme (accept=true) ou décline une date ajoutée par un établissement."""
    name, admins, _members = await _band_people(band_id)
    if current_user["id"] not in admins:
        raise HTTPException(status_code=403, detail="Seul l'administrateur du groupe peut répondre")
    concert = await db.concerts.find_one({"id": concert_id, f"band_confirmations.{band_id}": "pending"}, {"_id": 0})
    if not concert:
        raise HTTPException(status_code=404, detail="Aucune date à confirmer")
    from utils.band_confirmation import answer, DECLINE_REASONS
    accept = bool(body.get("accept"))
    reason = body.get("reason")
    if not accept and reason not in DECLINE_REASONS:
        raise HTTPException(status_code=422, detail="Choisissez un motif de refus")
    return await answer(db, band_id, concert, accept, name, reason, str(body.get("comment") or "").strip()[:300])
