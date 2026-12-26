"""Build 251 — Crons plateforme : rappel de fin d'essai PRO musicien (J-7)."""
import asyncio
import hmac
import logging
import os
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Header, HTTPException, Request

import routes.planning as planning

logger = logging.getLogger(__name__)
router = APIRouter()

PRICES = {"monthly": "4,99 €", "yearly": "49,90 €"}


def _check_auth(authorization: str | None):
    secret = os.environ.get("WEBHOOK_CRON_SECRET", "")
    token = authorization[7:] if authorization and authorization.startswith("Bearer ") else ""
    if not secret or not hmac.compare_digest(token, secret):
        raise HTTPException(status_code=401, detail="Unauthorized")


async def send_trial_reminders() -> int:
    from routes.planning import create_notification
    from routes.push import send_push
    from utils.email import send_email

    db = planning.db
    now = datetime.now(timezone.utc)
    lo, hi = (now + timedelta(days=6)).isoformat(), (now + timedelta(days=8)).isoformat()
    sent = 0
    async for m in db.musicians.find(
        {"subscription_status": "trialing", "subscription_trial_end": {"$gte": lo, "$lte": hi}},
        {"_id": 0, "user_id": 1, "pseudo": 1, "subscription_trial_end": 1, "billing_cycle": 1, "trial_reminder_sent_for": 1},
    ):
        trial_end = m["subscription_trial_end"]
        if m.get("trial_reminder_sent_for") == trial_end:
            continue
        res = await db.musicians.update_one(
            {"user_id": m["user_id"], "trial_reminder_sent_for": {"$ne": trial_end}},
            {"$set": {"trial_reminder_sent_for": trial_end}},
        )
        if not res.modified_count:
            continue
        date_fr = datetime.fromisoformat(trial_end).strftime("%d/%m/%Y")
        price = PRICES.get(m.get("billing_cycle"), "")
        cycle = "par an" if m.get("billing_cycle") == "yearly" else "par mois"
        amount = f" de {price} ({cycle})" if price else ""
        title = "⏰ Ton essai PRO se termine dans 7 jours"
        message = f"Premier prélèvement{amount} le {date_fr}. Tu peux annuler avant cette date sans frais."
        data = {"trial_end": trial_end, "first_payment_date": trial_end}
        try:
            await create_notification(m["user_id"], "pro_trial_ending", title, message, "/musician", data=data, push=False)
            await send_push(recipients=[m["user_id"]], data={"title": title, "message": message, "type": "pro_trial_ending", **data},
                            idempotency_key=f"trial-end-{m['user_id']}-{trial_end[:10]}")
        except Exception as e:
            logger.warning(f"Trial reminder notif failed {m['user_id']}: {e}")
        user = await db.users.find_one({"id": m["user_id"]}, {"_id": 0, "email": 1})
        if user and user.get("email"):
            try:
                await send_email(user["email"], title, f"""
<p>Bonjour {m.get('pseudo') or ''},</p>
<p>Ton essai gratuit <strong>Musicien PRO</strong> sur Jam Connexion se termine le <strong>{date_fr}</strong>.</p>
<p>Le premier prélèvement{amount} aura lieu à cette date. Si tu ne souhaites pas continuer,
tu peux annuler depuis ton tableau de bord avant le {date_fr}, sans aucun frais.</p>
<p>Merci de faire vivre la scène 🎸<br/>L'équipe Jam Connexion</p>""")
            except Exception as e:
                logger.warning(f"Trial reminder email failed {m['user_id']}: {e}")
        sent += 1
    logger.info(f"⏰ PRO trial reminders sent: {sent}")
    return sent


@router.post("/cron/trial-reminders")
async def cron_trial_reminders(request: Request, authorization: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    _check_auth(authorization)
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid body")
    run_id = request.headers.get("x-webhook-id") or (body or {}).get("run_id")
    if run_id:
        res = await planning.db.cron_runs.update_one({"run_id": run_id}, {"$setOnInsert": {"run_id": run_id, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
        if not res.upserted_id:
            return {"status": "duplicate"}

    async def _safe():
        try:
            await send_trial_reminders()
        except Exception as e:
            logger.error(f"Trial reminders failed: {e}")
    asyncio.create_task(_safe())
    return {"status": "accepted"}


async def send_band_reminders() -> int:
    """Build 256 — rappel la veille (18h) de chaque concert/spectacle à tous les membres du groupe."""
    from routes.bands import _band_people
    from routes.planning import create_notification
    from routes.push import send_push
    from zoneinfo import ZoneInfo

    db = planning.db
    tomorrow = (datetime.now(ZoneInfo("Europe/Paris")) + timedelta(days=1)).strftime("%Y-%m-%d")
    events = []
    async for c in db.concerts.find({"date": tomorrow, "status": {"$nin": ["cancelled", "canceled"]}}, {"_id": 0}):
        venue = await db.venues.find_one({"id": c.get("venue_id")}, {"_id": 0, "name": 1, "city": 1}) or {}
        ids = {c.get("band_id"), *(c.get("band_ids") or [])} - {None, ""}
        for bid in ids:
            events.append((bid, {"id": c.get("id"), "title": c.get("title") or "Concert", "time": c.get("start_time"),
                                 "venue_name": venue.get("name") or c.get("venue_name"), "city": venue.get("city") or c.get("city")}))
    async for e in db.band_events.find({"date": tomorrow, "type": {"$in": ["concert", "spectacle"]}}, {"_id": 0}):
        events.append((e["band_id"], e))

    sent = 0
    for band_id, ev in events:
        name, _, members = await _band_people(band_id)
        title = f"⏰ Demain : {ev.get('title') or 'Concert'}" + (f" — {name}" if name else "")
        msg = f"{ev.get('title') or 'Concert'} demain"
        if ev.get("time"):
            msg += f" à {ev['time']}"
        place = ", ".join(str(x) for x in (ev.get("venue_name"), ev.get("city")) if x)
        if place:
            msg += f" ({place})"
        data = {"band_id": band_id, "band_name": name, "event_id": ev.get("id"), "date": tomorrow, "action": "reminder"}
        targets = []
        for uid in members:
            res = await db.band_reminders_sent.update_one(
                {"user_id": uid, "event_id": ev.get("id"), "date": tomorrow},
                {"$setOnInsert": {"user_id": uid, "event_id": ev.get("id"), "date": tomorrow, "sent_at": datetime.now(timezone.utc).isoformat()}},
                upsert=True,
            )
            if res.upserted_id:
                targets.append(uid)
        for uid in targets:
            await create_notification(uid, "band_event", title, msg, "/musician?tab=bands", data=data, push=False)
        if targets:
            try:
                await send_push(recipients=targets, data={"title": title, "message": msg, "type": "band_event", **data},
                                idempotency_key=f"band-reminder-{ev.get('id')}-{tomorrow}")
            except Exception as e:
                logger.warning(f"Band reminder push failed: {e}")
        sent += len(targets)
    logger.info(f"⏰ Band concert reminders sent: {sent}")
    return sent


_WMO = {0: ("☀️", "Ciel dégagé"), 1: ("🌤️", "Plutôt ensoleillé"), 2: ("⛅", "Partiellement nuageux"), 3: ("☁️", "Couvert"),
        45: ("🌫️", "Brouillard"), 48: ("🌫️", "Brouillard givrant"), 51: ("🌦️", "Bruine légère"), 53: ("🌦️", "Bruine"),
        55: ("🌧️", "Bruine forte"), 61: ("🌦️", "Pluie faible"), 63: ("🌧️", "Pluie"), 65: ("🌧️", "Forte pluie"),
        66: ("🌧️", "Pluie verglaçante"), 67: ("🌧️", "Pluie verglaçante"), 71: ("🌨️", "Neige faible"), 73: ("🌨️", "Neige"),
        75: ("❄️", "Forte neige"), 77: ("🌨️", "Grésil"), 80: ("🌦️", "Averses"), 81: ("🌧️", "Averses"), 82: ("⛈️", "Fortes averses"),
        85: ("🌨️", "Averses de neige"), 86: ("❄️", "Averses de neige"), 95: ("⛈️", "Orage"), 96: ("⛈️", "Orage avec grêle"), 99: ("⛈️", "Orage avec grêle")}


async def _weather_html(lat, lon, date: str, time: str | None) -> str:
    """Build 320za — météo prévue à l'heure du concert (Open-Meteo, sans clé). Vide si indisponible."""
    if not lat or not lon:
        return ""
    try:
        import httpx
        async with httpx.AsyncClient() as client:
            r = await client.get("https://api.open-meteo.com/v1/forecast", timeout=6.0, params={
                "latitude": lat, "longitude": lon, "timezone": "Europe/Paris", "start_date": date, "end_date": date,
                "hourly": "temperature_2m,precipitation_probability,weather_code,wind_speed_10m",
                "daily": "temperature_2m_min,temperature_2m_max"})
        d = r.json()
        hour = 21
        if time and str(time)[:2].isdigit():
            hour = min(int(str(time)[:2]), 23)
        h = d["hourly"]
        idx = next((i for i, t in enumerate(h["time"]) if t.endswith(f"T{hour:02d}:00")), None)
        if idx is None:
            return ""
        icon, label = _WMO.get(int(h["weather_code"][idx]), ("🌡️", "Météo"))
        temp = round(h["temperature_2m"][idx])
        rain = h["precipitation_probability"][idx]
        wind = round(h["wind_speed_10m"][idx])
        tmin, tmax = round(d["daily"]["temperature_2m_min"][0]), round(d["daily"]["temperature_2m_max"][0])
        tip = ""
        if rain is not None and rain >= 50:
            tip = " • ☂️ Pensez à protéger votre matériel"
        elif temp <= 8:
            tip = " • 🧥 Prévoyez une tenue chaude"
        return (f'<p style="margin:0 0 14px;padding:10px 14px;background:#1e293b;border-radius:10px;color:#e2e8f0">'
                f'{icon} <strong>Météo à {hour}h :</strong> {label}, {temp}°C • 💧 pluie {rain if rain is not None else "?"}% • '
                f'💨 vent {wind} km/h<br><span style="font-size:12px;color:#94a3b8">Journée : {tmin}°C à {tmax}°C{tip}</span></p>')
    except Exception as e:
        logger.warning(f"Weather lookup failed: {e}")
        return ""


async def send_concert_reminder_emails() -> int:
    """Build 320z — email la veille (18h) à chaque musicien qui joue demain : lieu, adresse, itinéraire Google Maps / Waze."""
    from zoneinfo import ZoneInfo
    from urllib.parse import quote
    from utils.email import send_email, SENDER_EMAIL
    from utils.notification_preferences import should_send_notification
    from routes.planning import fr_date

    db = planning.db
    tomorrow = (datetime.now(ZoneInfo("Europe/Paris")) + timedelta(days=1)).strftime("%Y-%m-%d")
    app_url = os.environ.get("APP_URL", "https://jamconnexion.com")
    sent = 0
    async for m in db.musicians.find({"concerts.date": tomorrow}, {"_id": 0, "user_id": 1, "pseudo": 1, "concerts": 1}):
        uid = m.get("user_id")
        gigs = [c for c in m.get("concerts") or [] if isinstance(c, dict) and c.get("date") == tomorrow
                and str(c.get("status") or "").lower() not in ("cancelled", "canceled", "annulé", "annule")]
        if not uid or not gigs or not await should_send_notification(uid, "upcoming_events", "musician"):
            continue
        res = await db.concert_email_reminders.update_one(
            {"user_id": uid, "date": tomorrow},
            {"$setOnInsert": {"user_id": uid, "date": tomorrow, "sent_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )
        if not res.upserted_id:
            continue
        user = await db.users.find_one({"id": uid}, {"_id": 0, "email": 1, "name": 1})
        if not user or not user.get("email"):
            continue
        blocks = []
        for c in gigs:
            venue = await db.venues.find_one({"id": c.get("venue_id")}, {"_id": 0, "name": 1, "address": 1, "postal_code": 1, "city": 1, "latitude": 1, "longitude": 1}) if c.get("venue_id") else None
            venue = venue or {}
            name = venue.get("name") or c.get("venue_name") or "Lieu à confirmer"
            address = ", ".join(x for x in [venue.get("address"), " ".join(y for y in [venue.get("postal_code"), venue.get("city") or c.get("city")] if y)] if x)
            lat, lon = venue.get("latitude"), venue.get("longitude")
            if lat and lon:
                gmaps = f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}"
                waze = f"https://waze.com/ul?ll={lat},{lon}&navigate=yes"
            else:
                q = quote(f"{name} {address}".strip())
                gmaps = f"https://www.google.com/maps/dir/?api=1&destination={q}"
                waze = f"https://waze.com/ul?q={q}&navigate=yes"
            time = c.get("time") or c.get("start_time")
            weather = await _weather_html(lat, lon, tomorrow, time)
            title = c.get("title") or "Concert"
            band = c.get("band_name")
            blocks.append(f"""<div style="background:#0f172a;border-radius:12px;padding:20px;margin:0 0 16px">
      <p style="margin:0 0 6px;font-size:18px;font-weight:700;color:#fff">🎵 {title}{f' — {band}' if band else ''}</p>
      <p style="margin:0 0 6px">🕘 {fr_date(tomorrow)}{f' à {time}' if time else ''}</p>
      <p style="margin:0 0 6px">📍 <strong>{name}</strong></p>
      {f'<p style="margin:0 0 14px;color:#cbd5e1">{address}</p>' if address else ''}
      {weather}
      <a href="{gmaps}" style="display:inline-block;margin:0 8px 8px 0;padding:10px 18px;background:#fff;color:#1a73e8;text-decoration:none;border-radius:50px;font-weight:600">Itinéraire Google Maps</a>
      <a href="{waze}" style="display:inline-block;margin:0 0 8px;padding:10px 18px;background:#33ccff;color:#0f172a;text-decoration:none;border-radius:50px;font-weight:600">Itinéraire Waze</a>
    </div>""")
        html = f"""<div style="background:#0f172a;padding:32px 16px;font-family:Arial,sans-serif">
  <div style="max-width:560px;margin:0 auto;background:#1e293b;border-radius:16px;padding:32px;color:#e2e8f0">
    <h1 style="margin:0 0 16px;font-size:22px;color:#38bdf8">⏰ C'est demain !</h1>
    <p style="margin:0 0 20px">Bonjour {user.get('name') or m.get('pseudo') or ''}, petit rappel {'de vos concerts' if len(gigs) > 1 else 'de votre concert'} de demain :</p>
    {''.join(blocks)}
    <a href="{app_url}/musician" style="display:inline-block;margin-top:8px;padding:14px 28px;background:linear-gradient(135deg,#38bdf8,#9333ea);color:#fff;text-decoration:none;border-radius:50px;font-weight:600">Voir mon planning</a>
    <p style="margin:24px 0 0;font-size:12px;color:#94a3b8">Bon concert ! Vous pouvez désactiver ces rappels dans Paramètres → Notifications (Rappels de concerts).</p>
  </div>
</div>"""
        subject = f"⏰ Demain : {gigs[0].get('title') or 'Concert'}" + (f" et {len(gigs) - 1} autre(s)" if len(gigs) > 1 else "")
        if await send_email(user["email"], subject, html, from_email=f"Jam Connexion <{SENDER_EMAIL}>", idempotency_key=f"concert-reminder-{uid}-{tomorrow}"):
            sent += 1
    logger.info(f"⏰ Concert reminder emails sent: {sent}")
    return sent


async def send_jam_host_reminders() -> int:
    """Build 320zf — proposition d'animation toujours sans réponse 2 jours avant le bœuf : relance email + notification."""
    from zoneinfo import ZoneInfo
    from utils.jam_host import conditions_text
    from utils.email import send_email, SENDER_EMAIL
    from routes.planning import create_notification, fr_date
    db = planning.db
    day = (datetime.now(ZoneInfo("Europe/Paris")) + timedelta(days=2)).strftime("%Y-%m-%d")
    app_url = os.environ.get("APP_URL", "https://jamconnexion.com")
    sent = 0
    from utils.jam_host import KINDS
    for kind, k in KINDS.items():
      async for j in db[kind].find({"organizer_type": "host", "jam_host_status": "pending", "date": day,
                                 "host_reminder_sent": {"$ne": True}}, {"_id": 0}):
        res = await db[kind].update_one({"id": j["id"], "host_reminder_sent": {"$ne": True}}, {"$set": {"host_reminder_sent": True}})
        if not res.modified_count:
            continue
        m = await db.musicians.find_one({"id": j.get("jam_host_musician_id")}, {"_id": 0, "user_id": 1})
        user = await db.users.find_one({"id": (m or {}).get("user_id")}, {"_id": 0, "email": 1, "name": 1}) if m else None
        if not user:
            continue
        when = fr_date(j.get("date")) + (f" à {j['start_time']}" if j.get("start_time") else "")
        msg = f"{j.get('venue_name')} attend votre réponse pour {k['verb']} {k['the']} le {when}. Conditions : {conditions_text(j)}."
        await create_notification(m["user_id"], "jam_host", f"⏰ Réponse attendue : {k['noun']}", msg, "/musician?tab=my-applications",
                                  data={"jam_id": j["id"], "date": j.get("date")})
        if user.get("email"):
            html = f"""<div style="background:#0f172a;padding:32px 16px;font-family:Arial,sans-serif">
  <div style="max-width:560px;margin:0 auto;background:#1e293b;border-radius:16px;padding:32px;color:#e2e8f0">
    <h1 style="margin:0 0 16px;font-size:22px;color:#f59e0b">⏰ Plus que 2 jours pour répondre</h1>
    <p style="margin:0 0 8px">Bonjour {user.get('name') or ''},</p>
    <p style="margin:0 0 24px;line-height:1.6">{msg}</p>
    <a href="{app_url}/musician?tab=my-applications" style="display:inline-block;padding:14px 28px;background:linear-gradient(135deg,#38bdf8,#9333ea);color:#fff;text-decoration:none;border-radius:50px;font-weight:600">Accepter ou refuser</a>
  </div>
</div>"""
            if await send_email(user["email"], f"⏰ {j.get('venue_name')} attend votre réponse", html,
                                from_email=f"Jam Connexion <{SENDER_EMAIL}>", idempotency_key=f"host-reminder-{kind}-{j['id']}"):
                sent += 1
    logger.info(f"⏰ Jam host reminders sent: {sent}")
    return sent


@router.post("/cron/band-reminders")
async def cron_band_reminders(request: Request, authorization: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    _check_auth(authorization)
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid body")
    run_id = request.headers.get("x-webhook-id") or (body or {}).get("run_id")
    if run_id:
        res = await planning.db.cron_runs.update_one({"run_id": run_id}, {"$setOnInsert": {"run_id": run_id, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
        if not res.upserted_id:
            return {"status": "duplicate"}

    async def _safe():
        try:
            await send_band_reminders()
        except Exception as e:
            logger.error(f"Band reminders failed: {e}")
        try:
            await send_concert_reminder_emails()
        except Exception as e:
            logger.error(f"Concert reminder emails failed: {e}")
        try:
            await send_jam_host_reminders()
        except Exception as e:
            logger.error(f"Jam host reminders failed: {e}")
    asyncio.create_task(_safe())
    return {"status": "accepted"}


async def purge_unverified_accounts() -> int:
    """Build 263 — supprime les nouveaux comptes jamais confirmés après le délai de 48 h."""
    db = planning.db
    now = datetime.now(timezone.utc).isoformat()
    deleted = 0
    async for u in db.users.find(
        {"email_verified": False, "auto_delete_if_unverified": True, "verification_token_expires": {"$lt": now}},
        {"_id": 0, "id": 1, "email": 1},
    ):
        uid = u["id"]
        for coll in ("musicians", "melomanes", "venues", "password_reset_tokens", "notifications"):
            await db[coll].delete_many({"user_id": uid})
        await db.bands.delete_many({"admin_id": uid, "band_type": "Solo"})
        await db.users.delete_one({"id": uid, "email_verified": False})
        deleted += 1
    if deleted:
        logger.info(f"Purged {deleted} unverified account(s)")
    return deleted


@router.post("/cron/purge-unverified")
async def cron_purge_unverified(request: Request, authorization: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    _check_auth(authorization)
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid body")
    run_id = request.headers.get("x-webhook-id") or (body or {}).get("run_id")
    if run_id:
        res = await planning.db.cron_runs.update_one({"run_id": run_id}, {"$setOnInsert": {"run_id": run_id, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
        if not res.upserted_id:
            return {"status": "duplicate"}

    async def _safe():
        try:
            await purge_unverified_accounts()
        except Exception as e:
            logger.error(f"Unverified purge failed: {e}")
        try:
            from utils.welcome_emails import retry_welcomes
            await retry_welcomes(planning.db)
        except Exception as e:
            logger.error(f"Welcome email retry failed: {e}")
    asyncio.create_task(_safe())
    return {"status": "accepted"}


@router.post("/cron/winback")
async def cron_winback(request: Request, authorization: str | None = Header(None)):
    """Build 320zl — suspend les essais établissement terminés et envoie les relances (2 max, 2 mois d'écart)."""
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    _check_auth(authorization)
    run_id = request.headers.get("x-webhook-id")
    if run_id:
        res = await planning.db.cron_runs.update_one({"run_id": run_id}, {"$setOnInsert": {"run_id": run_id, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
        if not res.upserted_id:
            return {"status": "duplicate"}

    async def _safe():
        from utils.winback import expire_venue_trials, send_winbacks
        try:
            await expire_venue_trials(planning.db)
            await send_winbacks(planning.db)
        except Exception as e:
            logger.error(f"Winback failed: {e}")
        try:
            from utils.payment_reminders import send_payment_reminders  # Build 327d
            await send_payment_reminders(planning.db)
        except Exception as e:
            logger.error(f"Payment reminders failed: {e}")
        try:
            from utils.band_confirmation import send_confirmation_reminders  # Build 327z
            await send_confirmation_reminders(planning.db)
        except Exception as e:
            logger.error(f"Band confirmation reminders failed: {e}")
    asyncio.create_task(_safe())
    return {"status": "accepted"}


@router.get("/email/winback-optout")
async def winback_optout(u: str, t: str):
    from fastapi.responses import HTMLResponse
    from utils.winback import optout_token
    if not hmac.compare_digest(t, optout_token(u)):
        raise HTTPException(status_code=400, detail="Lien invalide")
    await planning.db.users.update_one({"id": u}, {"$set": {"winback_opt_out": True}})
    return HTMLResponse("<p style='font-family:sans-serif;padding:40px'>C'est noté : vous ne recevrez plus ces rappels de Jam Connexion.</p>")


@router.post("/cron/winback-weekly")
async def cron_winback_weekly(request: Request, authorization: str | None = Header(None)):
    """Build 320zo — bilan hebdomadaire (inscriptions, relances, réabonnements) chaque lundi."""
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    _check_auth(authorization)

    async def _safe():
        from utils.winback import send_weekly_summary
        try:
            await send_weekly_summary(planning.db)
        except Exception as e:
            logger.error(f"Weekly summary failed: {e}")
    asyncio.create_task(_safe())
    return {"status": "accepted"}


@router.post("/cron/weekend-digest")
async def cron_weekend_digest(request: Request, authorization: str | None = Header(None)):
    """Build 320zy — email du jeudi : sorties du week-end autour des mélomanes et musiciens."""
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    _check_auth(authorization)

    async def _safe():
        from utils.weekend_digest import send_weekend_digests
        try:
            await send_weekend_digests(planning.db)
        except Exception as e:
            logger.error(f"Weekend digest failed: {e}")
    asyncio.create_task(_safe())
    return {"status": "accepted"}


@router.get("/email/weekend-optout")
async def weekend_optout(u: str, t: str):
    from fastapi.responses import HTMLResponse
    from utils.weekend_digest import optout_token
    if not hmac.compare_digest(t, optout_token(u)):
        raise HTTPException(status_code=400, detail="Lien invalide")
    await planning.db.users.update_one({"id": u}, {"$set": {"weekend_digest_opt_out": True}})
    return HTMLResponse("<p style='font-family:sans-serif;padding:40px'>C'est noté : vous ne recevrez plus l'email du jeudi de Jam Connexion.</p>")
