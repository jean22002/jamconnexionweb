"""Build 320zv — alerte aux mélomanes quand un concert est ajouté dans leur rayon « Près de chez moi »."""
import asyncio
import logging
from datetime import datetime, timezone

from utils import haversine_distance

logger = logging.getLogger(__name__)
DEFAULT_RADIUS = 30


async def notify_nearby_melomanes(db, concert: dict) -> int:
    from routes.planning import create_notification
    if (concert.get("date") or "") < datetime.now(timezone.utc).strftime("%Y-%m-%d"):
        return 0
    venue = await db.venues.find_one({"id": concert.get("venue_id")}, {"_id": 0, "id": 1, "name": 1, "city": 1, "latitude": 1, "longitude": 1})
    if not venue or venue.get("latitude") is None or venue.get("longitude") is None:
        return 0
    subscribers = {s["subscriber_id"] async for s in db.venue_subscriptions.find({"venue_id": venue["id"]}, {"_id": 0, "subscriber_id": 1})}
    date_fr = datetime.strptime(concert["date"], "%Y-%m-%d").strftime("%d/%m")
    title = concert.get("title") or "Concert"
    sent = 0
    async for m in db.melomanes.find({"latitude": {"$ne": None}, "longitude": {"$ne": None}},
                                     {"_id": 0, "user_id": 1, "latitude": 1, "longitude": 1, "nearby_radius": 1}):
        if m["user_id"] in subscribers or not (m["latitude"] or m["longitude"]):
            continue  # les abonnés de l'établissement sont déjà prévenus
        d = haversine_distance(m["latitude"], m["longitude"], venue["latitude"], venue["longitude"])
        if d > (m.get("nearby_radius") or DEFAULT_RADIUS):
            continue
        where = f"{venue.get('name')}" + (f", {venue['city']}" if venue.get("city") else "")
        msg = f"{title} le {date_fr}" + (f" à {concert['start_time']}" if concert.get("start_time") else "") + f" — {where} ({round(d)} km)"
        try:
            await create_notification(m["user_id"], "nearby_concert", "🎶 Nouveau concert près de chez vous", msg,
                                      f"/venue/{venue['id']}", data={"venue_id": venue["id"], "concert_id": concert.get("id")})
            sent += 1
        except Exception as e:
            logger.warning(f"[nearby_alert] {m['user_id']}: {e}")
    logger.info(f"[nearby_alert] concert {concert.get('id')} : {sent} mélomane(s) prévenu(s)")
    return sent


def schedule(db, concert: dict) -> None:
    async def _run():
        try:
            await notify_nearby_melomanes(db, concert)
        except Exception as e:
            logger.error(f"[nearby_alert] {e}")
    asyncio.create_task(_run())
