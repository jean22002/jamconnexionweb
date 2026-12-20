"""Build 320zt — événements à venir près du mélomane / musicien (sa ville d'abord, puis les alentours)."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from utils import get_current_user, haversine_distance
from utils.db import db

router = APIRouter()


class AlertSettings(BaseModel):
    enabled: bool = True
    kinds: list[str] = []
    radius: int = 30
    notification: bool = True
    email: bool = False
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


@router.get("/events/nearby")
async def nearby_events(radius: int = 30, limit: int = 10, current_user: dict = Depends(get_current_user)):
    center = await _center(current_user)
    if not center:
        return {"center": None, "events": []}
    radius = max(5, min(radius, 200))
    if current_user["role"] == "melomane":
        await db.melomanes.update_one({"user_id": current_user["id"]}, {"$set": {"nearby_radius": radius}})  # Build 320zv — rayon des alertes
    venues = {}
    async for v in db.venues.find({"latitude": {"$ne": None}, "longitude": {"$ne": None}},
                                  {"_id": 0, "id": 1, "name": 1, "city": 1, "latitude": 1, "longitude": 1}):
        d = haversine_distance(center["lat"], center["lon"], v["latitude"], v["longitude"])
        if d <= radius:
            venues[v["id"]] = {**v, "distance": d}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    city = (center.get("city") or "").strip().lower()
    events = []
    for col, label in KINDS.items():
        async for e in db[col].find({"venue_id": {"$in": list(venues)}, "date": {"$gte": today},
                                     "status": {"$nin": ["cancelled", "canceled"]}}, {"_id": 0}):
            v = venues[e["venue_id"]]
            events.append({
                "id": e.get("id"), "kind": label, "title": e.get("title") or label, "date": e.get("date"),
                "start_time": e.get("start_time"), "venue_id": v["id"], "venue_name": v.get("name") or e.get("venue_name"),
                "city": v.get("city"), "distance_km": round(v["distance"], 1),
                "in_my_city": bool(city) and (v.get("city") or "").strip().lower() == city,
            })
    events.sort(key=lambda x: (not x["in_my_city"], x["date"], x.get("start_time") or "", x["distance_km"]))
    return {"center": {"city": center.get("city"), "radius_km": radius}, "events": events[:max(1, min(limit, 30))]}


@router.get("/melomanes/me/nearby-alerts")
async def get_nearby_alerts(current_user: dict = Depends(get_current_user)):
    from utils.nearby_alert import alert_settings
    if current_user["role"] != "melomane":
        raise HTTPException(status_code=403, detail="Réservé aux mélomanes")
    m = await db.melomanes.find_one({"user_id": current_user["id"]}, {"_id": 0}) or {}
    return {**alert_settings(m), "has_city": m.get("latitude") is not None}


@router.put("/melomanes/me/nearby-alerts")
async def put_nearby_alerts(body: AlertSettings, current_user: dict = Depends(get_current_user)):
    from utils.nearby_alert import ALL_KINDS, RADII
    if current_user["role"] != "melomane":
        raise HTTPException(status_code=403, detail="Réservé aux mélomanes")
    if body.radius not in RADII:
        raise HTTPException(status_code=400, detail="Rayon : 10, 30 ou 50 km")
    cfg = {**body.model_dump(), "kinds": [k for k in body.kinds if k in ALL_KINDS]}
    await db.melomanes.update_one({"user_id": current_user["id"]}, {"$set": {"nearby_alerts": cfg}})
    return cfg
