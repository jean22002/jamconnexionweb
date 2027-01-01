"""Build 324w — compteur de visites anonyme (aucune IP ni donnée personnelle stockée)."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from middleware.rate_limit import limiter
from routes.reports import get_admin_user
from utils.db import db

router = APIRouter(tags=["Visits"])
PARIS = ZoneInfo("Europe/Paris")
BOTS = ("bot", "crawl", "spider", "slurp", "headless", "lighthouse", "preview", "facebookexternalhit")


class VisitIn(BaseModel):
    visitor_id: str = Field(min_length=8, max_length=64)
    path: str = Field(default="/", max_length=200)


@router.post("/visits")
@limiter.limit("30/hour")
async def track_visit(request: Request, body: VisitIn):
    ua = (request.headers.get("user-agent") or "").lower()
    if any(b in ua for b in BOTS):
        return {"ok": True}
    now = datetime.now(PARIS)
    await db.site_visits.insert_one({
        "v": body.visitor_id, "path": body.path.split("?")[0], "ts": datetime.now(timezone.utc).isoformat(),
        "d": now.strftime("%Y-%m-%d"), "m": now.strftime("%Y-%m"), "y": now.strftime("%Y"), "h": now.hour,
    })
    return {"ok": True}


async def _count(match: dict) -> dict:
    rows = await db.site_visits.aggregate([
        {"$match": match}, {"$group": {"_id": None, "visits": {"$sum": 1}, "visitors": {"$addToSet": "$v"}}},
        {"$project": {"_id": 0, "visits": 1, "visitors": {"$size": "$visitors"}}},
    ]).to_list(1)
    return rows[0] if rows else {"visits": 0, "visitors": 0}


async def _series(match: dict, key: str) -> dict:
    rows = await db.site_visits.aggregate([
        {"$match": match}, {"$group": {"_id": f"${key}", "visits": {"$sum": 1}, "visitors": {"$addToSet": "$v"}}},
        {"$project": {"visits": 1, "visitors": {"$size": "$visitors"}}},
    ]).to_list(400)
    return {r["_id"]: {"visits": r["visits"], "visitors": r["visitors"]} for r in rows}


@router.get("/admin/visits")
async def visit_stats(_: dict = Depends(get_admin_user)):
    now = datetime.now(PARIS)
    today, month, year = now.strftime("%Y-%m-%d"), now.strftime("%Y-%m"), now.strftime("%Y")
    last_hour = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    days = [(now - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(29, -1, -1)]
    hourly = await _series({"d": today}, "h")
    daily = await _series({"d": {"$in": days}}, "d")
    yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    months = []
    y, m = now.year, now.month
    for _ in range(12):
        months.insert(0, f"{y}-{m:02d}")
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    monthly = await _series({"m": {"$in": months}}, "m")
    empty = {"visits": 0, "visitors": 0}
    return {
        "last_hour": await _count({"ts": {"$gte": last_hour}}),
        "today": await _count({"d": today}),
        "yesterday": await _count({"d": yesterday}),
        "month": await _count({"m": month}),
        "year": await _count({"y": year}),
        "total": await _count({}),
        "hourly": [{"label": f"{h}h", **hourly.get(h, empty)} for h in range(24)],
        "daily": [{"label": d[8:10] + "/" + d[5:7], **daily.get(d, empty)} for d in days],
        "monthly": [{"label": f"{k[5:7]}/{k[:4]}", **monthly.get(k, empty)} for k in months],
    }
