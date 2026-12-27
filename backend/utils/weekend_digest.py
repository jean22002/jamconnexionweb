"""Build 320zy — email du jeudi : les sorties du week-end autour des mélomanes et des musiciens (Musicien / DJ)."""
import hashlib
import html
import hmac
import logging
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)
DAYS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]


def optout_token(user_id: str) -> str:
    return hmac.new(os.environ["JWT_SECRET"].encode(), f"weekend:{user_id}".encode(), hashlib.sha256).hexdigest()[:32]


def weekend_range(today: datetime) -> tuple[str, str]:
    thursday = today + timedelta(days=(3 - today.weekday()) % 7)
    return thursday.strftime("%Y-%m-%d"), (thursday + timedelta(days=3)).strftime("%Y-%m-%d")


def _row(e: dict, app_url: str) -> str:
    d = datetime.strptime(e["date"], "%Y-%m-%d")
    where = f"{e['venue_name']} · {e['city']}" + ("" if e["in_my_city"] else f" ({round(e['distance_km'])} km)")
    return (f"<tr><td style='padding:8px 12px;white-space:nowrap'><strong>{DAYS[d.weekday()]} {d:%d/%m}</strong><br/>"
            f"<span style='color:#888'>{e.get('start_time') or ''}</span></td>"
            f"<td style='padding:8px 12px'><span style='color:#d946ef;font-size:12px'>{e['kind'].upper()}</span><br/>"
            f"<a href='{app_url}/venue/{e['venue_id']}' style='color:#111;font-weight:600'>{e['title']}</a><br/>"
            f"{_extra(e)}"
            f"<span style='color:#888'>{where}</span></td></tr>")


def _extra(e: dict) -> str:
    """Build 323g — artiste / groupe / animateur et prix d'entrée."""
    parts = []
    if e.get("performer"):
        parts.append(f"<span style='color:#0e7490'>🎤 {html.escape(e['performer'])}</span>")
    if e.get("entry_price"):
        parts.append(f"<span style='color:#555'>🎟️ Entrée : {html.escape(e['entry_price'])}</span>")
    return (" &nbsp;·&nbsp; ".join(parts) + "<br/>") if parts else ""


def _section(title: str, events: list, app_url: str) -> str:
    rows = "".join(_row(e, app_url) for e in events)
    return (f"<h3 style='margin:18px 0 6px;color:#d946ef'>{title}</h3>" if title else "") + f'<table style="border-collapse:collapse">{rows}</table>'


def _html(name: str, city: str, events: list, user_id: str, app_url: str, tonight: str = "") -> str:
    now = [e for e in events if e["date"] == tonight]
    later = [e for e in events if e["date"] != tonight]
    body = (_section("🌙 Ce soir", now, app_url) if now else "") + (_section("Ce week-end" if now else "", later, app_url) if later else "")
    optout = f"{app_url}/api/email/weekend-optout?u={user_id}&t={optout_token(user_id)}"
    return f"""
<p>Bonjour {name or ''},</p>
<p>Voici les sorties de ce jeudi soir au dimanche autour de <strong>{city or 'chez vous'}</strong>, proposées par les établissements inscrits sur Jamconnexion :</p>
{body}
<p><a href="{app_url}" style="background:#d946ef;color:#fff;padding:10px 18px;border-radius:999px;text-decoration:none">Voir tout sur Jam Connexion</a></p>
<p>Bon week-end en musique 🎶<br/>L'équipe Jam Connexion</p>
<p style="font-size:11px;color:#888"><a href="{optout}">Ne plus recevoir l'email du jeudi</a></p>"""


async def send_weekend_digests(db, today: datetime | None = None) -> int:
    from routes.nearby_events import events_around
    from utils.email import send_email
    from utils.nearby_alert import alert_settings
    today = today or datetime.now(ZoneInfo("Europe/Paris"))
    start, end = weekend_range(today)
    app_url = os.environ["APP_URL"].rstrip("/")
    people = []
    async for m in db.melomanes.find({"latitude": {"$ne": None}, "longitude": {"$ne": None}}, {"_id": 0}):
        people.append((m["user_id"], m.get("pseudo"), {"lat": m["latitude"], "lon": m["longitude"], "city": m.get("city")}, alert_settings(m)["radius"]))
    async for m in db.musicians.find({"latitude": {"$ne": None}, "longitude": {"$ne": None},
                                      "artist_type": {"$in": [None, "", "Musicien", "DJ"]}}, {"_id": 0}):
        people.append((m["user_id"], m.get("pseudo"), {"lat": m["latitude"], "lon": m["longitude"], "city": m.get("city")}, 30))
    sent = 0
    for user_id, name, center, radius in people:
        if not (center["lat"] or center["lon"]):
            continue
        res = await db.users.update_one(
            {"id": user_id, "weekend_digest_opt_out": {"$ne": True}, "is_test_account": {"$ne": True}, "weekend_digest_sent_for": {"$ne": start}},
            {"$set": {"weekend_digest_sent_for": start}},
        )
        if not res.modified_count:
            continue
        events = (await events_around(center, radius, start, end))[:12]
        if not events:
            continue  # pas d'email vide
        u = await db.users.find_one({"id": user_id}, {"_id": 0, "email": 1})
        if not u or not u.get("email"):
            continue
        try:
            await send_email(u["email"], f"🎶 Vos sorties du week-end autour de {center.get('city') or 'chez vous'}",
                             _html(name, center.get("city"), events, user_id, app_url, today.strftime("%Y-%m-%d")))
            sent += 1
        except Exception as e:
            logger.warning(f"[weekend] {user_id}: {e}")
    logger.info(f"[weekend] emails du jeudi envoyés : {sent}")
    return sent
