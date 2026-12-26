from utils.stripe_config import period_end  # Build 315 — API Stripe 2025+
import re
"""
Musicians router - Handles musician profiles, friends, and bands
"""
from fastapi import APIRouter, HTTPException, Depends, Header, Query, UploadFile, File, Request
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import os
import logging
import string
import secrets  # Use secrets instead of random for secure tokens

from models import (
    MusicianProfile, MusicianProfileResponse,
    FriendRequest, FriendRequestResponse,
    ConcertUpdateRequest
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


def generate_invite_code() -> str:
    """Génère un code d'invitation unique de 6 caractères (cryptographiquement sécurisé)"""
    characters = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(characters) for _ in range(6))


async def _ensure_solo_band_for_musician(musician_doc: dict, user_doc: dict) -> Optional[dict]:
    """Crée (si absent) le Solo band du musicien dans `db.bands`. Idempotent.

    Réutilisé par :
      - POST /api/musicians (création de profil)
      - POST /api/musicians/me/ensure-solo-band (endpoint explicite)
      - Script de migration des musiciens existants
    """
    musician_id = musician_doc.get("id")
    if not musician_id:
        return None

    existing = await db.bands.find_one(
        {"leader_id": musician_id, "band_type": "Solo"},
        {"_id": 0}
    )
    if existing:
        return existing

    pseudo = musician_doc.get("pseudo") or (user_doc.get("name") if user_doc else None) or "Solo"
    band_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    solo_band = {
        "id": band_id,
        "name": f"{pseudo} (Solo)",
        "leader_id": musician_id,
        "leader_name": pseudo,
        "admin_id": musician_doc.get("user_id") or (user_doc.get("id") if user_doc else None),
        "band_type": "Solo",
        "description": f"Profil solo de {pseudo}",
        "music_styles": musician_doc.get("music_styles", []),
        "city": musician_doc.get("city", ""),
        "members_count": 1,
        "members": [{
            "id": musician_id,
            "user_id": musician_doc.get("user_id"),
            "name": pseudo,
            "role": "leader"
        }],
        "is_public": False,
        "created_at": now
    }
    await db.bands.insert_one(solo_band)
    solo_band.pop("_id", None)
    return solo_band





async def save_to_history(collection_name: str, document_id: str, data: dict, action: str = "update"):
    """Sauvegarde une copie du document dans la collection d'historique"""
    try:
        history_doc = {
            "document_id": document_id,
            "collection": collection_name,
            "action": action,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        await db[f"{collection_name}_history"].insert_one(history_doc)
        logger.info(f"✅ Saved {collection_name} history for {document_id}")
    except Exception as e:
        logger.error(f"❌ Failed to save history: {e}")


def validate_profile_update(current_profile: dict, update_data: dict, min_fields: int = 3) -> bool:
    """
    Valide qu'une mise à jour de profil n'est pas un écrasement accidentel
    Retourne True si la mise à jour semble valide, False sinon
    """
    # Champs critiques qui ne devraient jamais être tous vides en même temps
    critical_fields = ['pseudo', 'instruments', 'music_styles', 'city', 'bio', 'profile_image']
    
    # Compter combien de champs critiques sont remplis dans la mise à jour
    filled_fields = 0
    for field in critical_fields:
        value = update_data.get(field)
        if value:
            if isinstance(value, (list, str)):
                if len(value) > 0:
                    filled_fields += 1
            else:
                filled_fields += 1
    
    # Si moins de min_fields champs critiques sont remplis, c'est suspect
    if filled_fields < min_fields:
        logger.warning(f"⚠️ Profile update validation failed: only {filled_fields} critical fields filled (min: {min_fields})")
        return False
    
    return True


async def create_band_invite_code_auto(band_id: str, user_id: str) -> None:
    """
    Crée automatiquement un code d'invitation pour un nouveau groupe.
    Appelé lors de la création d'un groupe.
    """
    try:
        # Vérifier si un code existe déjà
        existing_code = await db.band_invite_codes.find_one(
            {"band_id": band_id, "is_active": True},
            {"_id": 0}
        )
        
        if existing_code:
            logger.info(f"Invite code already exists for band {band_id}")
            return
        
        # Générer un code unique
        code = generate_invite_code()
        while await db.band_invite_codes.find_one({"code": code, "is_active": True}):
            code = generate_invite_code()
        
        # Créer le code d'invitation
        invite_code = {
            "id": str(uuid.uuid4()),
            "band_id": band_id,
            "code": code,
            "created_by": user_id,
            "created_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
            "is_active": True,
            "used_by": []
        }
        
        await db.band_invite_codes.insert_one(invite_code)
        logger.info(f"Auto-generated invite code {code} for band {band_id}")
        
    except Exception as e:
        logger.error(f"Failed to create invite code for band {band_id}: {e}")
        # Non-blocking, continue même si la génération échoue


# ============= HELPER FUNCTIONS =============

def calculate_concert_hours_official(concert: dict) -> float:
    """
    Calculate hours for a concert using OFFICIAL INTERMITTENCE LOGIC
    
    Rules (France Travail / ex-Pôle Emploi):
    - Cachet isolé = 12 hours
    - Cachet groupé = 8 hours
    
    Args:
        concert: Concert dictionary with cachet_type field
        
    Returns:
        Hours count (12, 8, or fallback to guso_hours if legacy data)
    """
    cachet_type = concert.get("cachet_type")
    
    if cachet_type == "isolé":
        return 12.0
    elif cachet_type == "groupé":
        return 8.0
    else:
        # Legacy fallback for old data without cachet_type
        return concert.get("guso_hours", 0)



# ============= MUSICIAN PROFILES =============

@router.post("/musicians", response_model=MusicianProfileResponse)
async def create_musician_profile(data: MusicianProfile, request: Request, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musician accounts can create musician profiles")
    
    existing = await db.musicians.find_one({"user_id": current_user["id"]})
    if existing:
        raise HTTPException(status_code=400, detail="Musician profile already exists")
    
    musician_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Add IDs to concerts
    concerts_with_ids = []
    for concert in data.concerts:
        concert_dict = concert.model_dump()
        concert_dict["id"] = str(uuid.uuid4())
        concerts_with_ids.append(concert_dict)
    
    musician_doc = {
        "id": musician_id,
        "user_id": current_user["id"],
        **data.model_dump(),
        "concerts": concerts_with_ids,
        "created_at": now
    }
    guso_num = musician_doc.pop("guso_number", None)
    musician_doc.pop("is_guso_member", None)
    await db.musicians.insert_one(musician_doc)
    musician_doc.pop("_id", None)
    if guso_num:
        from utils.guso_vault import intercept_profile_write
        await intercept_profile_write(db, musician_doc, current_user, {"guso_number": guso_num})

    # 🎵 Auto-création du Solo band (idempotent) — garantit que toute candidature solo
    # produira un concert visible dans /api/bands/{band_id}/events après acceptation.
    try:
        await _ensure_solo_band_for_musician(musician_doc, current_user)
    except Exception as e:
        logger.warning(f"Failed to auto-create Solo band for new musician {musician_id}: {e}")

    friends_count = await db.friends.count_documents({
        "$or": [{"from_user_id": current_user["id"]}, {"to_user_id": current_user["id"]}],
        "status": "accepted"
    })
    
    return MusicianProfileResponse(**{**musician_doc, "friends_count": friends_count})


@router.put("/musicians", response_model=MusicianProfileResponse)
async def update_musician_profile(data: MusicianProfile, request: Request, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musician accounts can update musician profiles")

    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")

    # 🛡️ Récupère le body brut pour savoir EXACTEMENT quels champs le client a envoyés.
    # Évite que les valeurs par défaut de Pydantic (ex. `bands: List = []`) n'écrasent les
    # champs existants en BDD quand un ancien client n'envoie pas tous les champs.
    try:
        raw_body = await request.json()
        if not isinstance(raw_body, dict):
            raw_body = {}
    except Exception:
        raw_body = {}

    # 🛡️ PROTECTION 1: Sauvegarder l'état actuel dans l'historique
    await save_to_history("musicians", musician["id"], musician, action="before_update")

    # 🛡️ PROTECTION 2: Valider que ce n'est pas un écrasement accidentel
    update_data_dict = data.model_dump()
    if not validate_profile_update(musician, update_data_dict, min_fields=2):
        logger.error(f"🚨 Blocked suspicious profile update for musician {musician['id']}")
        raise HTTPException(
            status_code=400, 
            detail="Update rejected: too few fields filled. This looks like an accidental data wipe. Please fill at least 2 critical fields (pseudo, instruments, music_styles, city, bio, or profile_image)."
        )

    # 🛡️ PROTECTION 3 (NOUVELLE) — Construire update_data à partir du body brut UNIQUEMENT
    # pour ne PAS écraser les listes (`bands`, `concerts`, etc.) si le client ne les envoie pas.
    # Cela corrige le bug : un ancien build mobile qui envoie un PUT contenant `solo_profile`
    # mais sans `bands` → bands[] WIPE complet en BDD.
    update_data = {k: v for k, v in update_data_dict.items() if k in raw_body}
    from utils.guso_vault import intercept_profile_write
    await intercept_profile_write(db, musician, current_user, update_data)  # Assistant GUSO — coffre privé
    if "artist_type" in update_data:
        from utils.artist_categories import normalize_artist_type
        update_data["artist_type"] = normalize_artist_type(update_data["artist_type"])
    if "spectacle_genres" in update_data:
        from utils.artist_categories import normalize_spectacle_genres
        update_data["spectacle_genres"] = normalize_spectacle_genres(update_data["spectacle_genres"])

    # 🛡️ PROTECTION 4 — Ignorer `solo_profile` côté DB.
    # La migration solo_profile → bands[Solo] est terminée ; on garde solo_profile en lecture
    # seule (renvoyé par GET pour compat), mais on ne le persiste plus depuis un PUT pour
    # éviter toute re-migration intempestive ou état dupliqué.
    if "solo_profile" in update_data:
        logger.warning(
            f"PUT /musicians: legacy 'solo_profile' received from user {current_user['id']} "
            f"(role={current_user['role']}) — ignored (read-only). "
            f"is_available={(raw_body.get('solo_profile') or {}).get('is_available')}"
        )
        update_data.pop("solo_profile", None)

    # Add IDs to new concerts — uniquement si le client a envoyé concerts
    if "concerts" in update_data:
        concerts_with_ids = []
        stored = {c.get("id"): c for c in musician.get("concerts", []) if isinstance(c, dict) and c.get("id")}
        for concert in data.concerts:
            sent = concert.model_dump(exclude_unset=True)
            # Build 320c — fusion avec le concert enregistré : rien de ce que le client n'a pas renvoyé n'est perdu
            concert_dict = {**concert.model_dump(), **stored.get(sent.get("id"), {}), **sent} if sent.get("id") in stored else concert.model_dump()
            if not concert_dict.get("id"):
                concert_dict["id"] = str(uuid.uuid4())
            concerts_with_ids.append(concert_dict)
        update_data["concerts"] = concerts_with_ids

    if update_data.get("bands"):  # Build 323d — pas d'espace en début / fin de nom de groupe
        update_data["bands"] = [{**b, "name": b["name"].strip()} if isinstance(b, dict) and isinstance(b.get("name"), str) else b for b in update_data["bands"]]
    # Sync bands to the bands collection — uniquement si le client a envoyé bands
    member_band_ids = set()
    if "bands" in update_data and update_data.get("bands"):
        from utils.band_admin import protect_member_bands
        update_data["bands"], member_band_ids = await protect_member_bands(db, musician, current_user["id"], update_data["bands"])
    if "bands" in update_data and update_data.get("bands"):
        bands_with_ids = []
        _norm = lambda n: " ".join((n or "").split()).lower()
        known_ids = {_norm(b.get("name")): (b.get("band_id") or b.get("id")) for b in musician.get("bands", []) if b.get("band_id") or b.get("id")}
        profile_ids = [i for i in known_ids.values() if i]
        for band_data in update_data["bands"]:
            # Utiliser l'ID existant ou générer un nouveau
            band_id = band_data.get("band_id") or band_data.get("id")
            if band_id in member_band_ids:
                bands_with_ids.append(band_data)
                continue
            if not band_id:
                # Build 320 — anti-doublon : même nom pour ce musicien = même groupe (profil, puis collection bands)
                band_id = known_ids.get(_norm(band_data.get("name")))
            if not band_id and band_data.get("name"):
                import re as _re
                same = await db.bands.find_one(
                    {"leader_id": musician.get("id"), "id": {"$nin": profile_ids}, "name": {"$regex": f"^\\s*{_re.escape(' '.join(band_data['name'].split()))}\\s*$", "$options": "i"}},
                    {"_id": 0, "id": 1}, sort=[("created_at", -1)],
                )
                band_id = same and same.get("id")
            if not band_id:
                band_id = f"band_{int(datetime.now().timestamp() * 1000)}_{uuid.uuid4().hex[:9]}"
            known_ids[_norm(band_data.get("name"))] = band_id
            
            # Mettre à jour le band_data avec l'ID
            band_data["band_id"] = band_id
            band_data["id"] = band_id  # Pour compatibilité
            
            # Vérifier si le groupe existe déjà
            existing_band = await db.bands.find_one({"id": band_id}, {"_id": 0})
            
            if not existing_band:
                # Le créateur est automatiquement l'administrateur
                band_data["admin_id"] = current_user["id"]
                # Générer un code d'invitation unique
                invite_code = generate_invite_code()
                while await db.bands.find_one({"invite_code": invite_code}):
                    invite_code = generate_invite_code()
                
                # Créer le groupe dans la collection bands
                band_document = {
                    "id": band_id,
                    "name": band_data.get("name"),
                    "leader_id": musician.get("id"),
                    "leader_name": musician.get("pseudo") or musician.get("name"),
                    "description": band_data.get("description"),
                    "members_count": band_data.get("members_count") or 1,
                    "music_styles": band_data.get("music_styles") or [],
                    "band_type": band_data.get("band_type"),
                    "city": band_data.get("city"),
                    "invite_code": invite_code,
                    "name_key": _norm(band_data.get("name")),
                    "created_at": datetime.now().isoformat()
                }
                from pymongo.errors import DuplicateKeyError
                try:
                    await db.bands.insert_one(band_document)
                except DuplicateKeyError:
                    # Build 320 — sauvegarde simultanée : le groupe vient d'être créé par l'autre requête, on le réutilise
                    twin = await db.bands.find_one({"leader_id": musician.get("id"), "name_key": band_document["name_key"]}, {"_id": 0})
                    if twin and twin["id"] not in profile_ids:
                        band_data["band_id"] = band_data["id"] = twin["id"]
                        band_data["invite_code"] = twin.get("invite_code")
                        bands_with_ids.append(band_data)
                        continue
                    # Clé occupée par un autre groupe du profil (nom non synchronisé) : création sans fusion
                    band_document.pop("name_key", None)
                    band_document.pop("_id", None)
                    await db.bands.insert_one(band_document)
                logger.info(f"Band created in bands collection: {band_id} - {band_data.get('name')} - code: {invite_code}")
                
                # Stocker le code aussi dans le band_data pour le profil musicien
                band_data["invite_code"] = invite_code
                
                # Générer automatiquement un code d'invitation dans la collection legacy
                await create_band_invite_code_auto(band_id, current_user["id"])
            else:
                # Build 320 — renommage : nom et clé anti-doublon suivent le profil
                key = _norm(band_data.get("name"))
                if key and existing_band.get("name_key") != key:
                    from pymongo.errors import DuplicateKeyError
                    try:
                        await db.bands.update_one({"id": band_id}, {"$set": {"name": band_data.get("name"), "name_key": key}})
                    except DuplicateKeyError:
                        logger.warning(f"Band rename skipped (same name already used by this musician): {band_id}")
                # Si le groupe existe mais n'a pas de code, en générer un
                if not existing_band.get("invite_code"):
                    invite_code = generate_invite_code()
                    while await db.bands.find_one({"invite_code": invite_code}):
                        invite_code = generate_invite_code()
                    await db.bands.update_one({"id": band_id}, {"$set": {"invite_code": invite_code}})
                    band_data["invite_code"] = invite_code
                else:
                    band_data["invite_code"] = existing_band.get("invite_code")
            
            bands_with_ids.append(band_data)
        
        # Remplacer les bands dans update_data avec ceux qui ont des IDs (un seul exemplaire par groupe)
        update_data["bands"] = list({b["band_id"]: b for b in bands_with_ids}.values())
    
    # Build 320b — localisation cohérente (ville ↔ code postal ↔ département ↔ région)
    if update_data.get("city"):
        from utils.geocoding import normalize_location
        loc = {k: update_data.get(k) if k in update_data else musician.get(k) for k in ("city", "postal_code", "department")}
        await normalize_location(loc)
        for k in ("postal_code", "department", "department_name", "region", "latitude", "longitude"):
            if k in loc:
                update_data[k] = loc[k]

    # Auto-geocode if city is provided but latitude/longitude are missing
    # (postal_code optional — geocodage France via geo.api.gouv.fr accepts city alone)
    if update_data.get("city"):
        if not update_data.get("latitude") or not update_data.get("longitude") or update_data.get("latitude") == 0:
            try:
                from utils.geocoding import geocode_city
                lat, lon = await geocode_city(update_data["city"])
                if lat and lon:
                    update_data["latitude"] = lat
                    update_data["longitude"] = lon
                    logger.info(f"Auto-geocoded musician {current_user['id']}: {update_data['city']} -> ({lat}, {lon})")
                else:
                    logger.warning(f"Could not geocode city '{update_data['city']}' for musician {current_user['id']}")
            except Exception as geocode_error:
                logger.warning(f"Geocoding failed for musician {current_user['id']}: {geocode_error}")
                # Continue without geocoding - non-blocking
    
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_data}
    )
    if update_data.get("bands"):
        try:
            from utils.band_admin import sync_admin_bands
            await sync_admin_bands(db, musician, update_data["bands"], member_band_ids, current_user["id"])
        except Exception as e:
            logger.warning(f"Band members sync failed for musician {musician['id']}: {e}")

    # 🎵 Sync du Solo band si pseudo / music_styles / city ont changé
    try:
        new_pseudo = update_data.get("pseudo") or musician.get("pseudo")
        if new_pseudo:
            solo_band = await db.bands.find_one(
                {"leader_id": musician["id"], "band_type": "Solo"},
                {"_id": 0, "id": 1, "name": 1, "leader_name": 1}
            )
            if solo_band:
                solo_updates = {
                    "name": f"{new_pseudo} (Solo)",
                    "leader_name": new_pseudo,
                    "music_styles": update_data.get("music_styles", musician.get("music_styles", [])),
                    "city": update_data.get("city", musician.get("city", "")),
                    "description": f"Profil solo de {new_pseudo}",
                    "members.0.name": new_pseudo,
                }
                await db.bands.update_one({"id": solo_band["id"]}, {"$set": solo_updates})
    except Exception as e:
        logger.warning(f"Solo band sync failed for musician {musician['id']}: {e}")

    # Build 152.20 — Sync du nom dans toutes les conversations si le pseudo a changé
    try:
        new_pseudo = update_data.get("pseudo")
        if new_pseudo and new_pseudo != musician.get("pseudo"):
            await db.conversations.update_many(
                {"participants.user_id": current_user["id"]},
                {"$set": {"participants.$[p].name": new_pseudo}},
                array_filters=[{"p.user_id": current_user["id"]}],
            )
    except Exception as e:
        logger.warning(f"Conversations name sync failed for musician {musician['id']}: {e}")

    updated = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    friends_count = await db.friends.count_documents({
        "$or": [{"from_user_id": current_user["id"]}, {"to_user_id": current_user["id"]}],
        "status": "accepted"
    })
    
    from utils.age import age_info
    from utils.band_admin import annotate_bands
    await annotate_bands(db, updated, current_user["id"])
    from utils.guso_vault import own_guso_number
    updated["guso_number"] = await own_guso_number(db, current_user["id"])
    return MusicianProfileResponse(**{**updated, "friends_count": friends_count, **await age_info(db, current_user["id"])})


@router.get("/musicians/me", response_model=MusicianProfileResponse)
async def get_my_musician_profile(request: Request, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musician accounts can access this")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    friends_count = await db.friends.count_documents({
        "$or": [{"from_user_id": current_user["id"]}, {"to_user_id": current_user["id"]}],
        "status": "accepted"
    })
    
    from utils.age import age_info
    from utils.band_admin import annotate_bands
    await annotate_bands(db, musician, current_user["id"])
    from utils.concert_sync import enrich_all
    musician["concerts"] = enrich_all(musician.get("concerts"), musician)  # Build 323b — event_kind / role / cachet comme calendar-events
    from utils.guso_vault import own_guso_number
    musician["guso_number"] = await own_guso_number(db, current_user["id"])
    return MusicianProfileResponse(**{**musician, "friends_count": friends_count, **await age_info(db, current_user["id"])})


@router.get("/musicians/me/location-debug")
async def get_my_location_debug(request: Request, current_user: dict = Depends(get_current_user)):
    """
    Debug endpoint : retourne les champs de géolocalisation du musicien connecté
    pour vérifier que le géocodage automatique a fonctionné.
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musician accounts can access this")
    
    musician = await db.musicians.find_one(
        {"user_id": current_user["id"]},
        {"_id": 0, "user_id": 1, "city": 1, "postal_code": 1, "latitude": 1,
         "longitude": 1, "department": 1, "region": 1,
         "temporary_latitude": 1, "temporary_longitude": 1,
         "temporary_location_enabled": 1, "temporary_location_expires": 1}
    )
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    geocoded = bool(musician.get("latitude")) and bool(musician.get("longitude"))
    has_temp = bool(musician.get("temporary_location_enabled")) and bool(musician.get("temporary_latitude"))
    
    return {
        "user_id": current_user["id"],
        "profile_location": {
            "city": musician.get("city"),
            "postal_code": musician.get("postal_code"),
            "latitude": musician.get("latitude"),
            "longitude": musician.get("longitude"),
            "department": musician.get("department"),
            "region": musician.get("region"),
        },
        "temporary_location": {
            "enabled": musician.get("temporary_location_enabled", False),
            "latitude": musician.get("temporary_latitude"),
            "longitude": musician.get("temporary_longitude"),
            "expires": musician.get("temporary_location_expires"),
        },
        "is_geocoded": geocoded,
        "has_temporary_location": has_temp,
        "discoverable_by_venues": geocoded or has_temp,
        "tip": (
            "Renseignez votre ville dans Paramètres pour être visible des établissements à proximité."
            if not (geocoded or has_temp) else None
        ),
    }


# Alias route for mobile apps (PUT /musicians/me)
@router.put("/musicians/me", response_model=MusicianProfileResponse)
async def update_my_musician_profile(data: MusicianProfile, request: Request, current_user: dict = Depends(get_current_user)):
    """
    Alias de PUT /musicians pour les apps mobiles
    Identique à update_musician_profile mais avec /me au lieu de /{musician_id}
    Inclut les mêmes protections contre l'écrasement accidentel
    """
    # Réutiliser la logique de update_musician_profile (qui inclut les protections)
    return await update_musician_profile(data, request, current_user)


# 🛡️ Endpoint de restauration depuis l'historique
@router.post("/musicians/me/restore")
async def restore_musician_profile_from_history(
    request: Request,
    timestamp: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Restaure le profil musicien depuis l'historique
    Si timestamp fourni, restaure à ce moment précis
    Sinon, restaure la dernière version sauvegardée
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musician accounts can restore profiles")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Chercher dans l'historique
    query = {"document_id": musician["id"], "collection": "musicians"}
    if timestamp:
        query["timestamp"] = timestamp
    
    history_entry = await db.musicians_history.find_one(
        query,
        {"_id": 0},
        sort=[("timestamp", -1)]  # Plus récent en premier
    )
    
    if not history_entry:
        raise HTTPException(status_code=404, detail="No history found for this profile")
    
    # Restaurer les données
    restored_data = history_entry["data"]
    restored_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # Sauvegarder l'état actuel avant restauration
    await save_to_history("musicians", musician["id"], musician, action="before_restore")
    
    # Mettre à jour le profil
    await db.musicians.update_one(
        {"id": musician["id"]},
        {"$set": restored_data}
    )
    
    logger.info(f"✅ Restored profile for musician {musician['id']} from {history_entry['timestamp']}")
    
    # Récupérer friends_count pour la réponse
    friends_count = await db.friends.count_documents({
        "$or": [{"from_user_id": current_user["id"]}, {"to_user_id": current_user["id"]}],
        "status": "accepted"
    })
    
    return {
        "message": "Profile restored successfully",
        "restored_from": history_entry["timestamp"],
        "profile": MusicianProfileResponse(**{**restored_data, "friends_count": friends_count})
    }


# 🛡️ Endpoint pour voir l'historique
@router.get("/musicians/me/history")
async def get_musician_profile_history(request: Request, current_user: dict = Depends(get_current_user)):
    """
    Récupère l'historique des modifications du profil
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musician accounts can view history")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Récupérer les 20 dernières versions
    history = await db.musicians_history.find(
        {"document_id": musician["id"], "collection": "musicians"},
        {"_id": 0, "data": 0}  # Ne pas retourner les données complètes, juste métadata
    ).sort("timestamp", -1).limit(20).to_list(20)
    
    return {
        "count": len(history),
        "history": history
    }

    
    # Utiliser les bands embarqués dans le profil musicien
    bands = musician.get("bands", [])
    
    # Enrichir chaque band : générer invite_code si manquant, définir admin_id
    updated = False
    for band_data in bands:
        band_id = band_data.get("band_id") or band_data.get("id")
        
        # Définir admin_id si absent
        if not band_data.get("admin_id"):
            band_data["admin_id"] = current_user["id"]
            updated = True
        
        # Générer invite_code si absent
        if not band_data.get("invite_code"):
            code = generate_invite_code()
            band_data["invite_code"] = code
            updated = True
            # Aussi mettre à jour la collection bands si le doc existe
            if band_id:
                await db.bands.update_one({"id": band_id}, {"$set": {"invite_code": code}}, upsert=False)
    
    # Sauvegarder les mises à jour dans le profil musicien
    if updated:
        await db.musicians.update_one(
            {"user_id": current_user["id"]},
            {"$set": {"bands": bands}}
        )
    


@router.get("/musicians", response_model=List[MusicianProfileResponse])
async def list_musicians(
    instrument: Optional[str] = None, 
    style: Optional[str] = None, 
    city: Optional[str] = None,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=100, description="Items per page (max 100)")
):
    """Get musicians with pagination and filters"""
    query = {"pseudo": {"$exists": True, "$ne": ""}}  # Ne retourner que les musiciens avec un pseudo valide
    if instrument:
        query["instruments"] = {"$regex": re.escape(instrument), "$options": "i"}
    if style:
        query["music_styles"] = {"$regex": re.escape(style), "$options": "i"}
    if city:
        query["city"] = {"$regex": re.escape(city), "$options": "i"}
    
    # Calculate pagination
    skip = (page - 1) * limit
    
    # Projection: only load necessary fields for list view
    projection = {
        "_id": 0,
        "id": 1,
        "user_id": 1,
        "pseudo": 1,
        "city": 1,
        "department": 1,
        "department_name": 1,  # Build 320f — filtres Par Région / Par Département
        "region": 1,
        "postal_code": 1,
        "profile_image": 1,
        "cover_image": 1,
        "bio": 1,
        "instruments": 1,
        "music_styles": 1,
        "experience_years": 1,
        "available_for_gigs": 1,
        "bands": 1,
        "concerts": 1,
        "created_at": 1,
        # Build 152 — champs nécessaires aux badges PRO / GUSO côté liste
        "subscription_tier": 1,
        "subscription_status": 1,
        "guso_number_set": 1,
    }
    
    # Get paginated musicians
    query.update(await __import__("utils.visibility", fromlist=["x"]).public_musicians_filter(db))
    musicians = await db.musicians.find(query, projection).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Import de la fonction is_user_online
    from routes.online_status import is_user_online
    
    # Optimisation: Récupérer tous les users
    user_ids = [m["user_id"] for m in musicians]
    
    if user_ids:
        users = await db.users.find({"id": {"$in": user_ids}}, {"_id": 0}).to_list(None)
        users_map = {u["id"]: u for u in users}
        
        # Filtrer UNIQUEMENT ceux qui sont EXPLICITEMENT hors ligne
        visible_musicians = []
        for m in musicians:
            user = users_map.get(m["user_id"])
            if user:
                mode = user.get("online_status_mode", "auto")
                # Masquer SEULEMENT si :
                # 1. Mode disabled (utilisateur a choisi d'être invisible)
                # 2. Mode manual ET manual_status = False (utilisateur a choisi hors ligne)
                if mode == "disabled":
                    continue  # Masquer ce musicien
                if mode == "manual" and not user.get("manual_online_status", False):
                    continue  # Masquer ce musicien
                # Sinon, afficher (mode auto ou mode manual avec status=true)
            visible_musicians.append(m)
        
        musicians = visible_musicians
        user_ids = [m["user_id"] for m in musicians]
    
    if user_ids:
        # Agrégation pour compter les amis de tous les musiciens en une requête
        friend_counts_pipeline = [
            {
                "$match": {
                    "$or": [
                        {"from_user_id": {"$in": user_ids}, "status": "accepted"},
                        {"to_user_id": {"$in": user_ids}, "status": "accepted"}
                    ]
                }
            },
            {
                "$project": {
                    "user_id": {
                        "$cond": [
                            {"$in": ["$from_user_id", user_ids]},
                            "$from_user_id",
                            "$to_user_id"
                        ]
                    }
                }
            },
            {
                "$group": {
                    "_id": "$user_id",
                    "count": {"$sum": 1}
                }
            }
        ]
        
        friend_counts_result = await db.friends.aggregate(friend_counts_pipeline).to_list(None)
        friend_counts_map = {item["_id"]: item["count"] for item in friend_counts_result}
    else:
        friend_counts_map = {}
    
    # Construire le résultat avec les compteurs d'amis
    result = []
    for m in musicians:
        friends_count = friend_counts_map.get(m["user_id"], 0)
        try:
            result.append(MusicianProfileResponse(**{**m, "friends_count": friends_count}))
        except Exception as e:
            # Skip musicians with invalid data
            logger.warning(f"Skipping musician {m.get('id')} due to validation error: {e}")
            continue
    
    return result


@router.get("/musicians/bands")
async def get_my_bands_alias(current_user: dict = Depends(get_current_user)):
    """
    Alias compat mobile : liste les groupes du musicien connecté.
    Renvoie [] (pas 404) pour faciliter les fallbacks côté mobile.
    """
    if current_user.get("role") != "musician":
        return []
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        return []
    return musician.get("bands", []) or []


@router.get("/musicians/{musician_id}", response_model=MusicianProfileResponse)
async def get_musician(musician_id: str):
    musician = await db.musicians.find_one({"id": musician_id}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician not found")
    
    friends_count = await db.friends.count_documents({
        "$or": [{"from_user_id": musician["user_id"]}, {"to_user_id": musician["user_id"]}],
        "status": "accepted"
    })
    
    musician.pop("guso_number", None)
    return MusicianProfileResponse(**{**musician, "friends_count": friends_count})


# ============= BANDS SEARCH =============

@router.get("/bands/search")
async def search_bands(query: str = "", limit: int = 10):
    """Rechercher des groupes par nom"""
    if not query or len(query) < 2:
        return []
    
    # Build 320t — 1 seul résultat par groupe (copie de l'administrateur), jamais une ligne par membre
    musicians = await db.musicians.find(await __import__("utils.visibility", fromlist=["x"]).public_musicians_filter(db), {"_id": 0, "bands": 1, "pseudo": 1, "id": 1, "user_id": 1}).to_list(1000)
    q = query.lower()
    groups = {}
    for musician in musicians:
        for band in musician.get("bands") or []:
            if not isinstance(band, dict) or q not in (band.get("name") or "").lower():
                continue
            key = band.get("id") or band.get("band_id") or f"{musician.get('id')}:{band.get('name')}"
            g = groups.setdefault(key, {"copies": [], "admin": None})
            g["copies"].append((musician, band))
            if band.get("admin_id") and band.get("admin_id") == musician.get("user_id"):
                g["admin"] = (musician, band)
    leaders = {}
    ids = [k for k, g in groups.items() if not g["admin"]]
    if ids:
        async for d in db.bands.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "leader_id": 1}):
            leaders[d["id"]] = d.get("leader_id")
    all_bands = []
    for key, g in groups.items():
        owner = g["admin"] or next((c for c in g["copies"] if c[0].get("id") == leaders.get(key)), None)
        if not owner:
            owner = next((c for c in g["copies"] if not c[1].get("admin_id") or c[1].get("admin_id") == c[0].get("user_id")), g["copies"][0])
        musician, band = owner
        band_info = {k: v for k, v in band.items() if k != "invite_code"}
        band_info["musician_name"] = musician.get("pseudo", "")
        band_info["musician_id"] = band_info.get("musician_id") or musician.get("id")
        band_info["members_count"] = max(len(g["copies"]), band.get("members_count") or 0) if band.get("band_type") != "Solo" else None
        all_bands.append(band_info)
    return all_bands[:limit]


# ============= FRIENDS SYSTEM =============

@router.post("/friends/request")
async def send_friend_request(request: FriendRequest, current_user: dict = Depends(get_current_user)):
    # Vérifier que l'utilisateur cible existe
    target_user = await db.users.find_one({"id": request.to_user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="Utilisateur cible introuvable")
    
    # Ne pas permettre de s'ajouter soi-même
    if current_user["id"] == request.to_user_id:
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas vous ajouter vous-même")
    
    # Vérifier si l'utilisateur est bloqué (dans les deux sens)
    from utils.blocks import ensure_not_blocked
    await ensure_not_blocked(db, current_user["id"], request.to_user_id)  # Build 303 — {code: USER_BLOCKED}
    
    # Vérifier s'il existe déjà une amitié ou demande
    existing_friendship = await db.friends.find_one({
        "$or": [
            {"from_user_id": current_user["id"], "to_user_id": request.to_user_id},
            {"from_user_id": request.to_user_id, "to_user_id": current_user["id"]}
        ]
    })
    if existing_friendship:
        raise HTTPException(status_code=400, detail="Demande d'ami déjà existante ou amitié déjà établie")
    
    # Créer la demande d'ami
    friend_request_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    friend_request_doc = {
        "id": friend_request_id,
        "from_user_id": current_user["id"],
        "to_user_id": request.to_user_id,
        "status": "pending",
        "created_at": now
    }
    
    await db.friends.insert_one(friend_request_doc)
    
    # Créer une notification pour l'utilisateur cible
    notification_id = str(uuid.uuid4())
    from_user_name = current_user.get("name", "Un musicien")
    
    notification_doc = {
        "id": notification_id,
        "user_id": request.to_user_id,
        "type": "friend_request",
        "title": "Nouvelle demande d'ami",
        "message": f"{from_user_name} vous a envoyé une demande d'ami",
        "read": False,
        "created_at": now,
        "related_id": friend_request_id
    }
    
    await db.notifications.insert_one(notification_doc)
    from utils.notification_push import push_doc; push_doc(db, notification_doc)  # Build 272 — push natif
    
    return {"message": "Demande d'ami envoyée", "request_id": friend_request_id}


@router.get("/friends/requests")
async def get_friend_requests(request: Request, current_user: dict = Depends(get_current_user)):
    """Get incoming friend requests with enriched sender data (optimized with aggregation)"""
    # Utiliser une agrégation pour éviter le problème N+1
    pipeline = [
        # 1. Filtrer les requêtes pending pour l'utilisateur actuel
        {
            "$match": {
                "to_user_id": current_user["id"],
                "status": "pending"
            }
        },
        # 2. Joindre avec la collection users
        {
            "$lookup": {
                "from": "users",
                "localField": "from_user_id",
                "foreignField": "id",
                "as": "from_user_data"
            }
        },
        {"$unwind": {"path": "$from_user_data", "preserveNullAndEmptyArrays": False}},
        # 3. Joindre avec musicians (si role = musician)
        {
            "$lookup": {
                "from": "musicians",
                "let": {"user_id": "$from_user_data.id", "role": "$from_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "musician"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "musician_data"
            }
        },
        # 4. Joindre avec venues (si role = venue)
        {
            "$lookup": {
                "from": "venues",
                "let": {"user_id": "$from_user_data.id", "role": "$from_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "venue"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "venue_data"
            }
        },
        # 5. Joindre avec melomanes (si role = melomane)
        {
            "$lookup": {
                "from": "melomanes",
                "let": {"user_id": "$from_user_data.id", "role": "$from_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "melomane"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "melomane_data"
            }
        },
        # 6. Projeter les champs finaux
        {
            "$project": {
                "_id": 0,
                "id": 1,
                "from_user_id": 1,
                "to_user_id": 1,
                "status": 1,
                "created_at": 1,
                "from_user_role": "$from_user_data.role",
                # Profile ID selon le rôle
                "from_profile_id": {
                    "$switch": {
                        "branches": [
                            {
                                "case": {"$eq": ["$from_user_data.role", "musician"]},
                                "then": {"$arrayElemAt": ["$musician_data.id", 0]}
                            },
                            {
                                "case": {"$eq": ["$from_user_data.role", "venue"]},
                                "then": {"$arrayElemAt": ["$venue_data.id", 0]}
                            },
                            {
                                "case": {"$eq": ["$from_user_data.role", "melomane"]},
                                "then": {"$arrayElemAt": ["$melomane_data.id", 0]}
                            }
                        ],
                        "default": None
                    }
                },
                "from_user_name": {
                    "$switch": {
                        "branches": [
                            {
                                "case": {"$eq": ["$from_user_data.role", "musician"]},
                                "then": {"$arrayElemAt": ["$musician_data.pseudo", 0]}
                            },
                            {
                                "case": {"$eq": ["$from_user_data.role", "venue"]},
                                "then": {"$arrayElemAt": ["$venue_data.name", 0]}
                            },
                            {
                                "case": {"$eq": ["$from_user_data.role", "melomane"]},
                                "then": {"$arrayElemAt": ["$melomane_data.pseudo", 0]}
                            }
                        ],
                        "default": "$from_user_data.email"
                    }
                },
                "from_user_image": {
                    "$switch": {
                        "branches": [
                            {
                                "case": {"$eq": ["$from_user_data.role", "musician"]},
                                "then": {"$arrayElemAt": ["$musician_data.profile_image", 0]}
                            },
                            {
                                "case": {"$eq": ["$from_user_data.role", "venue"]},
                                "then": {"$arrayElemAt": ["$venue_data.profile_image", 0]}
                            },
                            {
                                "case": {"$eq": ["$from_user_data.role", "melomane"]},
                                "then": {"$arrayElemAt": ["$melomane_data.profile_image", 0]}
                            }
                        ],
                        "default": None
                    }
                },
                "from_user_city": {
                    "$switch": {
                        "branches": [
                            {
                                "case": {"$eq": ["$from_user_data.role", "musician"]},
                                "then": {"$arrayElemAt": ["$musician_data.city", 0]}
                            },
                            {
                                "case": {"$eq": ["$from_user_data.role", "venue"]},
                                "then": {"$arrayElemAt": ["$venue_data.city", 0]}
                            },
                            {
                                "case": {"$eq": ["$from_user_data.role", "melomane"]},
                                "then": {"$arrayElemAt": ["$melomane_data.city", 0]}
                            }
                        ],
                        "default": None
                    }
                },
                "from_user_instruments": {
                    "$cond": {
                        "if": {"$eq": ["$from_user_data.role", "musician"]},
                        "then": {
                            "$reduce": {
                                "input": {"$slice": [{"$arrayElemAt": ["$musician_data.instruments", 0]}, 3]},
                                "initialValue": "",
                                "in": {
                                    "$concat": [
                                        "$$value",
                                        {"$cond": [{"$eq": ["$$value", ""]}, "", ", "]},
                                        "$$this"
                                    ]
                                }
                            }
                        },
                        "else": None
                    }
                },
                "from_user_styles": {
                    "$cond": {
                        "if": {"$eq": ["$from_user_data.role", "musician"]},
                        "then": {
                            "$reduce": {
                                "input": {"$slice": [{"$arrayElemAt": ["$musician_data.music_styles", 0]}, 3]},
                                "initialValue": "",
                                "in": {
                                    "$concat": [
                                        "$$value",
                                        {"$cond": [{"$eq": ["$$value", ""]}, "", ", "]},
                                        "$$this"
                                    ]
                                }
                            }
                        },
                        "else": None
                    }
                }
            }
        },
        # 7. Filtrer les résultats qui ont un profile_id valide
        {
            "$match": {
                "from_profile_id": {"$ne": None}
            }
        }
    ]
    
    result = await db.friends.aggregate(pipeline).to_list(100)
    return result



@router.get("/friends/sent")
async def get_sent_requests(request: Request, current_user: dict = Depends(get_current_user)):
    """Get sent friend requests (optimized with aggregation)"""
    # Utiliser une agrégation pour éviter le problème N+1
    pipeline = [
        # 1. Filtrer les requêtes envoyées par l'utilisateur
        {
            "$match": {
                "from_user_id": current_user["id"],
                "status": "pending"
            }
        },
        # 2. Joindre avec users
        {
            "$lookup": {
                "from": "users",
                "localField": "to_user_id",
                "foreignField": "id",
                "as": "to_user_data"
            }
        },
        {"$unwind": {"path": "$to_user_data", "preserveNullAndEmptyArrays": False}},
        # 3. Joindre avec musicians
        {
            "$lookup": {
                "from": "musicians",
                "let": {"user_id": "$to_user_data.id", "role": "$to_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "musician"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "musician_data"
            }
        },
        # 4. Joindre avec venues
        {
            "$lookup": {
                "from": "venues",
                "let": {"user_id": "$to_user_data.id", "role": "$to_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "venue"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "venue_data"
            }
        },
        # 5. Joindre avec melomanes
        {
            "$lookup": {
                "from": "melomanes",
                "let": {"user_id": "$to_user_data.id", "role": "$to_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "melomane"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "melomane_data"
            }
        },
        # 6. Projeter les champs finaux
        {
            "$project": {
                "_id": 0,
                "id": 1,
                "from_user_id": 1,
                "to_user_id": 1,
                "status": 1,
                "created_at": 1,
                # to_user enrichi
                "to_user": {
                    "id": "$to_user_data.id",
                    "email": "$to_user_data.email",
                    "role": "$to_user_data.role",
                    "pseudo": {
                        "$switch": {
                            "branches": [
                                {
                                    "case": {"$eq": ["$to_user_data.role", "musician"]},
                                    "then": {"$arrayElemAt": ["$musician_data.pseudo", 0]}
                                },
                                {
                                    "case": {"$eq": ["$to_user_data.role", "venue"]},
                                    "then": {"$arrayElemAt": ["$venue_data.name", 0]}
                                },
                                {
                                    "case": {"$eq": ["$to_user_data.role", "melomane"]},
                                    "then": {"$arrayElemAt": ["$melomane_data.pseudo", 0]}
                                }
                            ],
                            "default": "$to_user_data.email"
                        }
                    },
                    "profile_image": {
                        "$switch": {
                            "branches": [
                                {
                                    "case": {"$eq": ["$to_user_data.role", "musician"]},
                                    "then": {"$arrayElemAt": ["$musician_data.profile_image", 0]}
                                },
                                {
                                    "case": {"$eq": ["$to_user_data.role", "venue"]},
                                    "then": {"$arrayElemAt": ["$venue_data.profile_image", 0]}
                                },
                                {
                                    "case": {"$eq": ["$to_user_data.role", "melomane"]},
                                    "then": {"$arrayElemAt": ["$melomane_data.profile_image", 0]}
                                }
                            ],
                            "default": None
                        }
                    },
                    "city": {
                        "$switch": {
                            "branches": [
                                {
                                    "case": {"$eq": ["$to_user_data.role", "musician"]},
                                    "then": {"$arrayElemAt": ["$musician_data.city", 0]}
                                },
                                {
                                    "case": {"$eq": ["$to_user_data.role", "venue"]},
                                    "then": {"$arrayElemAt": ["$venue_data.city", 0]}
                                },
                                {
                                    "case": {"$eq": ["$to_user_data.role", "melomane"]},
                                    "then": {"$arrayElemAt": ["$melomane_data.city", 0]}
                                }
                            ],
                            "default": None
                        }
                    }
                }
            }
        }
    ]
    
    result = await db.friends.aggregate(pipeline).to_list(100)
    return result


@router.delete("/friends/cancel/{request_id}")
async def cancel_friend_request(request_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Cancel a sent friend request"""
    # Vérifier que la demande existe et appartient à l'utilisateur
    request = await db.friends.find_one({
        "id": request_id,
        "from_user_id": current_user["id"],
        "status": "pending"
    })
    
    if not request:
        raise HTTPException(status_code=404, detail="Demande d'ami introuvable")
    
    # Supprimer la demande
    await db.friends.delete_one({"id": request_id})
    
    # Supprimer la notification associée
    await db.notifications.delete_many({
        "related_id": request_id,
        "type": "friend_request"
    })
    
    return {"message": "Demande annulée"}


@router.post("/friends/accept/{request_id}")
async def accept_friend_request(request_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    request = await db.friends.find_one({"id": request_id, "to_user_id": current_user["id"], "status": "pending"})
    if not request:
        raise HTTPException(status_code=404, detail="Demande d'ami introuvable")
    
    # Accepter la demande
    await db.friends.update_one({"id": request_id}, {"$set": {"status": "accepted"}})
    
    # Créer une notification pour l'expéditeur
    notification_id = str(uuid.uuid4())
    accepter_user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0})
    accepter_name = accepter_user.get("name", "Un utilisateur") if accepter_user else "Un utilisateur"
    
    notification_doc = {
        "id": notification_id,
        "user_id": request["from_user_id"],
        "type": "friend_accepted",
        "message": f"{accepter_name} a accepté votre demande d'ami",
        "related_id": request_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "read": False
    }
    await db.notifications.insert_one(notification_doc)
    from utils.notification_push import push_doc; push_doc(db, notification_doc)  # Build 272 — push natif
    
    # Supprimer la notification de demande d'ami pour l'accepteur
    await db.notifications.delete_many({
        "related_id": request_id,
        "type": "friend_request",
        "user_id": current_user["id"]
    })
    
    return {"message": "Demande d'ami acceptée"}
    return {"message": "Demande d'ami acceptée"}


@router.post("/friends/reject/{request_id}")
async def reject_friend_request(request_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    request = await db.friends.find_one({"id": request_id, "to_user_id": current_user["id"]})
    if not request:
        raise HTTPException(status_code=404, detail="Friend request not found")
    
    await db.friends.delete_one({"id": request_id})
    return {"message": "Friend request rejected"}


@router.get("/friends")
async def list_friends(request: Request, current_user: dict = Depends(get_current_user)):
    """List all friends of the current user (optimized with aggregation)"""
    # Utiliser une agrégation pour éviter le problème N+1
    pipeline = [
        # 1. Filtrer les amitiés acceptées (bidirectionnel)
        {
            "$match": {
                "$or": [
                    {"from_user_id": current_user["id"], "status": "accepted"},
                    {"to_user_id": current_user["id"], "status": "accepted"}
                ]
            }
        },
        # 2. Calculer l'ID de l'ami (l'autre personne)
        {
            "$addFields": {
                "friend_user_id": {
                    "$cond": {
                        "if": {"$eq": ["$from_user_id", current_user["id"]]},
                        "then": "$to_user_id",
                        "else": "$from_user_id"
                    }
                }
            }
        },
        # 3. Joindre avec users pour obtenir le rôle
        {
            "$lookup": {
                "from": "users",
                "localField": "friend_user_id",
                "foreignField": "id",
                "as": "friend_user_data"
            }
        },
        {"$unwind": {"path": "$friend_user_data", "preserveNullAndEmptyArrays": False}},
        # 4. Joindre avec musicians
        {
            "$lookup": {
                "from": "musicians",
                "let": {"user_id": "$friend_user_data.id", "role": "$friend_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "musician"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "musician_data"
            }
        },
        # 5. Joindre avec venues
        {
            "$lookup": {
                "from": "venues",
                "let": {"user_id": "$friend_user_data.id", "role": "$friend_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "venue"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "venue_data"
            }
        },
        # 6. Joindre avec melomanes
        {
            "$lookup": {
                "from": "melomanes",
                "let": {"user_id": "$friend_user_data.id", "role": "$friend_user_data.role"},
                "pipeline": [
                    {"$match": {"$expr": {
                        "$and": [
                            {"$eq": ["$$role", "melomane"]},
                            {"$eq": ["$user_id", "$$user_id"]}
                        ]
                    }}}
                ],
                "as": "melomane_data"
            }
        },
        # 7. Projeter les champs finaux
        {
            "$project": {
                "_id": 0,
                "friend_id": "$friend_user_id",
                "user_id": "$friend_user_id",
                "friend_name": "$friend_user_data.name",
                "friend_email": "$friend_user_data.email",
                "friend_role": "$friend_user_data.role",
                "since": "$created_at",
                # Profile ID selon le rôle
                "profile_id": {
                    "$switch": {
                        "branches": [
                            {
                                "case": {"$eq": ["$friend_user_data.role", "musician"]},
                                "then": {"$arrayElemAt": ["$musician_data.id", 0]}
                            },
                            {
                                "case": {"$eq": ["$friend_user_data.role", "venue"]},
                                "then": {"$arrayElemAt": ["$venue_data.id", 0]}
                            },
                            {
                                "case": {"$eq": ["$friend_user_data.role", "melomane"]},
                                "then": {"$arrayElemAt": ["$melomane_data.id", 0]}
                            }
                        ],
                        "default": None
                    }
                },
                # Pseudo/Nom selon le rôle
                "pseudo": {
                    "$switch": {
                        "branches": [
                            {
                                "case": {"$eq": ["$friend_user_data.role", "musician"]},
                                "then": {"$arrayElemAt": ["$musician_data.pseudo", 0]}
                            },
                            {
                                "case": {"$eq": ["$friend_user_data.role", "venue"]},
                                "then": {"$arrayElemAt": ["$venue_data.name", 0]}
                            },
                            {
                                "case": {"$eq": ["$friend_user_data.role", "melomane"]},
                                "then": {"$arrayElemAt": ["$melomane_data.pseudo", 0]}
                            }
                        ],
                        "default": "$friend_user_data.email"
                    }
                },
                # Image de profil
                "profile_image": {
                    "$switch": {
                        "branches": [
                            {
                                "case": {"$eq": ["$friend_user_data.role", "musician"]},
                                "then": {"$arrayElemAt": ["$musician_data.profile_image", 0]}
                            },
                            {
                                "case": {"$eq": ["$friend_user_data.role", "venue"]},
                                "then": {"$arrayElemAt": ["$venue_data.profile_image", 0]}
                            },
                            {
                                "case": {"$eq": ["$friend_user_data.role", "melomane"]},
                                "then": {"$arrayElemAt": ["$melomane_data.profile_image", 0]}
                            }
                        ],
                        "default": None
                    }
                },
                # Ville
                "city": {
                    "$switch": {
                        "branches": [
                            {
                                "case": {"$eq": ["$friend_user_data.role", "musician"]},
                                "then": {"$arrayElemAt": ["$musician_data.city", 0]}
                            },
                            {
                                "case": {"$eq": ["$friend_user_data.role", "venue"]},
                                "then": {"$arrayElemAt": ["$venue_data.city", 0]}
                            },
                            {
                                "case": {"$eq": ["$friend_user_data.role", "melomane"]},
                                "then": {"$arrayElemAt": ["$melomane_data.city", 0]}
                            }
                        ],
                        "default": None
                    }
                },
                # Instruments (seulement pour musiciens)
                "instruments": {
                    "$cond": {
                        "if": {"$eq": ["$friend_user_data.role", "musician"]},
                        "then": {"$arrayElemAt": ["$musician_data.instruments", 0]},
                        "else": []
                    }
                }
            }
        }
    ]
    
    result = await db.friends.aggregate(pipeline).to_list(1000)
    return result


@router.delete("/friends/{friend_user_id}")
async def remove_friend(friend_user_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Remove a friend"""
    result = await db.friends.delete_one({
        "$or": [
            {"from_user_id": current_user["id"], "to_user_id": friend_user_id, "status": "accepted"},
            {"from_user_id": friend_user_id, "to_user_id": current_user["id"], "status": "accepted"}
        ]
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Friendship not found")
    
    return {"message": "Friend removed"}


# ============= BLOCK SYSTEM =============

@router.post("/users/block/{user_id}")
async def block_user(user_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Block a user"""
    # Vérifier que l'utilisateur ne se bloque pas lui-même
    if current_user["id"] == user_id:
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas vous bloquer vous-même")
    
    # Vérifier que l'utilisateur cible existe
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    
    # Vérifier si déjà bloqué
    existing_block = await db.blocked_users.find_one({
        "blocker_id": current_user["id"],
        "blocked_id": user_id
    })
    if existing_block:
        raise HTTPException(status_code=400, detail="Utilisateur déjà bloqué")
    
    # Supprimer l'amitié si elle existe
    await db.friends.delete_many({
        "$or": [
            {"from_user_id": current_user["id"], "to_user_id": user_id},
            {"from_user_id": user_id, "to_user_id": current_user["id"]}
        ]
    })
    
    # Supprimer toutes les demandes d'ami en attente dans les deux sens
    await db.friends.delete_many({
        "$or": [
            {"from_user_id": current_user["id"], "to_user_id": user_id, "status": "pending"},
            {"from_user_id": user_id, "to_user_id": current_user["id"], "status": "pending"}
        ]
    })
    
    # Créer le blocage
    block_id = str(uuid.uuid4())
    block_doc = {
        "id": block_id,
        "blocker_id": current_user["id"],
        "blocked_id": user_id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.blocked_users.insert_one(block_doc)
    
    return {"message": "Utilisateur bloqué"}


@router.delete("/users/unblock/{user_id}")
async def unblock_user(user_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    """Unblock a user"""
    result = await db.blocked_users.delete_one({
        "blocker_id": current_user["id"],
        "blocked_id": user_id
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Blocage introuvable")
    
    return {"message": "Utilisateur débloqué"}


@router.get("/users/blocked")
async def get_blocked_users(request: Request, current_user: dict = Depends(get_current_user)):
    """Get list of blocked users"""
    blocks = await db.blocked_users.find({
        "blocker_id": current_user["id"]
    }, {"_id": 0}).to_list(1000)
    
    result = []
    for block in blocks:
        # Récupérer les infos de l'utilisateur bloqué
        blocked_user = await db.users.find_one({"id": block["blocked_id"]}, {"_id": 0, "password": 0})
        if blocked_user:
            blocked_data = {
                "user_id": block["blocked_id"],
                "name": blocked_user.get("name"),
                "email": blocked_user.get("email"),
                "role": blocked_user.get("role"),
                "blocked_at": block.get("created_at")
            }
            
            # Récupérer le profil selon le rôle
            if blocked_user.get("role") == "musician":
                musician = await db.musicians.find_one({"user_id": block["blocked_id"]}, {"_id": 0})
                if musician:
                    blocked_data["pseudo"] = musician.get("pseudo")
                    blocked_data["profile_image"] = musician.get("profile_image")
            elif blocked_user.get("role") == "venue":
                venue = await db.venues.find_one({"user_id": block["blocked_id"]}, {"_id": 0})
                if venue:
                    blocked_data["pseudo"] = venue.get("name")
                    blocked_data["profile_image"] = venue.get("profile_image")
            elif blocked_user.get("role") == "melomane":
                melomane = await db.melomanes.find_one({"user_id": block["blocked_id"]}, {"_id": 0})
                if melomane:
                    blocked_data["pseudo"] = melomane.get("pseudo")
                    blocked_data["profile_image"] = melomane.get("profile_image")
            
            result.append(blocked_data)
    
    return result




# ============= MUSICIAN PARTICIPATIONS =============

@router.get("/musicians/me/current-participation")
async def get_current_participation(request: Request, current_user: dict = Depends(get_current_user)):
    """Get current/upcoming event participation for the musician"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access this")
    
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).date().isoformat()
    
    # Get active participations
    participations = await db.event_participations.find({
        "user_id": current_user["id"],
        "active": True
    }, {"_id": 0}).to_list(100)
    
    result = []
    for participation in participations:
        event_type = participation.get("event_type")
        event_id = participation.get("event_id")
        
        # Get event details
        event = None
        if event_type == "jam":
            event = await db.jams.find_one({"id": event_id}, {"_id": 0})
        elif event_type == "concert":
            event = await db.concerts.find_one({"id": event_id}, {"_id": 0})
        elif event_type == "karaoke":
            event = await db.karaoke.find_one({"id": event_id}, {"_id": 0})
        elif event_type == "spectacle":
            event = await db.spectacle.find_one({"id": event_id}, {"_id": 0})
        
        if event and event.get("date", "") >= today:
            # Get venue details
            venue = await db.venues.find_one({"id": event.get("venue_id")}, {"_id": 0})
            
            result.append({
                "participation_id": participation.get("id"),
                "event_id": event_id,
                "event_type": event_type,
                "event": event,
                "venue": venue,
                "joined_at": participation.get("created_at")
            })
    
    # Sort by event date
    result.sort(key=lambda x: x.get("event", {}).get("date", ""))
    
    return result



# ============================================================================
# TEMPORARY LOCATION - HYBRID GEOLOCATION SYSTEM
# ============================================================================

@router.post("/musicians/me/temporary-location")
async def set_temporary_location(
    data: dict,
    request: Request, current_user: dict = Depends(get_current_user)
):
    """
    Activate temporary location for 24 hours (hybrid geolocation system)
    
    Methods:
    1. GPS: {"method": "gps", "latitude": 48.8566, "longitude": 2.3522}
    2. Manual: {"method": "manual", "city": "Paris", "postal_code": "75001"}
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can set temporary location")
    
    method = data.get("method", "gps")
    
    # Calculate expiration (24 hours from now)
    from datetime import timedelta
    expires = datetime.now(timezone.utc) + timedelta(hours=24)
    
    update_data = {
        "temporary_location_enabled": True,
        "temporary_location_expires": expires.isoformat()
    }
    
    if method == "gps":
        # GPS coordinates provided
        latitude = data.get("latitude")
        longitude = data.get("longitude")
        
        if not latitude or not longitude:
            raise HTTPException(status_code=400, detail="Latitude and longitude required for GPS method")
        
        update_data["temporary_latitude"] = latitude
        update_data["temporary_longitude"] = longitude
        
        # Build 320p — vrai nom de la commune (jamais les coordonnées affichées)
        from utils.geocoding import reverse_geocode_city
        update_data["temporary_city"] = await reverse_geocode_city(latitude, longitude) or "Position GPS"
    
    elif method == "manual":
        # Manual city input
        city = data.get("city")
        postal_code = data.get("postal_code")
        
        if not city:
            raise HTTPException(status_code=400, detail="City required for manual method")
        
        # Build 320o — ville choisie dans la liste officielle : coordonnées déjà connues
        lat_in, lon_in = data.get("latitude"), data.get("longitude")
        if isinstance(lat_in, (int, float)) and isinstance(lon_in, (int, float)) and -90 <= lat_in <= 90 and -180 <= lon_in <= 180 and (lat_in or lon_in):
            update_data["temporary_latitude"] = lat_in
            update_data["temporary_longitude"] = lon_in
            update_data["temporary_city"] = city
        else:
            try:
                from utils.geocoding import geocode_address
                result = await geocode_address({"city": city, "postal_code": postal_code})
            except Exception:
                raise HTTPException(status_code=500, detail="Erreur interne du serveur")
            if not (result and result.get("latitude")):
                raise HTTPException(status_code=404, detail=f"Ville introuvable : {city}")
            update_data["temporary_latitude"] = result["latitude"]
            update_data["temporary_longitude"] = result["longitude"]
            update_data["temporary_city"] = city
    
    else:
        raise HTTPException(status_code=400, detail="Invalid method. Use 'gps' or 'manual'")
    
    # Update musician profile
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$set": update_data}
    )
    
    return {
        "message": "Temporary location activated",
        "expires": expires.isoformat(),
        "city": update_data.get("temporary_city"),
        "method": method
    }


@router.delete("/musicians/me/temporary-location")
async def disable_temporary_location(request: Request, current_user: dict = Depends(get_current_user)):
    """Disable temporary location (return to profile city)"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can disable temporary location")
    
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$set": {
            "temporary_location_enabled": False,
            "temporary_latitude": None,
            "temporary_longitude": None,
            "temporary_city": None,
            "temporary_location_expires": None
        }}
    )
    
    return {"message": "Temporary location disabled"}


@router.get("/musicians/me/temporary-location")
async def get_temporary_location_status(request: Request, current_user: dict = Depends(get_current_user)):
    """Get temporary location status"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access this")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check if expired
    enabled = musician.get("temporary_location_enabled", False)
    expires = musician.get("temporary_location_expires")
    
    if enabled and expires:
        expires_dt = datetime.fromisoformat(expires)
        if datetime.now(timezone.utc) > expires_dt:
            # Expired - disable automatically
            await db.musicians.update_one(
                {"user_id": current_user["id"]},
                {"$set": {
                    "temporary_location_enabled": False,
                    "temporary_latitude": None,
                    "temporary_longitude": None,
                    "temporary_city": None,
                    "temporary_location_expires": None
                }}
            )
            enabled = False
            expires = None
    
    return {
        "enabled": enabled,
        "latitude": musician.get("temporary_latitude"),
        "longitude": musician.get("temporary_longitude"),
        "city": musician.get("temporary_city"),
        "expires": expires,
        "profile_city": musician.get("city"),
        "profile_latitude": musician.get("latitude"),
        "profile_longitude": musician.get("longitude")
    }



# ============================================================================
# MUSICIEN PRO SUBSCRIPTION
# ============================================================================

@router.post("/musicians/me/subscription/confirm")
async def confirm_pro_subscription(request: Request, current_user: dict = Depends(get_current_user)):
    """Build 270 — au retour de Stripe, active le PRO tout de suite sans attendre le webhook."""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can confirm PRO")
    try:
        body = await request.json()
    except Exception:
        body = {}
    session_id = (body or {}).get("session_id") or ""
    if not session_id.startswith("cs_"):
        raise HTTPException(status_code=400, detail="session_id invalide")
    import stripe
    from utils.stripe_config import get_stripe_key
    from routes.webhooks import _sync_musician_pro
    stripe.api_key = get_stripe_key()
    try:
        session = stripe.checkout.Session.retrieve(session_id, expand=["subscription"])
    except Exception as e:
        logger.warning(f"PRO confirm: session lookup failed {session_id}: {e}")
        raise HTTPException(status_code=404, detail="Session de paiement introuvable")
    if (session.get("metadata") or {}).get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Cette session de paiement ne correspond pas à votre compte")
    if session.get("status") != "complete" or not session.get("subscription"):
        return {"is_pro": False, "status": session.get("status")}
    subscription = session["subscription"]
    await _sync_musician_pro(current_user["id"], subscription)
    return {"is_pro": subscription.status in ("trialing", "active"), "status": subscription.status}



@router.post("/musicians/me/subscribe-pro")
async def create_pro_subscription(request: Request, current_user: dict = Depends(get_current_user)):
    """
    Create Stripe Checkout session for Musicien PRO subscription
    - FREE TRIAL: 60 days (2 months)
    - Then: 4.99€/month with automatic renewal
    - Cancelable anytime before anniversary date
    
    Returns checkout URL for frontend redirect
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can subscribe to PRO")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check if already PRO
    if musician.get("subscription_tier") == "pro" and musician.get("subscription_status") in ("active", "trialing"):
        raise HTTPException(status_code=400, detail={"code": "ALREADY_SUBSCRIBED", "message": "Vous êtes déjà abonné à Musicien PRO"})

    # Build 302 — abonnement réservé aux majeurs + contexte paiement app (Apple / Google)
    from utils.age import require_adult
    from utils.store_tokens import checkout_store_context
    await require_adult(db, current_user["id"])
    try:
        _store_body = await request.json()
    except Exception:
        _store_body = {}
    store_meta = await checkout_store_context(db, current_user["id"], _store_body if isinstance(_store_body, dict) else {})
    
    import stripe
    from utils.stripe_config import get_stripe_key
    stripe.api_key = get_stripe_key()
    
    try:
        # Get or create Stripe customer
        stripe_customer_id = musician.get("stripe_customer_id")
        
        if not stripe_customer_id:
            # Create new customer
            customer = stripe.Customer.create(
                email=current_user["email"],
                name=musician.get("pseudo"),
                metadata={
                    "user_id": current_user["id"],
                    "musician_id": musician["id"],
                    "type": "musician_pro"
                }
            )
            stripe_customer_id = customer.id
            
            # Save customer ID
            await db.musicians.update_one(
                {"user_id": current_user["id"]},
                {"$set": {"stripe_customer_id": stripe_customer_id}}
            )
        
        # Build 241 — billing_cycle monthly|yearly (essai 60 / 90 jours)
        from utils.stripe_config import MUSICIAN_TRIAL_DAYS, PRICE_IDS, get_vat_rate_id, price_id
        try:
            body = await request.json()
        except Exception:
            body = {}
        billing_cycle = "yearly" if (body or {}).get("billing_cycle") == "yearly" else "monthly"
        from utils.trial_guard import has_used_trial
        trial_days = 0 if await has_used_trial(db, current_user["id"], current_user["email"]) else MUSICIAN_TRIAL_DAYS[billing_cycle]
        yearly = billing_cycle == "yearly"

        frontend_url = request.headers.get("origin") or os.environ.get("FRONTEND_URL") or "https://jamconnexion.com"
        # Build 270 — l'app mobile peut demander un retour vers elle-même (lien profond) après le paiement
        return_url = (body or {}).get("return_url") or ""
        from utils.stripe_config import is_allowed_return
        if is_allowed_return(return_url, ("jamconnexion://", "https://jamconnexion.com", "https://www.jamconnexion.com")):
            sep = "&" if "?" in return_url else "?"
            success_url = f"{return_url}{sep}subscription=success&session_id={{CHECKOUT_SESSION_ID}}"
            cancel_url = f"{return_url}{sep}subscription=canceled"
        else:
            success_url = f'{frontend_url}/musician?subscription=success&session_id={{CHECKOUT_SESSION_ID}}'
            cancel_url = f'{frontend_url}/musician?subscription=canceled'

        checkout_session = stripe.checkout.Session.create(
            customer=stripe_customer_id,
            payment_method_types=['card'],
            line_items=[{'price': price_id('musician', billing_cycle), 'quantity': 1}],
            mode='subscription',
            subscription_data={
                **({'trial_period_days': trial_days} if trial_days else {}),
                'default_tax_rates': [get_vat_rate_id()],
                'metadata': {
                    'trial_duration': f'{trial_days}_days',
                    'billing_cycle': billing_cycle,
                    'user_id': current_user["id"],
                    **store_meta,
                }
            },
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": current_user["id"],
                "musician_id": musician["id"],
                "subscription_type": "musician_pro",
                "billing_cycle": billing_cycle,
                **store_meta,
            }
        )
        
        return {
            "checkout_url": checkout_session.url,
            "url": checkout_session.url,
            "session_id": checkout_session.id,
            "billing_cycle": billing_cycle,
            "trial_days": trial_days,
            "trial_info": f"{trial_days} jours gratuits - Premier paiement le " + (datetime.now(timezone.utc) + timedelta(days=trial_days)).strftime("%d/%m/%Y")
        }
    
    except Exception as e:
        logger.error(f"Error creating subscription: {e}")
        raise HTTPException(status_code=500, detail="Erreur interne du serveur")


@router.get("/musicians/me/subscription-status")
async def get_subscription_status(request: Request, current_user: dict = Depends(get_current_user)):
    """Get current subscription status with trial information"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access subscription")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")

    # Build 270 — rattrapage si le webhook Stripe n'est pas (encore) arrivé : un client Stripe sans PRO est vérifié auprès de Stripe
    if musician.get("stripe_customer_id") and musician.get("subscription_tier") != "pro":
        try:
            import stripe
            from utils.stripe_config import get_stripe_key
            from routes.webhooks import _sync_musician_pro
            stripe.api_key = get_stripe_key()
            subs = stripe.Subscription.list(customer=musician["stripe_customer_id"], status="all", limit=5)["data"]
            live = next((s for s in subs if s["status"] in ("trialing", "active")), None)
            if live:
                await _sync_musician_pro(current_user["id"], live)
                musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
        except Exception as e:
            logger.warning(f"PRO self-heal check failed for {current_user['id']}: {e}")
    
    # Check if in trial period
    subscription_started = musician.get("subscription_started")
    in_trial = False
    trial_ends = None
    days_remaining = None
    
    if subscription_started and musician.get("subscription_tier") == "pro":
        # Build 250 — fin d'essai Stripe si connue, sinon 60 jours après le début
        trial_end_dt = (datetime.fromisoformat(musician["subscription_trial_end"]) if musician.get("subscription_trial_end")
                        else datetime.fromisoformat(subscription_started) + timedelta(days=60))
        now = datetime.now(timezone.utc)
        
        if now < trial_end_dt:
            in_trial = True
            trial_ends = trial_end_dt.isoformat()
            days_remaining = (trial_end_dt - now).days
    
    return {
        "tier": musician.get("subscription_tier", "free"),
        "status": musician.get("subscription_status", "inactive"),
        "started": subscription_started,
        "expires": musician.get("subscription_expires"),
        "in_trial": in_trial or musician.get("subscription_status") == "trialing",
        "billing_cycle": musician.get("billing_cycle"),
        "cancel_at_period_end": bool(musician.get("subscription_cancel_at_period_end")),
        "trial_ends": trial_ends,
        "trial_days_remaining": days_remaining,
        "first_payment_date": trial_ends if in_trial else None,
        "features": {
            "accounting": musician.get("subscription_tier") == "pro",
            "analytics": musician.get("subscription_tier") == "pro",
            "badge": musician.get("subscription_tier") == "pro",
            "priority": musician.get("subscription_tier") == "pro"
        }
    }


@router.post("/musicians/me/billing-portal")
async def musician_billing_portal(request: Request, current_user: dict = Depends(get_current_user)):
    """Build 252 — URL de l'espace client Stripe (changer de formule, carte, annuler)."""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access billing")
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0, "stripe_customer_id": 1}) or {}
    user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "stripe_customer_id": 1}) or {}
    customer = musician.get("stripe_customer_id") or user.get("stripe_customer_id")
    if not customer:
        raise HTTPException(status_code=404, detail={"code": "NO_STRIPE_CUSTOMER", "message": "Aucun abonnement Stripe trouvé pour ce compte"})
    import stripe
    from utils.stripe_config import get_stripe_key
    stripe.api_key = get_stripe_key()
    origin = request.headers.get("origin") or os.environ.get("FRONTEND_URL") or "https://jamconnexion.com"
    try:
        from utils.stripe_config import PORTAL_CONFIGS, portal_config
        session = stripe.billing_portal.Session.create(customer=customer, **({"configuration": portal_config("musician")} if portal_config("musician") else {}), return_url=f"{origin}/musician")
    except Exception as e:
        logger.error(f"Billing portal error: {e}")
        raise HTTPException(status_code=503, detail={"code": "PORTAL_UNAVAILABLE", "message": "Espace abonnement momentanément indisponible"})
    return {"url": session.url}


@router.post("/musicians/me/cancel-subscription")
async def cancel_pro_subscription(request: Request, current_user: dict = Depends(get_current_user)):
    """Cancel PRO subscription (will remain active until end of period)"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can cancel subscription")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    stripe_subscription_id = musician.get("stripe_subscription_id")
    if not stripe_subscription_id:
        raise HTTPException(status_code=400, detail="No active subscription found")
    
    import stripe
    from utils.stripe_config import get_stripe_key
    stripe.api_key = get_stripe_key()
    
    try:
        # Cancel at period end (user keeps access until then)
        subscription = stripe.Subscription.modify(
            stripe_subscription_id,
            cancel_at_period_end=True
        )
        
        await db.musicians.update_one(
            {"user_id": current_user["id"]},
            {"$set": {"subscription_status": "canceled", "subscription_cancel_at_period_end": True}}
        )
        
        return {
            "message": "Subscription canceled",
            "access_until": period_end(subscription)
        }
    
    except Exception as e:
        logger.error(f"Error canceling subscription: {e}")
        raise HTTPException(status_code=500, detail="Erreur interne du serveur")


# ============================================================================
# MUSICIEN PRO - COMPTABILITÉ
# ============================================================================

@router.get("/musicians/me/accounting/summary")
async def get_accounting_summary(
    request: Request,
    year: int = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Get accounting summary (PRO feature)
    Returns: total revenues, expenses, concerts count, payment pending
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access accounting")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required for accounting features")
    
    # Get current year if not specified
    if not year:
        year = datetime.now(timezone.utc).year
    
    concerts = __import__("utils.concert_sync", fromlist=["x"]).accountable(__import__("utils.concert_sync", fromlist=["x"]).enrich_all(musician.get("concerts", []), musician))  # Build 320d + 323
    
    # Filter by year
    year_concerts = [c for c in concerts if c.get("date", "").startswith(str(year))]
    
    # Calculate totals
    total_revenues = sum(c.get("cachet", 0) for c in year_concerts if c.get("cachet"))
    paid_revenues = sum(c.get("cachet", 0) for c in year_concerts if c.get("payment_status") == "paid")
    pending_revenues = sum(c.get("cachet", 0) for c in year_concerts if c.get("payment_status") == "pending")
    
    concerts_count = len(year_concerts)
    paid_count = len([c for c in year_concerts if c.get("payment_status") == "paid"])
    pending_count = len([c for c in year_concerts if c.get("payment_status") == "pending"])
    
    return {
        "year": year,
        "total_revenues": round(total_revenues, 2),
        "paid_revenues": round(paid_revenues, 2),
        "pending_revenues": round(pending_revenues, 2),
        "concerts_count": concerts_count,
        "paid_count": paid_count,
        "pending_count": pending_count,
        "average_cachet": round(total_revenues / concerts_count, 2) if concerts_count > 0 else 0
    }


@router.get("/musicians/me/accounting/concerts")
async def get_accounting_concerts(
    request: Request,
    year: int = None,
    region: str = None,
    formation_type: str = None,
    payment_status: str = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Get detailed concerts list with filters (PRO feature)
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access accounting")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required")
    
    concerts = __import__("utils.concert_sync", fromlist=["x"]).accountable(__import__("utils.concert_sync", fromlist=["x"]).enrich_all(musician.get("concerts", []), musician))  # Build 320d + 323
    
    # Apply filters
    if year:
        concerts = [c for c in concerts if c.get("date", "").startswith(str(year))]
    
    if region:
        concerts = [c for c in concerts if c.get("region", "").lower() == region.lower()]
    
    if formation_type:
        concerts = [c for c in concerts if c.get("formation_type") == formation_type]
    
    if payment_status:
        concerts = [c for c in concerts if c.get("payment_status") == payment_status]
    
    # Sort by date descending
    concerts.sort(key=lambda x: x.get("date", ""), reverse=True)
    
    return concerts


@router.post("/musicians/me/accounting/export")
async def export_accounting_data(
    year: int,
    request: Request,
    format: str = "csv",  # "csv" or "pdf"
    current_user: dict = Depends(get_current_user)
):
    """
    Export accounting data (PRO feature)
    Returns: download URL
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can export accounting")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required")
    
    concerts = __import__("utils.concert_sync", fromlist=["x"]).accountable(__import__("utils.concert_sync", fromlist=["x"]).enrich_all(musician.get("concerts", []), musician))  # Build 320d + 323
    year_concerts = [c for c in concerts if c.get("date", "").startswith(str(year))]
    
    if format == "csv":
        # Generate CSV
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow([
            "Date", "Établissement", "Ville", "Région", "Formation", 
            "Cachet (€)", "Statut Paiement", "Date Paiement", "Facture N°", "Notes", "Type", "Rôle"
        ])
        kind_fr = {"concert": "Concert", "dj": "DJ", "jams": "Bœuf", "karaoke": "Karaoké", "spectacle": "Spectacle"}  # Build 323
        
        # Data
        for concert in year_concerts:
            writer.writerow([
                concert.get("date", ""),
                concert.get("venue_name", ""),
                concert.get("city", ""),
                concert.get("region", ""),
                concert.get("formation_type", ""),
                concert.get("cachet", ""),
                concert.get("payment_status", ""),
                concert.get("payment_date", ""),
                concert.get("invoice_number", ""),
                concert.get("notes", ""),
                kind_fr.get(concert.get("event_kind"), "Concert"),
                "Animateur" if concert.get("role") == "host" else "Artiste",
            ])
        
        csv_content = output.getvalue()
        
        # For now, return as inline data (could upload to S3 for production)
        import base64
        csv_base64 = base64.b64encode(csv_content.encode()).decode()
        
        return {
            "format": "csv",
            "filename": f"comptabilite_{year}_{musician.get('pseudo', 'musicien')}.csv",
            "data": csv_base64,
            "download_url": f"data:text/csv;base64,{csv_base64}"
        }
    
    else:
        raise HTTPException(status_code=400, detail="Only CSV format supported for now")


@router.get("/musicians/me/accounting/export/csv")
async def export_accounting_csv(
    request: Request,
    year: int = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Export accounting data as CSV file (PRO feature)
    """
    from fastapi.responses import StreamingResponse
    import csv
    import io
    
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can export accounting")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required")
    
    if not year:
        year = datetime.now(timezone.utc).year
    
    concerts = __import__("utils.concert_sync", fromlist=["x"]).accountable(__import__("utils.concert_sync", fromlist=["x"]).enrich_all(musician.get("concerts", []), musician))  # Build 320d + 323
    year_concerts = [c for c in concerts if c.get("date", "").startswith(str(year))]
    
    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        "Date", "Établissement", "Ville", "Région", "Formation", 
        "Cachet (€)", "Statut Paiement", "Date Paiement", "Facture N°", "Notes"
    ])
    
    # Data
    for concert in year_concerts:
        writer.writerow([
            concert.get("date", ""),
            concert.get("venue_name", ""),
            concert.get("city", ""),
            concert.get("region", ""),
            concert.get("formation_type", ""),
            concert.get("cachet", ""),
            concert.get("payment_status", ""),
            concert.get("payment_date", ""),
            concert.get("invoice_number", ""),
            concert.get("notes", "")
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=comptabilite_{year}.csv"
        }
    )



@router.get("/musicians/me/accounting/invoices/download")
async def download_invoices_zip(
    request: Request,
    year: int = None,
    type: str = "all",  # 'all', 'guso', 'classic'
    start_date: str = None,  # Format: YYYY-MM-DD
    end_date: str = None,    # Format: YYYY-MM-DD
    current_user: dict = Depends(get_current_user)
):
    """
    Download all invoices as ZIP file (PRO feature)
    Filters: all, guso, classic
    Period: year OR start_date/end_date
    """
    import zipfile
    import io
    import aiohttp
    from fastapi.responses import StreamingResponse
    
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can download invoices")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO status - Feature reserved for PRO subscribers
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="Abonnement PRO requis pour télécharger les factures")
    
    concerts = __import__("utils.concert_sync", fromlist=["x"]).accountable(__import__("utils.concert_sync", fromlist=["x"]).enrich_all(musician.get("concerts", []), musician))  # Build 320d + 323
    
    # Determine date range
    if start_date and end_date:
        # Use custom period
        date_start = datetime.fromisoformat(start_date)
        date_end = datetime.fromisoformat(end_date)
        period_label = f"{start_date}_au_{end_date}"
    elif year:
        # Use specific year
        date_start = datetime(year, 1, 1)
        date_end = datetime(year, 12, 31, 23, 59, 59)
        period_label = str(year)
    else:
        # Default to current year
        current_year = datetime.now(timezone.utc).year
        date_start = datetime(current_year, 1, 1)
        date_end = datetime(current_year, 12, 31, 23, 59, 59)
        period_label = str(current_year)
    
    # Filter concerts by date range and type
    filtered_concerts = []
    for concert in concerts:
        try:
            concert_date = datetime.fromisoformat(concert.get("date", ""))
            
            # Check if in date range
            if not (date_start <= concert_date <= date_end):
                continue
            
            # Filter by type
            if type == "guso" and not concert.get("is_guso"):
                continue
            elif type == "classic" and concert.get("is_guso"):
                continue
            
            # Only include concerts with invoice_url
            if concert.get("invoice_url"):
                filtered_concerts.append(concert)
        except Exception:
            continue
    
    if not filtered_concerts:
        raise HTTPException(status_code=404, detail="Aucune facture trouvée pour ce filtre")
    
    # Create ZIP file in memory
    zip_buffer = io.BytesIO()
    
    async with aiohttp.ClientSession() as session:
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for idx, concert in enumerate(filtered_concerts, 1):
                invoice_url = concert.get("invoice_url")
                if not invoice_url:
                    continue
                
                try:
                    # Build 262 — lecture directe du stockage, téléchargement HTTP seulement pour un lien externe
                    from utils.storage import read_stored_file
                    file_content = read_stored_file(invoice_url)
                    if file_content is None and invoice_url.startswith("http"):
                        async with session.get(invoice_url) as response:
                            if response.status == 200:
                                file_content = await response.read()
                    if file_content:
                        venue_name = concert.get("venue_name", "etablissement").replace("/", "-")
                        date_str = concert.get("date", "")[:10]  # YYYY-MM-DD
                        invoice_number = concert.get("invoice_number", f"INV{idx:03d}")
                        guso_label = "_GUSO" if concert.get("is_guso") else ""
                        ext = ".pdf"
                        if "." in invoice_url.rsplit("/", 1)[-1]:
                            ext = "." + invoice_url.split(".")[-1].split("?")[0]
                        filename = f"{date_str}_{venue_name}_{invoice_number}{guso_label}{ext}"
                        zip_file.writestr(filename, file_content)
                except Exception as e:
                    logger.error(f"Error downloading invoice {invoice_url}: {e}")
                    continue
    
    # Prepare ZIP for download
    zip_buffer.seek(0)
    
    filter_label = type if type != "all" else "toutes"
    filename = f"factures_{filter_label}_{period_label}.zip"
    
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )



@router.patch("/musicians/me/concerts/{concert_id}")
async def update_concert(
    concert_id: str,
    data: ConcertUpdateRequest,
    request: Request, current_user: dict = Depends(get_current_user)
):
    """Update concert payment information (PRO feature)"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can update concerts")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    concerts = musician.get("concerts", [])
    concert_index = next((i for i, c in enumerate(concerts) if c.get("id") == concert_id), None)
    
    if concert_index is None:
        raise HTTPException(status_code=404, detail="Concert not found")
    
    # Update fields
    if data.payment_status is not None:
        concerts[concert_index]["payment_status"] = data.payment_status
        if data.payment_status == "paid" and not concerts[concert_index].get("payment_date"):
            concerts[concert_index]["payment_date"] = datetime.now(timezone.utc).isoformat()
    
    if data.payment_date is not None:
        concerts[concert_index]["payment_date"] = data.payment_date
    
    if data.cachet is not None:
        concerts[concert_index]["cachet"] = data.cachet
    
    if data.invoice_url is not None:
        concerts[concert_index]["invoice_url"] = data.invoice_url
    
    if data.invoice_number is not None:
        concerts[concert_index]["invoice_number"] = data.invoice_number
    
    if data.notes is not None:
        concerts[concert_index]["notes"] = data.notes
    
    # GUSO fields
    if data.cachet_type is not None:
        concerts[concert_index]["cachet_type"] = data.cachet_type
        # If cachet_type is set, remove guso_hours (use official logic)
        if data.cachet_type in ["isolé", "groupé"] and "guso_hours" in concerts[concert_index]:
            del concerts[concert_index]["guso_hours"]
    
    if data.guso_hours is not None:
        concerts[concert_index]["guso_hours"] = data.guso_hours
        # If custom hours are set, remove cachet_type
        if "cachet_type" in concerts[concert_index]:
            concerts[concert_index]["cachet_type"] = None
    
    if data.guso_contract_type is not None:
        concerts[concert_index]["guso_contract_type"] = data.guso_contract_type
    
    # Save
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"concerts": concerts}}
    )
    
    return {"message": "Concert updated successfully", "concert": concerts[concert_index]}


# ============================================================================
# GUSO ACCOUNTING
# ============================================================================

@router.get("/musicians/me/guso/summary")
async def get_guso_summary(
    request: Request,
    year: int = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Get GUSO accounting summary (PRO feature)
    Returns: total hours, concerts count, threshold progress (507h)
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access GUSO accounting")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required for GUSO accounting")
    
    # Get current year if not specified
    if not year:
        year = datetime.now(timezone.utc).year
    
    concerts = __import__("utils.concert_sync", fromlist=["x"]).accountable(__import__("utils.concert_sync", fromlist=["x"]).enrich_all(musician.get("concerts", []), musician))  # Build 320d + 323
    
    # Filter GUSO concerts by year
    guso_concerts = [
        c for c in concerts 
        if c.get("is_guso") and c.get("date", "").startswith(str(year))
    ]
    
    # Calculate totals using OFFICIAL INTERMITTENCE LOGIC
    # Hours are calculated ONLY from cachet_type, NOT from euros:
    # - cachet isolé = 12 hours
    # - cachet groupé = 8 hours
    total_hours = 0
    cachets_isoles_count = 0
    cachets_groupes_count = 0
    
    for c in guso_concerts:
        cachet_type = c.get("cachet_type")
        if cachet_type == "isolé":
            total_hours += 12
            cachets_isoles_count += 1
        elif cachet_type == "groupé":
            total_hours += 8
            cachets_groupes_count += 1
        # If no cachet_type specified yet, fallback to old guso_hours (for legacy data)
        elif c.get("guso_hours"):
            total_hours += c.get("guso_hours", 0)
    
    total_cachet = sum(c.get("cachet", 0) for c in guso_concerts if c.get("cachet"))
    declared_count = len([c for c in guso_concerts if c.get("guso_declared")])
    pending_count = len([c for c in guso_concerts if not c.get("guso_declared")])
    
    # Calculate progress towards 507h threshold
    threshold = 507
    progress_percentage = min(100, (total_hours / threshold) * 100) if total_hours > 0 else 0
    hours_remaining = max(0, threshold - total_hours)
    
    # Status based on hours
    status = "inactive"
    if total_hours >= threshold:
        status = "eligible"  # Eligible for intermittent status
    elif total_hours >= threshold * 0.75:  # 75% of threshold
        status = "close"  # Close to threshold
    elif total_hours > 0:
        status = "active"  # Has some hours
    
    return {
        "year": year,
        "total_hours": round(total_hours, 2),
        "total_cachet": round(total_cachet, 2),
        "concerts_count": len(guso_concerts),
        "declared_count": declared_count,
        "pending_count": pending_count,
        "threshold": threshold,
        "hours_remaining": round(hours_remaining, 2),
        "progress_percentage": round(progress_percentage, 2),
        "status": status,
        "guso_number": await __import__("utils.guso_vault", fromlist=["x"]).own_guso_number(db, current_user["id"]),
        "is_guso_member": bool(musician.get("guso_number_set")),
        "manual_hours": musician.get(f"guso_manual_hours_{year}"),
        "manual_cachet": musician.get(f"guso_manual_cachet_{year}"),
        # Official intermittence breakdown
        "cachets_isoles_count": cachets_isoles_count,
        "cachets_groupes_count": cachets_groupes_count,
        "hours_from_isoles": cachets_isoles_count * 12,
        "hours_from_groupes": cachets_groupes_count * 8
    }


@router.put("/musicians/me/guso/manual")
async def update_guso_manual_values(
    data: dict,
    request: Request, current_user: dict = Depends(get_current_user)
):
    """
    Update manual GUSO hours and cachet values (PRO feature)
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can update GUSO values")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required")
    
    year = data.get("year", datetime.now(timezone.utc).year)
    manual_hours = data.get("manual_hours")
    manual_cachet = data.get("manual_cachet")
    
    # Update the musician document with year-specific manual values
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {
            "$set": {
                f"guso_manual_hours_{year}": manual_hours,
                f"guso_manual_cachet_{year}": manual_cachet
            }
        }
    )
    
    return {"success": True, "year": year, "manual_hours": manual_hours, "manual_cachet": manual_cachet}


@router.get("/musicians/me/guso/concerts")
async def get_guso_concerts(
    request: Request,
    year: int = None,
    declared: bool = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Get GUSO concerts list with filters (PRO feature)
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access GUSO concerts")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required")
    
    concerts = __import__("utils.concert_sync", fromlist=["x"]).accountable(__import__("utils.concert_sync", fromlist=["x"]).enrich_all(musician.get("concerts", []), musician))  # Build 320d + 323
    
    # Filter GUSO concerts
    guso_concerts = [c for c in concerts if c.get("is_guso")]
    
    # Apply filters
    if year:
        guso_concerts = [c for c in guso_concerts if c.get("date", "").startswith(str(year))]
    
    if declared is not None:
        guso_concerts = [c for c in guso_concerts if c.get("guso_declared") == declared]
    
    # Sort by date descending
    guso_concerts.sort(key=lambda x: x.get("date", ""), reverse=True)
    
    return guso_concerts


@router.patch("/musicians/me/guso/concerts/{concert_id}/declare")
async def mark_concert_as_declared(
    concert_id: str,
    request: Request, current_user: dict = Depends(get_current_user)
):
    """Mark a GUSO concert as declared"""
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can update concerts")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    concerts = musician.get("concerts", [])
    concert_index = next((i for i, c in enumerate(concerts) if c.get("id") == concert_id), None)
    
    if concert_index is None:
        raise HTTPException(status_code=404, detail="Concert not found")
    
    if not concerts[concert_index].get("is_guso"):
        raise HTTPException(status_code=400, detail="This concert is not marked as GUSO")
    
    # Mark as declared
    concerts[concert_index]["guso_declared"] = True
    
    # Save
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"concerts": concerts}}
    )
    
    return {"message": "Concert marked as declared", "concert": concerts[concert_index]}







@router.put("/musicians/me/concerts/{concert_id}/guso-declaration")
async def update_concert_guso_declaration(
    concert_id: str,
    data: dict,
    request: Request, current_user: dict = Depends(get_current_user)
):
    """
    Update GUSO declaration status for a concert
    Body: {"is_declared": true/false}
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can update concerts")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Get is_declared from body
    is_declared = data.get("is_declared")
    if is_declared is None:
        raise HTTPException(status_code=400, detail="is_declared field is required")
    
    concerts = musician.get("concerts", [])
    concert_index = next((i for i, c in enumerate(concerts) if c.get("id") == concert_id), None)
    
    if concert_index is None:
        raise HTTPException(status_code=404, detail="Concert not found")
    
    if not concerts[concert_index].get("is_guso"):
        raise HTTPException(status_code=400, detail="This concert is not marked as GUSO")
    
    # Update declaration status
    concerts[concert_index]["guso_declared"] = bool(is_declared)
    
    # Save
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"concerts": concerts}}
    )
    
    return {
        "message": "Concert declaration status updated", 
        "concert_id": concert_id,
        "guso_declared": bool(is_declared)
    }


@router.get("/musicians/me/guso/export/csv")
async def export_guso_csv(
    request: Request,
    year: int = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Export GUSO data as CSV file (PRO feature)
    """
    from fastapi.responses import StreamingResponse
    import csv
    import io
    
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can export GUSO data")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required")
    
    if not year:
        year = datetime.now(timezone.utc).year
    
    concerts = __import__("utils.concert_sync", fromlist=["x"]).accountable(__import__("utils.concert_sync", fromlist=["x"]).enrich_all(musician.get("concerts", []), musician))  # Build 320d + 323
    guso_concerts = [
        c for c in concerts 
        if c.get("is_guso") and c.get("date", "").startswith(str(year))
    ]
    
    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        "Date", "Établissement", "Ville", "Type Cachet", "Heures France Travail", "Cachet (€)", 
        "Type Contrat", "Statut Paiement", "Déclaré GUSO", "Notes"
    ])
    
    # Data
    for concert in guso_concerts:
        cachet_type = concert.get("cachet_type", "")
        hours = calculate_concert_hours_official(concert)
        
        writer.writerow([
            concert.get("date", ""),
            concert.get("venue_name", ""),
            concert.get("city", ""),
            cachet_type.capitalize() if cachet_type else "Non spécifié",
            hours,
            concert.get("cachet", ""),
            concert.get("guso_contract_type", ""),
            concert.get("payment_status", ""),
            "Oui" if concert.get("guso_declared") else "Non",
            concert.get("notes", "")
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=guso_{year}.csv"
        }
    )


# ============================================================================
# INVOICE/FILE UPLOADS
# ============================================================================

@router.post("/musicians/me/concerts/{concert_id}/upload-invoice")
async def upload_invoice(
    concert_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload invoice for a concert (PRO feature)
    Allowed formats: PDF, JPEG, PNG, WebP
    Max size: 5MB
    """
    from fastapi import UploadFile, File
    from utils.storage import put_object, validate_file, generate_storage_path
    
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can upload invoices")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required")
    
    # Find concert
    concerts = musician.get("concerts", [])
    concert_index = next((i for i, c in enumerate(concerts) if c.get("id") == concert_id), None)
    
    if concert_index is None:
        raise HTTPException(status_code=404, detail="Concert not found")
    
    # Read file content
    content = await file.read()
    content_type = file.content_type or "application/octet-stream"
    
    # Validate file
    is_valid, error_msg = validate_file(content, content_type, file.filename)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Generate unique file ID and path
    file_id = str(uuid.uuid4())
    extension = file.filename.split(".")[-1].lower() if "." in file.filename else "bin"
    storage_path = generate_storage_path(current_user["id"], file_id, extension)
    
    try:
        # Upload to storage
        result = put_object(storage_path, content, content_type)
        
        # Update concert with invoice info
        concerts[concert_index]["invoice_url"] = storage_path
        concerts[concert_index]["invoice_filename"] = file.filename
        concerts[concert_index]["invoice_uploaded_at"] = datetime.now(timezone.utc).isoformat()
        
        # Save to database
        await db.musicians.update_one(
            {"user_id": current_user["id"]},
            {"$set": {"concerts": concerts}}
        )
        
        return {
            "message": "Invoice uploaded successfully",
            "file_id": file_id,
            "storage_path": result["path"],
            "filename": file.filename,
            "size": result["size"]
        }
    
    except Exception as e:
        logger.error(f"Failed to upload invoice: {e}")
        raise HTTPException(status_code=500, detail="Erreur interne du serveur")


@router.get("/musicians/me/concerts/{concert_id}/invoice")
async def get_invoice(
    concert_id: str,
    request: Request, current_user: dict = Depends(get_current_user)
):
    """
    Download/view invoice for a concert
    """
    from fastapi.responses import Response
    from utils.storage import get_object
    
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can view invoices")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Find concert
    concert = next((c for c in musician.get("concerts", []) if c.get("id") == concert_id), None)
    
    if not concert:
        raise HTTPException(status_code=404, detail="Concert not found")
    
    if not concert.get("invoice_url"):
        raise HTTPException(status_code=404, detail="No invoice uploaded for this concert")
    
    try:
        # Get file from storage
        # Build 308 — facture déposée par l'établissement (/api/files/…) ou par l'artiste
        from utils.storage import read_stored_file
        import mimetypes
        url = concert["invoice_url"]
        content = read_stored_file(url)
        if content is not None:
            content_type = mimetypes.guess_type(url.split("?")[0])[0] or "application/pdf"
        else:
            content, content_type = get_object(url)
        return Response(
            content=content,
            media_type=content_type,
            headers={
                "Content-Disposition": f'inline; filename="{concert.get("invoice_filename", "facture.pdf")}"',
                "Cache-Control": "private, no-store",
            }
        )
    
    except Exception as e:
        logger.error(f"Failed to retrieve invoice: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve invoice")


@router.delete("/musicians/me/concerts/{concert_id}/invoice")
async def delete_invoice(
    concert_id: str,
    request: Request, current_user: dict = Depends(get_current_user)
):
    """
    Delete invoice for a concert (soft delete - removes reference from DB)
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can delete invoices")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Find concert
    concerts = musician.get("concerts", [])
    concert_index = next((i for i, c in enumerate(concerts) if c.get("id") == concert_id), None)
    
    if concert_index is None:
        raise HTTPException(status_code=404, detail="Concert not found")
    
    if not concerts[concert_index].get("invoice_url"):
        raise HTTPException(status_code=404, detail="No invoice to delete")
    
    # Remove invoice reference (soft delete)
    concerts[concert_index]["invoice_url"] = None
    concerts[concert_index]["invoice_filename"] = None
    concerts[concert_index]["invoice_uploaded_at"] = None
    
    # Save to database
    await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"concerts": concerts}}
    )
    
    return {"message": "Invoice deleted successfully"}


# ============================================================================
# ANALYTICS PRO
# ============================================================================

@router.get("/musicians/me/analytics")
async def get_analytics(
    request: Request,
    year: int = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Get advanced analytics for PRO musicians
    Returns: revenue trends, performance metrics, comparisons
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can access analytics")
    
    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")
    
    # Check PRO subscription
    if musician.get("subscription_tier") != "pro":
        raise HTTPException(status_code=403, detail="PRO subscription required for analytics")
    
    if not year:
        year = datetime.now(timezone.utc).year
    
    from utils.concert_sync import accountable, enrich_all
    concerts = accountable(enrich_all(musician.get("concerts", []), musician))  # Build 323 — toutes les soirées (DJ, animations, spectacles)
    
    # Filter concerts by year
    year_concerts = [c for c in concerts if c.get("date", "").startswith(str(year))]
    paid_concerts = [c for c in year_concerts if c.get("payment_status") == "paid"]
    by_kind = {}
    for c in year_concerts:
        k = by_kind.setdefault(c["event_kind"], {"event_kind": c["event_kind"], "events": 0, "paid_events": 0, "revenue": 0.0})
        k["events"] += 1
        if c.get("payment_status") == "paid":
            k["paid_events"] += 1
            k["revenue"] = round(k["revenue"] + (c.get("cachet") or 0), 2)
    
    # Calculate monthly revenue
    monthly_revenue = {}
    monthly_concerts = {}
    for month in range(1, 13):
        month_str = f"{year}-{month:02d}"
        month_concerts_list = [c for c in paid_concerts if c.get("date", "").startswith(month_str)]
        monthly_revenue[month] = sum(c.get("cachet", 0) for c in month_concerts_list if c.get("cachet"))
        monthly_concerts[month] = len(month_concerts_list)
    
    # Calculate total revenue
    total_revenue = sum(monthly_revenue.values())
    total_concerts = len(paid_concerts)
    
    # Calculate average, min, max cachet
    cachets = [c.get("cachet") for c in paid_concerts if c.get("cachet")]
    avg_cachet = sum(cachets) / len(cachets) if cachets else 0
    min_cachet = min(cachets) if cachets else 0
    max_cachet = max(cachets) if cachets else 0
    
    # Top cities
    city_stats = {}
    for concert in paid_concerts:
        city = concert.get("city")
        if city:
            if city not in city_stats:
                city_stats[city] = {"count": 0, "revenue": 0}
            city_stats[city]["count"] += 1
            city_stats[city]["revenue"] += concert.get("cachet", 0)
    
    top_cities = sorted(
        [{"city": k, "concerts": v["count"], "revenue": v["revenue"]} for k, v in city_stats.items()],
        key=lambda x: x["revenue"],
        reverse=True
    )[:5]
    
    # Top venues
    venue_stats = {}
    for concert in paid_concerts:
        venue = concert.get("venue_name")
        if venue:
            if venue not in venue_stats:
                venue_stats[venue] = {"count": 0, "revenue": 0}
            venue_stats[venue]["count"] += 1
            venue_stats[venue]["revenue"] += concert.get("cachet", 0)
    
    top_venues = sorted(
        [{"venue": k, "concerts": v["count"], "revenue": v["revenue"]} for k, v in venue_stats.items()],
        key=lambda x: x["revenue"],
        reverse=True
    )[:5]
    
    # Calculate growth rate (compare with previous year)
    previous_year = year - 1
    previous_year_concerts = [c for c in concerts if c.get("date", "").startswith(str(previous_year))]
    previous_paid = [c for c in previous_year_concerts if c.get("payment_status") == "paid"]
    previous_revenue = sum(c.get("cachet", 0) for c in previous_paid if c.get("cachet"))
    
    growth_rate = 0
    if previous_revenue > 0:
        growth_rate = ((total_revenue - previous_revenue) / previous_revenue) * 100
    
    # Get average stats from other PRO musicians for comparison
    all_pro_musicians = await db.musicians.find(
        {
            "subscription_tier": "pro",
            "user_id": {"$ne": current_user["id"]}  # Exclude current user
        },
        {"_id": 0, "concerts": 1}
    ).to_list(1000)
    
    # Calculate industry average
    all_year_concerts = []
    for m in all_pro_musicians:
        m_concerts = [c for c in m.get("concerts", []) if c.get("date", "").startswith(str(year)) and c.get("payment_status") == "paid"]
        all_year_concerts.extend(m_concerts)
    
    industry_avg_revenue = 0
    industry_avg_concerts = 0
    industry_avg_cachet = 0
    
    if all_year_concerts:
        industry_revenues = [c.get("cachet", 0) for c in all_year_concerts if c.get("cachet")]
        industry_avg_revenue = sum(industry_revenues) / len(all_pro_musicians) if all_pro_musicians else 0
        industry_avg_concerts = len(all_year_concerts) / len(all_pro_musicians) if all_pro_musicians else 0
        industry_avg_cachet = sum(industry_revenues) / len(industry_revenues) if industry_revenues else 0
    
    # Performance vs industry
    revenue_vs_industry = ((total_revenue - industry_avg_revenue) / industry_avg_revenue * 100) if industry_avg_revenue > 0 else 0
    concerts_vs_industry = ((total_concerts - industry_avg_concerts) / industry_avg_concerts * 100) if industry_avg_concerts > 0 else 0
    cachet_vs_industry = ((avg_cachet - industry_avg_cachet) / industry_avg_cachet * 100) if industry_avg_cachet > 0 else 0
    
    return {
        "year": year,
        "summary": {
            "total_revenue": round(total_revenue, 2),
            "total_concerts": total_concerts,
            "paid_events": total_concerts,  # Build 323b — soirées payées, tous types
            "total_events": len(year_concerts),  # Build 323b — toutes les soirées de l'année, tous types
            "avg_cachet": round(avg_cachet, 2),
            "min_cachet": round(min_cachet, 2),
            "max_cachet": round(max_cachet, 2),
            "growth_rate": round(growth_rate, 2)
        },
        "monthly_data": [
            {
                "month": month,
                "month_name": datetime(year, month, 1).strftime("%b"),
                "revenue": round(monthly_revenue[month], 2),
                "concerts": monthly_concerts[month]
            }
            for month in range(1, 13)
        ],
        "top_cities": top_cities,
        "top_venues": top_venues,
        "by_event_kind": sorted(by_kind.values(), key=lambda x: -x["events"]),  # Build 323
        "total_events": len(year_concerts),
        "venues_count": len({c.get("venue_id") or c.get("venue_name") for c in year_concerts if c.get("venue_id") or c.get("venue_name")}),
        "industry_comparison": {
            "avg_revenue": round(industry_avg_revenue, 2),
            "avg_concerts": round(industry_avg_concerts, 2),
            "avg_cachet": round(industry_avg_cachet, 2),
            "revenue_vs_industry": round(revenue_vs_industry, 2),
            "concerts_vs_industry": round(concerts_vs_industry, 2),
            "cachet_vs_industry": round(cachet_vs_industry, 2)
        }
    }



@router.post("/musicians/contact-band")
async def contact_band(
    band_id: str,
    band_name: str,
    subject: str,
    content: str,
    request: Request, current_user: dict = Depends(get_current_user)
):
    """
    Permet à un musicien de contacter un groupe via email
    """
    if current_user["role"] != "musician":
        raise HTTPException(status_code=403, detail="Only musicians can contact bands")
    
    # Récupérer les informations du groupe
    band = await db.bands.find_one({"id": band_id}, {"_id": 0})
    if not band:
        raise HTTPException(status_code=404, detail="Band not found")
    
    # Récupérer le profil de l'expéditeur
    sender = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not sender:
        raise HTTPException(status_code=404, detail="Sender profile not found")
    
    # Récupérer l'admin du groupe
    admin_user = await db.users.find_one({"id": band.get("admin_id")}, {"_id": 0})
    if not admin_user:
        # Essayer avec le leader_id
        leader = await db.musicians.find_one({"id": band.get("leader_id")}, {"_id": 0})
        if leader:
            admin_user = await db.users.find_one({"id": leader.get("user_id")}, {"_id": 0})
    
    if not admin_user:
        raise HTTPException(status_code=404, detail="Band admin not found")
    
    # Envoyer l'email à l'admin du groupe
    try:
        from utils.email import send_email, SENDER_EMAIL
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #0f0f0f; color: #ffffff;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #0f0f0f;">
        <tr>
            <td align="center" style="padding: 40px 20px;">
                <table width="600" cellpadding="0" cellspacing="0" style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); border-radius: 16px; overflow: hidden; border: 1px solid rgba(56, 189, 248, 0.2);">
                    
                    <!-- Header -->
                    <tr>
                        <td style="padding: 40px 40px 30px; text-align: center; background: linear-gradient(135deg, rgba(56, 189, 248, 0.1) 0%, rgba(147, 51, 234, 0.1) 100%);">
                            <img src="https://jamconnexion.com/email/logo-jamconnexion.png" width="96" height="96" alt="Jam Connexion" style="display:block;margin:0 auto 14px;border-radius:50%;border:0;">
                            <h1 style="margin: 0; font-size: 28px; font-weight: 700; color: #38bdf8;">
                                💬 Nouveau message pour {band_name}
                            </h1>
                        </td>
                    </tr>
                    
                    <!-- Content -->
                    <tr>
                        <td style="padding: 40px;">
                            <div style="background-color: rgba(56, 189, 248, 0.1); border-radius: 8px; border: 1px solid rgba(56, 189, 248, 0.2); padding: 20px; margin-bottom: 20px;">
                                <p style="margin: 0 0 10px; font-size: 14px; color: #94a3b8;">
                                    <strong>De :</strong> {sender.get('pseudo', 'Un musicien')}
                                </p>
                                <p style="margin: 0; font-size: 14px; color: #94a3b8;">
                                    <strong>Objet :</strong> {subject}
                                </p>
                            </div>
                            
                            <div style="background-color: rgba(0, 0, 0, 0.3); border-radius: 8px; padding: 20px; margin-bottom: 20px;">
                                <p style="margin: 0; font-size: 15px; line-height: 1.6; color: #cbd5e1; white-space: pre-wrap;">
{content}
                                </p>
                            </div>
                            
                            <p style="margin: 0; font-size: 14px; color: #94a3b8; text-align: center;">
                                Pour répondre, connectez-vous sur <a href="https://jamconnexion.com" style="color: #38bdf8; text-decoration: none;">Jam Connexion</a>
                            </p>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="padding: 30px 40px; text-align: center; background-color: rgba(0, 0, 0, 0.3); border-top: 1px solid rgba(56, 189, 248, 0.2);">
                            <p style="margin: 0; font-size: 12px; color: #64748b;">
                                © 2026 Jam Connexion. Tous droits réservés.
                            </p>
                        </td>
                    </tr>
                    
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
        """
        
        success = await send_email(
            to_email=admin_user["email"],
            subject=f"Message de {sender.get('pseudo', 'un musicien')} - {subject}",
            html_content=html_content,
            from_email=f"Jam Connexion <{SENDER_EMAIL}>"
        )
        
        if success:
            logger.info(f"Contact email sent to band {band_name} admin {admin_user['email']}")
            return {"success": True, "message": "Message envoyé avec succès"}
        else:
            raise HTTPException(status_code=500, detail="Failed to send email")
            
    except Exception as e:
        logger.error(f"Failed to send contact email: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to send message")


# =============================================================================
# Build 214 — Sync mobile : Notification preferences pour MUSICIENS
# Miroir de /api/venues/me/notification-preferences (voir routes/venues.py).
# Whitelist finale mobile-web (7 clés), tous à `True` par défaut.
# =============================================================================
MUSICIAN_NOTIFICATION_KEYS = [
    "new_messages",             # Nouveaux messages
    "friend_requests",          # Demandes d'amis
    "badges_unlocked",          # Badges débloqués
    "upcoming_events",          # Rappels événements à venir
    "application_response",     # Accept/reject/reset/cancelled_by_venue (regroupé)
    "new_event_match",          # Nouveau bœuf/concert dans ma ville
    "subscription_expiring",    # Fin d'essai / abo (Musicien PRO)
    "plateaus",                 # Build 227 — invitations / réponses / demandes plateaux
]
_MUSICIAN_DEFAULT_PREFS = {k: True for k in MUSICIAN_NOTIFICATION_KEYS}


@router.get("/musicians/me/notification-preferences")
async def get_musician_notification_preferences(current_user: dict = Depends(get_current_user)):
    """Get musician's notification preferences (returns defaults if never saved)."""
    if current_user.get("role") != "musician":
        raise HTTPException(status_code=403, detail="Accès réservé aux musiciens")

    # Projection avec `id` pour éviter le piège "doc vide → falsy → 404"
    # quand le champ notification_preferences n'a jamais été initialisé.
    musician = await db.musicians.find_one(
        {"user_id": current_user["id"]},
        {"_id": 0, "id": 1, "notification_preferences": 1},
    )
    if musician is None:
        raise HTTPException(status_code=404, detail="Profil musicien introuvable")

    stored = musician.get("notification_preferences") or {}
    # Merge défauts + whitelist stricte (compat avec ajouts futurs de clés)
    prefs = {k: bool(stored.get(k, True)) for k in MUSICIAN_NOTIFICATION_KEYS}
    return {"notification_preferences": prefs}


@router.put("/musicians/me/notification-preferences")
async def update_musician_notification_preferences(
    preferences: dict,
    current_user: dict = Depends(get_current_user),
):
    """Replace musician's notification preferences (venue-style : whitelist stricte, PUT complet)."""
    if current_user.get("role") != "musician":
        raise HTTPException(status_code=403, detail="Accès réservé aux musiciens")

    notification_preferences = {}
    for key in MUSICIAN_NOTIFICATION_KEYS:
        if key in (preferences or {}):
            notification_preferences[key] = bool(preferences[key])

    result = await db.musicians.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"notification_preferences": notification_preferences}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Profil musicien introuvable")

    logger.info(f"✅ Notification preferences updated for musician {current_user['id']}")
    return {
        "message": "Préférences de notifications mises à jour",
        "notification_preferences": notification_preferences,
    }


# =============================================================================
# Build 215 (sync mobile) — PATCH partial /musicians/me (26 champs whitelistés).
# Résout le silent-fail des PUT complets pour les clients qui n'envoient que quelques champs.
# Le PUT existant est conservé (avec sa protection anti-écrasement).
# =============================================================================
_MUSICIAN_PATCH_WHITELIST = {
    # Identité
    "pseudo", "bio", "age", "artist_type", "spectacle_genres",
    # Localisation
    "city", "postal_code", "department", "region", "latitude", "longitude",
    # Contact
    "phone", "phone_public",
    # Build 302 — date de naissance (une seule fois)
    "birth_date",
    # GUSO
    "guso_number", "is_guso_member",
    # Musical
    "instruments", "music_styles",
    # Photos
    "profile_image", "banner_image",
    # Réseaux sociaux
    "facebook", "instagram", "youtube", "website", "bandcamp",
    # Groupes/projets (tableau imbriqué complet)
    "bands",
}


@router.patch("/musicians/me", response_model=MusicianProfileResponse)
async def patch_my_musician_profile(payload: dict, current_user: dict = Depends(get_current_user)):
    """Partial update d'un profil musicien (rôle musician uniquement)."""
    if current_user.get("role") != "musician":
        raise HTTPException(status_code=403, detail="Only musician accounts can update this profile")

    musician = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Musician profile not found")

    updates = {k: v for k, v in (payload or {}).items() if k in _MUSICIAN_PATCH_WHITELIST}
    gusotouched = "guso_number" in updates
    from utils.guso_vault import intercept_profile_write, own_guso_number
    await intercept_profile_write(db, musician, current_user, updates)  # Assistant GUSO — coffre privé
    member_band_ids = set()
    if isinstance(updates.get("bands"), list):
        from utils.band_admin import protect_member_bands
        updates["bands"], member_band_ids = await protect_member_bands(db, musician, current_user["id"], updates["bands"])
    from utils.age import apply_private_fields, age_info
    touched = await apply_private_fields(db, current_user, updates)
    if "artist_type" in updates:
        from utils.artist_categories import normalize_artist_type
        updates["artist_type"] = normalize_artist_type(updates["artist_type"])
    if "spectacle_genres" in updates:
        from utils.artist_categories import normalize_spectacle_genres
        updates["spectacle_genres"] = normalize_spectacle_genres(updates["spectacle_genres"])
    if not updates and not touched and not gusotouched:
        raise HTTPException(status_code=400, detail="No updatable field provided")

    # Normalisation légère des URL d'images (mêmes conventions que le PUT)
    try:
        from utils.db import normalize_image_url
        for k in ("profile_image", "banner_image"):
            if k in updates and updates[k]:
                updates[k] = normalize_image_url(updates[k])
    except Exception:
        pass

    if updates.get("city"):
        from utils.geocoding import normalize_location
        loc = {k: updates.get(k) if k in updates else musician.get(k) for k in ("city", "postal_code", "department")}
        await normalize_location(loc)
        for k in ("postal_code", "department", "department_name", "region", "latitude", "longitude"):
            if k in loc:
                updates[k] = loc[k]

    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    await db.musicians.update_one({"user_id": current_user["id"]}, {"$set": updates})
    if isinstance(updates.get("bands"), list):
        from utils.band_names import sync_band_name
        for b in updates["bands"]:
            if isinstance(b, dict) and (b.get("id") or b.get("band_id")) and (b.get("id") or b.get("band_id")) not in member_band_ids:
                await sync_band_name(db, b.get("id") or b.get("band_id"), b.get("name"))
        from utils.band_admin import sync_admin_bands
        await sync_admin_bands(db, musician, updates["bands"], member_band_ids, current_user["id"])

    updated = await db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0})
    updated.setdefault("bands", [])
    updated.setdefault("concerts", [])
    updated.setdefault("upcoming_concerts", [])
    from utils.band_admin import annotate_bands
    await annotate_bands(db, updated, current_user["id"])
    updated["guso_number"] = await own_guso_number(db, current_user["id"])
    return MusicianProfileResponse(**{**updated, **await age_info(db, current_user["id"])})
