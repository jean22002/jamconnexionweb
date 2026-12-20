"""Build 320zt — événements à venir près du mélomane / musicien (sa ville d'abord, puis les alentours)."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from utils import get_current_user, haversine_distance
from utils.db import db
from utils.visibility import NOT_TEST

router = APIRouter()


class AlertSettings(BaseModel):
    enabled: bool = True
    kinds: list[str] = []
    radius: int = 30
    notification: bool = True
    email: bool = False
    weekend_digest: bool = True
KINDS = {"concerts": "Concert", "jams": "Bœuf", "karaoke": "Karaoké", "spectacle": "Spectacle"}


async def _center(user: dict) -> Optional[dict]:
    if user["role"] == "musician":
        p = await db.musicians.find_one({"user_id": user["id"]}, {"_id": 0}) or {}
        exp = p.get("temporary_location_expires")
        if p.get("temporary_location_enabled") and p.get("temporary_latitude") is not None and (not exp or exp > datetime.now(timezone.utc).isoformat()):
            return {"lat": p["temporary_latitude"], "lon": p["temporary_longitude"], "city": p.get("temporary_city") or p.get("city")}
    elif user["role"] == "melomane":
        p = await db.melomanes.find_one({"user_id": user["id"]}, {"_id": 0}) or {}
    else:
        return None
    if p.get("latitude") is None or p.get("longitude") is None or not (p["latitude"] or p["longitude"]):
        return None
    return {"lat": p["latitude"], "lon": p["longitude"], "city": p.get("city")}


async def events_around(center: dict, radius: float, date_from: str, date_to: Optional[str] = None, include_test: bool = False) -> list:
    """Événements à venir autour d'un point : sa ville d'abord, puis par date et distance."""
    venues = {}
    vq = {"latitude": {"$ne": None}, "longitude": {"$ne": None}, **({} if include_test else NOT_TEST())}
    async for v in db.venues.find(vq,
                                  {"_id": 0, "id": 1, "name": 1, "city": 1, "latitude": 1, "longitude": 1}):
        d = haversine_distance(center["lat"], center["lon"], v["latitude"], v["longitude"])
        if d <= radius:
            venues[v["id"]] = {**v, "distance": d}
    city = (center.get("city") or "").strip().lower()
    date_q = {"$gte": date_from, **({"$lte": date_to} if date_to else {})}
    events = []
    for col, label in KINDS.items():
        async for e in db[col].find({"venue_id": {"$in": list(venues)}, "date": date_q,
                                     "status": {"$nin": ["cancelled", "canceled"]}}, {"_id": 0}):
            v = venues[e["venue_id"]]
            events.append({
                "id": e.get("id"), "kind": label, "kind_code": "concert" if col == "concerts" else col, "title": e.get("title") or e.get("artist_name") or label, "date": e.get("date"),
                "start_time": e.get("start_time"), "venue_id": v["id"], "venue_name": v.get("name") or e.get("venue_name"),
                "city": v.get("city"), "distance_km": round(v["distance"], 1),
                "in_my_city": bool(city) and (v.get("city") or "").strip().lower() == city,
            })
    events.sort(key=lambda x: (not x["in_my_city"], x["date"], x.get("start_time") or "", x["distance_km"]))
    return events


@router.get("/events/nearby")
async def nearby_events(radius: int = 30, limit: int = 10, current_user: dict = Depends(get_current_user)):
    center = await _center(current_user)
    if not center:
        return {"center": None, "events": []}
    radius = max(5, min(radius, 200))
    if current_user["role"] == "melomane":
        await db.melomanes.update_one({"user_id": current_user["id"]}, {"$set": {"nearby_radius": radius}})  # Build 320zv — rayon des alertes
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    from utils.test_accounts import is_test_user
    events = await events_around(center, radius, today, include_test=await is_test_user(db, current_user["id"]))
    return {"center": {"city": center.get("city"), "radius_km": radius}, "events": events[:max(1, min(limit, 30))]}


@router.get("/melomanes/me/nearby-alerts")
async def get_nearby_alerts(current_user: dict = Depends(get_current_user)):
    from utils.nearby_alert import alert_settings
    if current_user["role"] != "melomane":
        raise HTTPException(status_code=403, detail="Réservé aux mélomanes")
    m = await db.melomanes.find_one({"user_id": current_user["id"]}, {"_id": 0}) or {}
    u = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "weekend_digest_opt_out": 1}) or {}
    return {**alert_settings(m), "has_city": m.get("latitude") is not None, "weekend_digest": not u.get("weekend_digest_opt_out")}


@router.put("/melomanes/me/nearby-alerts")
async def put_nearby_alerts(body: AlertSettings, current_user: dict = Depends(get_current_user)):
    from utils.nearby_alert import ALL_KINDS, RADII
    if current_user["role"] != "melomane":
        raise HTTPException(status_code=403, detail="Réservé aux mélomanes")
    if body.radius not in RADII:
        raise HTTPException(status_code=400, detail="Rayon : 10, 30 ou 50 km")
    cfg = {**body.model_dump(exclude={"weekend_digest"}), "kinds": [k for k in body.kinds if k in ALL_KINDS]}
    await db.users.update_one({"id": current_user["id"]}, {"$set": {"weekend_digest_opt_out": not body.weekend_digest}})
    await db.melomanes.update_one({"user_id": current_user["id"]}, {"$set": {"nearby_alerts": cfg}})
    return {**cfg, "weekend_digest": body.weekend_digest}


class WeekendDigestBody(BaseModel):
    enabled: bool


@router.get("/me/weekend-digest")
async def get_weekend_digest(current_user: dict = Depends(get_current_user)):
    """Build 320zz — interrupteur « Email du jeudi »."""
    u = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "weekend_digest_opt_out": 1}) or {}
    return {"enabled": not u.get("weekend_digest_opt_out")}


@router.put("/me/weekend-digest")
async def put_weekend_digest(body: WeekendDigestBody, current_user: dict = Depends(get_current_user)):
    await db.users.update_one({"id": current_user["id"]}, {"$set": {"weekend_digest_opt_out": not body.enabled}})
    return {"enabled": body.enabled}
