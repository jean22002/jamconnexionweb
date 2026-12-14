"""Build 274 — Annonces « Musiciens dispo » : musiciens cherchant à intégrer une formation, 6 mois en ligne."""
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

import routes.planning as planning
from routes.planning import get_current_user

router = APIRouter()

PROFILES = [
    "Chanteur", "Chanteuse", "Choriste", "Rappeur / Rappeuse", "Beatboxer",
    "Guitariste", "Guitariste acoustique", "Guitariste électrique", "Bassiste", "Contrebassiste",
    "Batteur", "Percussionniste", "Pianiste", "Claviériste", "Organiste",
    "Saxophoniste", "Trompettiste", "Tromboniste", "Tubiste", "Violoniste", "Altiste", "Violoncelliste",
    "Flûtiste", "Clarinettiste", "Harmoniciste", "Accordéoniste", "Harpiste",
    "Banjoïste", "Mandoliniste", "Ukuléliste", "DJ", "Producteur / MAO", "Autre",
]
JOIN_TYPES = {"duo": "Duo", "trio": "Trio", "quartet": "Quartet", "quintet": "Quintet",
              "band": "Groupe (5 et +)", "orchestra": "Orchestre / Big band", "any": "Peu importe"}
LEVELS = {"beginner": "Débutant", "intermediate": "Intermédiaire", "advanced": "Avancé", "pro": "Professionnel"}
FIELDS = ("profile", "profile_other", "join_types", "styles", "level", "title", "description",
          "country", "region", "department", "city")
LIFETIME = timedelta(days=180)


def _err(code: str, message: str, status: int = 400):
    raise HTTPException(status_code=status, detail={"code": code, "message": message})


def _clean(data: dict) -> dict:
    from utils.france_departments import department_code, department_info
    d = {k: data.get(k) for k in FIELDS}
    for k in ("profile", "profile_other", "level", "title", "description", "country", "region", "department", "city"):
        d[k] = (str(d[k]).strip() or None) if d[k] is not None else None
    if d["profile"] not in PROFILES:
        _err("INVALID_PROFILE", "Profil musical invalide")
    if d["profile"] == "Autre":
        if not d["profile_other"]:
            _err("PROFILE_OTHER_REQUIRED", "Précisez votre profil « Autre »")
    else:
        d["profile_other"] = None
    if not isinstance(d["join_types"] or [], list) or not isinstance(d["styles"] or [], list):
        _err("INVALID_LIST", "join_types et styles doivent être des listes")
    d["join_types"] = [j for j in (d["join_types"] or []) if j in JOIN_TYPES]
    if not d["join_types"]:
        _err("JOIN_TYPE_REQUIRED", "Indiquez quel type de formation vous cherchez à intégrer")
    d["styles"] = [str(s).strip() for s in (d["styles"] or []) if str(s).strip()][:5]
    if not d["styles"]:
        _err("STYLE_REQUIRED", "Choisissez au moins un style (5 max)")
    if d["level"] and d["level"] not in LEVELS:
        _err("INVALID_LEVEL", "Niveau invalide")
    if not d["title"] or len(d["title"]) > 80:
        _err("INVALID_TITLE", "Le titre est obligatoire (80 caractères max)")
    if d["description"] and len(d["description"]) > 1000:
        _err("INVALID_DESCRIPTION", "La description est limitée à 1000 caractères")
    if not d["department"]:
        _err("DEPARTMENT_REQUIRED", "Le département est obligatoire")
    code, _, region = department_info(d["department"])
    code = code or department_code(d["department"])
    if not code:
        _err("INVALID_DEPARTMENT", "Département inconnu")
    d["department"] = code
    d["region"] = region or d["region"]
    d["country"] = d["country"] or "France"
    return d


async def _expire_old():
    now = datetime.now(timezone.utc).isoformat()
    await planning.db.musician_ads.update_many({"status": "active", "expires_at": {"$lt": now}}, {"$set": {"status": "expired"}})


async def _get_owned(ad_id: str, user: dict) -> dict:
    ad = await planning.db.musician_ads.find_one({"id": ad_id}, {"_id": 0})
    if not ad:
        _err("NOT_FOUND", "Annonce introuvable", 404)
    if ad["author"]["user_id"] != user["id"]:
        _err("NOT_AUTHOR", "Seul l'auteur peut modifier cette annonce", 403)
    return ad


@router.get("/musician-ads/options")
async def musician_ads_options():
    return {"profiles": PROFILES, "join_types": JOIN_TYPES, "levels": LEVELS, "lifetime_days": LIFETIME.days}


@router.get("/musician-ads")
async def list_musician_ads(
    profile: Optional[str] = None, join_type: Optional[str] = None, style: Optional[str] = None,
    country: Optional[str] = None, region: Optional[str] = None, department: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    from utils.france_departments import department_code
    await _expire_old()
    q = {"status": "active", "expires_at": {"$gte": datetime.now(timezone.utc).isoformat()}}
    for k, v in (("profile", profile), ("country", country), ("region", region)):
        if v:
            q[k] = v
    if join_type:
        q["join_types"] = {"$in": [join_type, "any"]}
    if style:
        q["styles"] = style
    if department:
        q["department"] = department_code(department) or department
    return await planning.db.musician_ads.find(q, {"_id": 0}).sort("created_at", -1).to_list(200)


@router.get("/musician-ads/my")
async def my_musician_ads(current_user: dict = Depends(get_current_user)):
    await _expire_old()
    return await planning.db.musician_ads.find({"author.user_id": current_user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)


@router.get("/musician-ads/{ad_id}")
async def get_musician_ad(ad_id: str, current_user: dict = Depends(get_current_user)):
    await _expire_old()
    ad = await planning.db.musician_ads.find_one({"id": ad_id}, {"_id": 0})
    if not ad:
        _err("NOT_FOUND", "Annonce introuvable", 404)
    return ad


@router.post("/musician-ads", status_code=201)
async def create_musician_ad(payload: dict, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "musician":
        _err("MUSICIAN_REQUIRED", "Seuls les musiciens peuvent publier une annonce", 403)
    d = _clean(payload or {})
    m = await planning.db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0, "id": 1, "pseudo": 1, "profile_image": 1}) or {}
    now = datetime.now(timezone.utc)
    ad = {
        "id": str(uuid.uuid4()), **d, "status": "active",
        "created_at": now.isoformat(), "updated_at": now.isoformat(), "expires_at": (now + LIFETIME).isoformat(),
        "author": {"user_id": current_user["id"], "musician_id": m.get("id"),
                   "name": m.get("pseudo") or current_user.get("name"), "profile_image": m.get("profile_image")},
    }
    await planning.db.musician_ads.insert_one(ad)
    ad.pop("_id", None)
    return ad


@router.put("/musician-ads/{ad_id}")
async def update_musician_ad(ad_id: str, payload: dict, current_user: dict = Depends(get_current_user)):
    ad = await _get_owned(ad_id, current_user)
    d = _clean({**{k: ad.get(k) for k in FIELDS}, **{k: v for k, v in (payload or {}).items() if k in FIELDS}})
    d["updated_at"] = datetime.now(timezone.utc).isoformat()
    await planning.db.musician_ads.update_one({"id": ad_id}, {"$set": d})
    return await planning.db.musician_ads.find_one({"id": ad_id}, {"_id": 0})


@router.delete("/musician-ads/{ad_id}")
async def delete_musician_ad(ad_id: str, current_user: dict = Depends(get_current_user)):
    await _get_owned(ad_id, current_user)
    await planning.db.musician_ads.delete_one({"id": ad_id, "author.user_id": current_user["id"]})
    return {"message": "Annonce supprimée"}


@router.post("/musician-ads/{ad_id}/found")
async def mark_musician_ad_found(ad_id: str, current_user: dict = Depends(get_current_user)):
    await _get_owned(ad_id, current_user)
    await planning.db.musician_ads.update_one({"id": ad_id}, {"$set": {"status": "found", "updated_at": datetime.now(timezone.utc).isoformat()}})
    return await planning.db.musician_ads.find_one({"id": ad_id}, {"_id": 0})


@router.post("/musician-ads/{ad_id}/renew")
async def renew_musician_ad(ad_id: str, current_user: dict = Depends(get_current_user)):
    await _get_owned(ad_id, current_user)
    now = datetime.now(timezone.utc)
    await planning.db.musician_ads.update_one({"id": ad_id}, {"$set": {
        "status": "active", "expires_at": (now + LIFETIME).isoformat(), "updated_at": now.isoformat(),
    }})
    return await planning.db.musician_ads.find_one({"id": ad_id}, {"_id": 0})
