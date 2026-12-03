"""Build 246 — Annonces matos (vente / recherche), 6 mois en ligne, sans photos."""
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

import routes.planning as planning
from routes.planning import get_current_user

router = APIRouter()

TYPES = {"sell", "search"}
CATEGORIES = {"instrument", "sound", "light", "pedal"}
PRICE_MODES = {"fixed", "negotiable", "none"}
CONDITIONS = {"new", "very_good", "good", "to_repair"}
FIELDS = ("type", "category", "subcategory", "subcategory_other", "title", "description",
          "price", "price_mode", "condition", "country", "region", "department", "city")
LIFETIME = timedelta(days=180)


def _err(code: str, message: str, status: int = 400):
    raise HTTPException(status_code=status, detail={"code": code, "message": message})


def _clean(data: dict) -> dict:
    from utils.france_departments import department_code, department_info
    d = {k: data.get(k) for k in FIELDS}
    for k in ("subcategory", "subcategory_other", "title", "description", "country", "region", "department", "city"):
        d[k] = str(d[k]).strip() or None if d[k] is not None else None
    if d["type"] not in TYPES:
        _err("INVALID_TYPE", "Type d'annonce invalide (sell ou search)")
    if d["category"] not in CATEGORIES:
        _err("INVALID_CATEGORY", "Catégorie invalide")
    if not d["subcategory"]:
        _err("SUBCATEGORY_REQUIRED", "Sous-catégorie obligatoire")
    if d["subcategory"] == "Autre":
        if not d["subcategory_other"]:
            _err("SUBCATEGORY_OTHER_REQUIRED", "Précisez la sous-catégorie « Autre »")
    else:
        d["subcategory_other"] = None
    if not d["title"] or len(d["title"]) > 80:
        _err("INVALID_TITLE", "Le titre est obligatoire (80 caractères max)")
    if d["description"] and len(d["description"]) > 1000:
        _err("INVALID_DESCRIPTION", "La description est limitée à 1000 caractères")
    d["price_mode"] = d["price_mode"] or "none"
    if d["price_mode"] not in PRICE_MODES:
        _err("INVALID_PRICE_MODE", "Mode de prix invalide")
    if d["price_mode"] == "none":
        d["price"] = None
    else:
        try:
            d["price"] = float(d["price"])
        except (TypeError, ValueError):
            _err("INVALID_PRICE", "Prix invalide")
        if d["price"] < 0:
            _err("INVALID_PRICE", "Prix invalide")
    if d["type"] == "sell":
        if d["condition"] is not None and d["condition"] not in CONDITIONS:
            _err("INVALID_CONDITION", "État invalide")
    else:
        d["condition"] = None
    if d["department"]:
        code, _, region = department_info(d["department"])
        d["department"] = code or department_code(d["department"]) or d["department"]
        d["region"] = d["region"] or region
    d["country"] = d["country"] or "France"
    return d


async def _expire_old():
    now = datetime.now(timezone.utc).isoformat()
    await planning.db.gear_ads.update_many({"status": "active", "expires_at": {"$lt": now}}, {"$set": {"status": "expired"}})


async def _get_owned(ad_id: str, user: dict) -> dict:
    ad = await planning.db.gear_ads.find_one({"id": ad_id}, {"_id": 0})
    if not ad:
        _err("NOT_FOUND", "Annonce introuvable", 404)
    if ad["author"]["user_id"] != user["id"]:
        _err("NOT_AUTHOR", "Seul l'auteur peut modifier cette annonce", 403)
    return ad


@router.get("/gear-ads")
async def list_gear_ads(
    type: Optional[str] = None, category: Optional[str] = None, subcategory: Optional[str] = None,
    country: Optional[str] = None, region: Optional[str] = None, department: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    from utils.france_departments import department_code
    await _expire_old()
    q = {"status": "active", "expires_at": {"$gte": datetime.now(timezone.utc).isoformat()}}
    for k, v in (("type", type), ("category", category), ("subcategory", subcategory), ("country", country), ("region", region)):
        if v:
            q[k] = v
    if department:
        q["department"] = department_code(department) or department
    return await planning.db.gear_ads.find(q, {"_id": 0}).sort("created_at", -1).to_list(200)


@router.get("/gear-ads/my")
async def my_gear_ads(current_user: dict = Depends(get_current_user)):
    await _expire_old()
    return await planning.db.gear_ads.find({"author.user_id": current_user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(500)


@router.get("/gear-ads/{ad_id}")
async def get_gear_ad(ad_id: str, current_user: dict = Depends(get_current_user)):
    await _expire_old()
    ad = await planning.db.gear_ads.find_one({"id": ad_id}, {"_id": 0})
    if not ad:
        _err("NOT_FOUND", "Annonce introuvable", 404)
    return ad


@router.post("/gear-ads", status_code=201)
async def create_gear_ad(payload: dict, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "musician":
        _err("MUSICIAN_REQUIRED", "Seuls les musiciens peuvent publier une annonce", 403)
    d = _clean(payload or {})
    m = await planning.db.musicians.find_one({"user_id": current_user["id"]}, {"_id": 0, "pseudo": 1, "profile_image": 1}) or {}
    now = datetime.now(timezone.utc)
    ad = {
        "id": str(uuid.uuid4()), **d, "status": "active",
        "created_at": now.isoformat(), "updated_at": now.isoformat(), "expires_at": (now + LIFETIME).isoformat(),
        "author": {"user_id": current_user["id"], "name": m.get("pseudo") or current_user.get("name"), "profile_image": m.get("profile_image")},
    }
    await planning.db.gear_ads.insert_one(ad)
    ad.pop("_id", None)
    return ad


@router.put("/gear-ads/{ad_id}")
async def update_gear_ad(ad_id: str, payload: dict, current_user: dict = Depends(get_current_user)):
    ad = await _get_owned(ad_id, current_user)
    d = _clean({**{k: ad.get(k) for k in FIELDS}, **{k: v for k, v in (payload or {}).items() if k in FIELDS}})
    d["updated_at"] = datetime.now(timezone.utc).isoformat()
    await planning.db.gear_ads.update_one({"id": ad_id}, {"$set": d})
    return await planning.db.gear_ads.find_one({"id": ad_id}, {"_id": 0})


@router.delete("/gear-ads/{ad_id}")
async def delete_gear_ad(ad_id: str, current_user: dict = Depends(get_current_user)):
    await _get_owned(ad_id, current_user)
    await planning.db.gear_ads.delete_one({"id": ad_id, "author.user_id": current_user["id"]})
    return {"message": "Annonce supprimée"}


@router.post("/gear-ads/{ad_id}/sold")
async def mark_gear_ad_sold(ad_id: str, current_user: dict = Depends(get_current_user)):
    await _get_owned(ad_id, current_user)
    await planning.db.gear_ads.update_one({"id": ad_id}, {"$set": {"status": "sold", "updated_at": datetime.now(timezone.utc).isoformat()}})
    return await planning.db.gear_ads.find_one({"id": ad_id}, {"_id": 0})


@router.post("/gear-ads/{ad_id}/renew")
async def renew_gear_ad(ad_id: str, current_user: dict = Depends(get_current_user)):
    await _get_owned(ad_id, current_user)
    now = datetime.now(timezone.utc)
    await planning.db.gear_ads.update_one({"id": ad_id}, {"$set": {
        "status": "active", "expires_at": (now + LIFETIME).isoformat(), "updated_at": now.isoformat(),
    }})
    return await planning.db.gear_ads.find_one({"id": ad_id}, {"_id": 0})
