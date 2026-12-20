"""Build 320zd — bœuf animé par un projet Solo « animateur de bœuf » : planning, notification, push et email."""
import asyncio
import logging
import os

from fastapi import HTTPException

logger = logging.getLogger(__name__)


def _copy(jam: dict, venue: dict) -> dict:
    return {
        "id": jam["id"], "jam_id": jam["id"], "type": "jam", "source": "jam_host", "role": "animateur",
        "title": jam.get("title") or "Bœuf musical", "date": jam.get("date"),
        "start_time": jam.get("start_time"), "time": jam.get("start_time"), "end_time": jam.get("end_time"),
        "venue_id": venue.get("id"), "venue_name": venue.get("name"), "city": venue.get("city"),
        "band_name": jam.get("jam_host_name"), "status": "confirmed",
        "payment": jam.get("payment"), "amount": jam.get("amount"), "payment_method": jam.get("payment_method"),
        "payment_mode": jam.get("payment_mode"), "is_guso": jam.get("payment_method") == "guso",
        "payment_status": _paid(jam.get("payment_status")),
    }


def _paid(status) -> str:
    return "paid" if str(status or "").lower() in ("payé", "paye", "paid") else "pending"


def conditions_text(jam: dict) -> str:
    method = {"facture": "Facture", "guso": "GUSO", "promotion": "Gratuit (promotion)"}.get(jam.get("payment_method") or "", "")
    mode = {"especes": "espèces", "cheque": "chèque", "virement": "virement"}.get(jam.get("payment_mode") or "", "")
    fee = jam.get("payment") or (f"{jam['amount']:g} €" if jam.get("amount") else "")
    parts = [p for p in [f"Cachet : {fee}" if fee and jam.get("payment_method") != "promotion" else "", method, f"paiement par {mode}" if mode else ""] if p]
    return " • ".join(parts) or "Conditions à voir avec l'établissement"


async def resolve_jam_host(db, data: dict, previous: dict = None) -> dict:
    """Valide l'animateur choisi (projet Solo coché « animateur de bœuf ») et complète son nom."""
    if data.get("organizer_type") != "host":
        return {"organizer_type": "venue", "jam_host_musician_id": None, "jam_host_name": None, "jam_host_status": None}
    mid = data.get("jam_host_musician_id")
    musician = await db.musicians.find_one({"id": mid}, {"_id": 0, "id": 1, "pseudo": 1, "bands": 1}) if mid else None
    solo = next((b for b in (musician or {}).get("bands") or [] if isinstance(b, dict) and b.get("band_type") == "Solo" and b.get("jam_host")), None)
    if not solo:
        raise HTTPException(status_code=400, detail="Choisissez un animateur de bœuf inscrit dans la liste")
    same = previous and previous.get("organizer_type") == "host" and previous.get("jam_host_musician_id") == mid
    status = previous.get("jam_host_status") if same and previous.get("jam_host_status") else "pending"
    return {"organizer_type": "host", "jam_host_musician_id": mid, "jam_host_name": solo.get("name") or musician.get("pseudo"),
            "jam_host_status": status}


async def _notify(db, musician_id: str, jam: dict, venue: dict, cancelled: bool = False):
    from routes.planning import create_notification, fr_date
    m = await db.musicians.find_one({"id": musician_id}, {"_id": 0, "user_id": 1})
    if not m:
        return
    when = fr_date(jam.get("date")) + (f" à {jam['start_time']}" if jam.get("start_time") else "")
    if cancelled:
        title, msg = "Bœuf annulé", f"Le bœuf que vous deviez animer chez {venue.get('name')} le {when} est annulé ou confié à un autre animateur."
    else:
        title, msg = "🎤 Proposition d'animation de bœuf", (f"{venue.get('name')} vous propose d'animer son bœuf le {when}. "
                                                         f"Conditions : {conditions_text(jam)}. Acceptez ou refusez depuis votre tableau de bord (onglet Candidatures).")
    await create_notification(m["user_id"], "jam_host", title, msg, "/musician?tab=my-applications",
                              data={"jam_id": jam["id"], "venue_id": venue.get("id"), "date": jam.get("date")})
    asyncio.create_task(_email(db, m["user_id"], title, msg, jam["id"], cancelled))


async def _email(db, user_id, title, msg, jam_id, cancelled):
    try:
        from utils.email import send_email, SENDER_EMAIL
        from utils.notification_preferences import should_send_notification
        if not await should_send_notification(user_id, "upcoming_events", "musician"):
            return
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "email": 1, "name": 1})
        if not user or not user.get("email"):
            return
        app_url = os.environ.get("APP_URL", "https://jamconnexion.com")
        color = "#ef4444" if cancelled else "#22c55e"
        html = f"""<div style="background:#0f172a;padding:32px 16px;font-family:Arial,sans-serif">
  <div style="max-width:560px;margin:0 auto;background:#1e293b;border-radius:16px;padding:32px;color:#e2e8f0">
    <h1 style="margin:0 0 16px;font-size:22px;color:{color}">{title}</h1>
    <p style="margin:0 0 8px">Bonjour {user.get('name') or ''},</p>
    <p style="margin:0 0 24px;line-height:1.6">{msg}</p>
    <a href="{app_url}/musician" style="display:inline-block;padding:14px 28px;background:linear-gradient(135deg,#38bdf8,#9333ea);color:#fff;text-decoration:none;border-radius:50px;font-weight:600">Voir mon planning</a>
  </div>
</div>"""
        await send_email(user["email"], title, html, from_email=f"Jam Connexion <{SENDER_EMAIL}>",
                         idempotency_key=f"jam-host-{jam_id}-{user_id}-{'cancel' if cancelled else 'ok'}")
    except Exception as e:
        logger.warning(f"Jam host email failed: {e}")


async def _remove_copy(db, musician_id, jam_id):
    await db.musicians.update_one({"id": musician_id}, {"$pull": {"concerts": {"id": jam_id, "source": "jam_host"}}})


async def apply_jam_host(db, jam: dict, venue: dict, previous: dict = None) -> None:
    """Après création / modification : proposer l'animation au nouvel animateur, prévenir l'ancien."""
    try:
        previous = previous or {}
        prev_id = previous.get("jam_host_musician_id") if previous.get("organizer_type") == "host" else None
        new_id = jam.get("jam_host_musician_id") if jam.get("organizer_type") == "host" else None
        if prev_id and prev_id != new_id:
            await _remove_copy(db, prev_id, jam["id"])
            if previous.get("jam_host_status") != "declined":
                await _notify(db, prev_id, jam, venue, cancelled=True)
        if not new_id:
            return
        if prev_id == new_id:
            if jam.get("jam_host_status") == "accepted":
                await db.musicians.update_one({"id": new_id, "concerts.id": jam["id"]}, {"$set": {"concerts.$": _copy(jam, venue)}})
                await sync_host_payment(db, jam["id"])
            return
        await _notify(db, new_id, jam, venue)
    except Exception as e:
        logger.error(f"apply_jam_host failed for {jam.get('id')}: {e}")


async def respond(db, jam: dict, musician: dict, accept: bool) -> dict:
    """L'animateur accepte ou refuse : planning + comptabilité du musicien, notification à l'établissement."""
    from routes.planning import create_notification, fr_date
    status = "accepted" if accept else "declined"
    await db.jams.update_one({"id": jam["id"]}, {"$set": {"jam_host_status": status}})
    jam = {**jam, "jam_host_status": status}
    venue = await db.venues.find_one({"id": jam["venue_id"]}, {"_id": 0}) or {}
    if accept:
        await _remove_copy(db, musician["id"], jam["id"])
        await db.musicians.update_one({"id": musician["id"]}, {"$push": {"concerts": _copy(jam, venue)}})
        await sync_host_payment(db, jam["id"])
    when = fr_date(jam.get("date"))
    if venue.get("user_id"):
        await create_notification(
            venue["user_id"], "jam_host_response",
            "🎤 Animateur confirmé" if accept else "Animation refusée",
            f"{jam.get('jam_host_name')} {'a accepté' if accept else 'a refusé'} d'animer votre bœuf du {when}."
            + ("" if accept else " Vous pouvez choisir un autre animateur."),
            "/venue", data={"jam_id": jam["id"], "status": status})
    return jam


async def sync_host_payment(db, jam_id: str) -> None:
    """Conditions et paiement validés par l'établissement → planning et comptabilité de l'animateur."""
    jam = await db.jams.find_one({"id": jam_id}, {"_id": 0})
    if not jam or jam.get("organizer_type") != "host" or jam.get("jam_host_status") != "accepted":
        return
    m = await db.musicians.find_one({"id": jam.get("jam_host_musician_id")}, {"_id": 0, "id": 1, "user_id": 1})
    if not m:
        return
    venue = await db.venues.find_one({"id": jam["venue_id"]}, {"_id": 0, "id": 1, "name": 1, "city": 1}) or {}
    c = _copy(jam, venue)
    await db.musicians.update_one({"id": m["id"], "concerts.id": jam_id}, {"$set": {"concerts.$": c}})
    if jam.get("payment_method") == "promotion":
        return
    amount = jam.get("amount")
    if not amount and jam.get("payment"):
        import re
        num = re.search(r"\d+(?:[.,]\d+)?", str(jam["payment"]))
        amount = float(num.group().replace(",", ".")) if num else None
    entry = {"event_id": jam_id, "musician_id": m["user_id"], "event_type": "jam", "amount": amount,
             "payment_method": jam.get("payment_method") or "", "payment_status": c["payment_status"],
             "is_guso": jam.get("payment_method") == "guso", "notes": f"Animation du bœuf — {venue.get('name', '')}"}
    if entry["is_guso"] and amount:
        from routes.musician_accounting import _calculate_guso
        entry["charges_sociales"], entry["cachet_net"] = _calculate_guso(amount)
    from datetime import datetime, timezone
    await db.musician_accounting.update_one(
        {"musician_id": m["user_id"], "event_id": jam_id},
        {"$set": {**entry, "updated_at": datetime.now(timezone.utc)}, "$setOnInsert": {"created_at": datetime.now(timezone.utc)}},
        upsert=True)


async def remove_jam_host(db, jam: dict, venue: dict) -> None:
    if jam.get("organizer_type") == "host" and jam.get("jam_host_musician_id"):
        await _remove_copy(db, jam["jam_host_musician_id"], jam["id"])
        if jam.get("jam_host_status") != "declined":
            await _notify(db, jam["jam_host_musician_id"], jam, venue, cancelled=True)


async def search_jam_hosts(db, query: str, limit: int = 8) -> list:
    from utils.visibility import public_musicians_filter
    q = (query or "").strip().lower()
    base = await public_musicians_filter(db)
    out = []
    async for m in db.musicians.find({**base, "bands": {"$elemMatch": {"band_type": "Solo", "jam_host": True}}},
                                     {"_id": 0, "id": 1, "pseudo": 1, "city": 1, "profile_image": 1, "bands": 1, "music_styles": 1}):
        solo = next((b for b in m.get("bands") or [] if isinstance(b, dict) and b.get("band_type") == "Solo" and b.get("jam_host")), None)
        name = (solo or {}).get("name") or m.get("pseudo") or ""
        if q and q not in name.lower() and q not in (m.get("pseudo") or "").lower():
            continue
        out.append({"musician_id": m["id"], "name": name, "pseudo": m.get("pseudo"), "city": (solo or {}).get("city") or m.get("city"),
                    "photo": (solo or {}).get("photo") or m.get("profile_image"),
                    "music_styles": (solo or {}).get("music_styles") or m.get("music_styles") or []})
        if len(out) >= limit:
            break
    return out
