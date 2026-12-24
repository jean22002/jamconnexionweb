"""Build 320zv — alerte aux mélomanes quand un concert est ajouté dans leur rayon « Près de chez moi »."""
import asyncio
import logging
from datetime import datetime, timezone

from utils import haversine_distance

logger = logging.getLogger(__name__)
DEFAULT_RADIUS = 30
RADII = (10, 30, 50)
ALL_KINDS = ["concert", "jams", "karaoke", "spectacle"]


def alert_settings(m: dict) -> dict:
    """Réglages d'alerte du mélomane (par défaut : tout activé, notification seule, 30 km)."""
    a = m.get("nearby_alerts") or {}
    radius = a.get("radius") or m.get("nearby_radius") or DEFAULT_RADIUS
    return {
        "enabled": a.get("enabled", True),
        "kinds": [k for k in a.get("kinds", ALL_KINDS) if k in ALL_KINDS],
        "radius": radius if radius in RADII else DEFAULT_RADIUS,
        "notification": a.get("notification", True),
        "email": a.get("email", False),
    }


def _email_html(alert_title: str, msg: str, link: str) -> str:
    return f"""
<h2>{alert_title}</h2>
<p>{msg}</p>
<p><a href="{link}" style="background:#d946ef;color:#fff;padding:10px 18px;border-radius:999px;text-decoration:none">Voir l'établissement</a></p>
<p style="font-size:11px;color:#888">Vous recevez cet email car vous avez activé les alertes par email. Modifiez-les dans Paramètres › Alertes près de chez moi.</p>"""


KINDS = {  # libellé, titre de l'alerte
    "concert": ("Concert", "🎶 Nouveau concert près de chez vous"),
    "jams": ("Bœuf", "🎸 Nouveau bœuf près de chez vous"),
    "karaoke": ("Karaoké", "🎤 Nouveau karaoké près de chez vous"),
    "spectacle": ("Spectacle", "🎭 Nouveau spectacle près de chez vous"),
}


async def notify_nearby_melomanes(db, concert: dict, kind: str = "concert", dates: list | None = None) -> int:
    from routes.planning import create_notification
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    dates = sorted(d for d in (dates or [concert.get("date") or ""]) if d >= today)
    if not dates:
        return 0
    label, alert_title = KINDS[kind]
    venue = await db.venues.find_one({"id": concert.get("venue_id")}, {"_id": 0, "id": 1, "name": 1, "city": 1, "latitude": 1, "longitude": 1, "is_test_account": 1})
    if venue and concert.get("event_latitude") is not None and concert.get("event_longitude") is not None:
        # Build 327 — festival : alerte autour du lieu réel de l'événement
        venue = {**venue, "latitude": concert["event_latitude"], "longitude": concert["event_longitude"], "city": concert.get("event_city") or venue.get("city")}
    if not venue or venue.get("latitude") is None or venue.get("longitude") is None:
        return 0
    subscribers = {s["subscriber_id"] async for s in db.venue_subscriptions.find({"venue_id": venue["id"]}, {"_id": 0, "subscriber_id": 1})}
    fr = [datetime.strptime(d, "%Y-%m-%d").strftime("%d/%m") for d in dates]
    when = f"le {fr[0]}" if len(fr) == 1 else f"{len(fr)} dates : " + ", ".join(fr[:4]) + ("…" if len(fr) > 4 else "")
    title = concert.get("title") or concert.get("artist_name") or label
    sent = 0
    import os
    from utils.email import send_email
    app_url = os.environ["APP_URL"].rstrip("/")
    # Build 322 — un établissement de test n'alerte que les comptes de test (et inversement)
    from utils.visibility import NOT_TEST
    test_q = NOT_TEST() and ({"is_test_account": True} if venue.get("is_test_account") else NOT_TEST())
    async for m in db.melomanes.find({"latitude": {"$ne": None}, "longitude": {"$ne": None}, **test_q},
                                     {"_id": 0, "user_id": 1, "latitude": 1, "longitude": 1, "nearby_radius": 1, "nearby_alerts": 1}):
        if m["user_id"] in subscribers or not (m["latitude"] or m["longitude"]):
            continue  # les abonnés de l'établissement sont déjà prévenus
        cfg = alert_settings(m)
        if not cfg["enabled"] or kind not in cfg["kinds"] or not (cfg["notification"] or cfg["email"]):
            continue
        d = haversine_distance(m["latitude"], m["longitude"], venue["latitude"], venue["longitude"])
        if d > cfg["radius"]:
            continue
        where = f"{venue.get('name')}" + (f", {venue['city']}" if venue.get("city") else "")
        msg = f"{title} {when}" + (f" à {concert['start_time']}" if concert.get("start_time") else "") + f" — {where} ({round(d)} km)"
        try:
            if cfg["notification"]:
                await create_notification(m["user_id"], "nearby_concert" if kind == "concert" else f"nearby_{kind}", alert_title, msg,
                                          f"/venue/{venue['id']}", data={"venue_id": venue["id"], "event_id": concert.get("id"), "kind": kind})
            if cfg["email"]:
                u = await db.users.find_one({"id": m["user_id"]}, {"_id": 0, "email": 1})
                if u and u.get("email"):
                    await send_email(u["email"], alert_title.split(" ", 1)[1], _email_html(alert_title, msg, f"{app_url}/venue/{venue['id']}"))
            sent += 1
        except Exception as e:
            logger.warning(f"[nearby_alert] {m['user_id']}: {e}")
    logger.info(f"[nearby_alert] {kind} {concert.get('id')} : {sent} mélomane(s) prévenu(s)")
    return sent


def schedule(db, concert: dict, kind: str = "concert", dates: list | None = None) -> None:
    async def _run():
        try:
            await notify_nearby_melomanes(db, concert, kind, dates)
        except Exception as e:
            logger.error(f"[nearby_alert] {e}")
    asyncio.create_task(_run())
