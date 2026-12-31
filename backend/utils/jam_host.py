"""Build 320zd/zg — bœuf, karaoké ou spectacle confié à un projet Solo (animateur / artiste) :
proposition avec conditions, accord, planning, comptabilité, paiement, facture, séries."""
import asyncio
import logging
import os
import re
from datetime import datetime, timezone

from fastapi import HTTPException

logger = logging.getLogger(__name__)

KINDS = {
    "jams": {"flag": "jam_host", "type": "jam", "noun": "bœuf", "the": "son bœuf", "title": "Bœuf musical",
             "verb": "animer", "de_verb": "d'animer", "who": "animateur de bœuf", "source": "jam_host"},
    "karaoke": {"flag": "karaoke_host", "type": "karaoke", "noun": "karaoké", "the": "sa soirée karaoké", "title": "Soirée karaoké",
                "verb": "animer", "de_verb": "d'animer", "who": "animateur karaoké", "source": "karaoke_host", "name_field": "host_name"},
    "spectacle": {"flag": "spectacle_host", "type": "spectacle", "noun": "spectacle", "the": "son spectacle", "title": "Spectacle",
                  "verb": "jouer", "de_verb": "de jouer", "who": "artiste de spectacle", "source": "spectacle_host", "name_field": "artist_name"},
}
SOURCES = [k["source"] for k in KINDS.values()]


def _k(kind):
    return KINDS.get(kind) or KINDS["jams"]


def _paid(status) -> str:
    return "paid" if str(status or "").lower() in ("payé", "paye", "paid") else "pending"


def _copy(ev: dict, venue: dict, kind: str = "jams") -> dict:
    k = _k(kind)
    return {
        "id": ev["id"], "jam_id": ev["id"], "event_kind": kind, "type": k["type"], "source": k["source"],
        "title": ev.get("title") or ev.get("type") or k["title"], "date": ev.get("date"),
        "start_time": ev.get("start_time"), "time": ev.get("start_time"), "end_time": ev.get("end_time"),
        "venue_id": venue.get("id"), "venue_name": venue.get("name"), "city": venue.get("city"),
        "band_name": ev.get("jam_host_name"), "status": "confirmed",
        "payment": ev.get("payment"), "amount": ev.get("amount"), "payment_method": ev.get("payment_method"),
        "payment_mode": ev.get("payment_mode"), "is_guso": ev.get("payment_method") == "guso",
        "payment_status": _paid(ev.get("payment_status")),
        # Build 323 — même format qu'un concert PRO
        "role": "artist" if kind == "spectacle" else "host",
        "cachet": __import__("utils.concert_sync", fromlist=["x"]).enrich({"amount": ev.get("amount"), "payment": ev.get("payment"),
                  "payment_method": ev.get("payment_method"), "event_kind": kind}, {}).get("cachet"),
        "series_id": ev.get("series_id"),
    }


def conditions_text(ev: dict) -> str:
    method = {"facture": "Facture", "guso": "GUSO", "promotion": "Gratuit (promotion)"}.get(ev.get("payment_method") or "", "")
    mode = {"especes": "espèces", "cheque": "chèque", "virement": "virement"}.get(ev.get("payment_mode") or "", "")
    fee = ev.get("payment") or (f"{ev['amount']:g} €" if ev.get("amount") else "")
    parts = [p for p in [f"Cachet : {fee}" if fee and ev.get("payment_method") != "promotion" else "", method, f"paiement par {mode}" if mode else ""] if p]
    return " • ".join(parts) or "Conditions à voir avec l'établissement"


async def resolve_jam_host(db, data: dict, previous: dict = None, kind: str = "jams") -> dict:
    """Valide le projet Solo choisi (coché pour ce type d'événement) et complète son nom."""
    k = _k(kind)
    # Animateur non inscrit : nom libre, aucune proposition ni notification
    if data.get("organizer_type") == "external":
        name = (data.get("jam_host_name") or "").strip()[:80]
        if not name:
            raise HTTPException(status_code=400, detail="Indiquez le nom de l'animateur")
        out = {"organizer_type": "external", "jam_host_musician_id": None, "jam_host_name": name, "jam_host_status": None}
        if k.get("name_field"):
            out[k["name_field"]] = name
        return out
    if data.get("organizer_type") != "host":
        return {"organizer_type": "venue", "jam_host_musician_id": None, "jam_host_name": None, "jam_host_status": None}
    mid = data.get("jam_host_musician_id")
    musician = await db.musicians.find_one({"id": mid}, {"_id": 0, "id": 1, "pseudo": 1, "bands": 1}) if mid else None
    solo = next((b for b in (musician or {}).get("bands") or [] if isinstance(b, dict) and b.get("band_type") == "Solo" and b.get(k["flag"])), None)
    if not solo:
        raise HTTPException(status_code=400, detail=f"Choisissez un {k['who']} inscrit dans la liste")
    same = previous and previous.get("organizer_type") == "host" and previous.get("jam_host_musician_id") == mid
    status = previous.get("jam_host_status") if same and previous.get("jam_host_status") else "pending"
    name = solo.get("name") or musician.get("pseudo")
    out = {"organizer_type": "host", "jam_host_musician_id": mid, "jam_host_name": name, "jam_host_status": status}
    if k.get("name_field"):
        out[k["name_field"]] = name
    return out


def _when(ev):
    from routes.planning import fr_date
    return fr_date(ev.get("date")) + (f" à {ev['start_time']}" if ev.get("start_time") else "")


async def _notify(db, musician_id: str, ev: dict, venue: dict, cancelled: bool = False, kind: str = "jams", dates: list = None):
    from routes.planning import create_notification, fr_date
    k = _k(kind)
    m = await db.musicians.find_one({"id": musician_id}, {"_id": 0, "user_id": 1})
    if not m:
        return
    if cancelled:
        title = f"{k['noun'].capitalize()} annulé"
        msg = f"Le {k['noun']} que vous deviez {k['verb']} chez {venue.get('name')} le {_when(ev)} est annulé ou confié à quelqu'un d'autre."
    elif dates and len(dates) > 1:
        title = f"🎤 Proposition : {len(dates)} dates de {k['noun']}"
        at = f" à {ev['start_time']}" if ev.get("start_time") else ""
        listed = ", ".join(fr_date(d) for d in dates)
        msg = (f"{venue.get('name')} vous propose {k['de_verb']} {k['the']} {len(dates)} fois{at} : {listed}. "
               f"Conditions : {conditions_text(ev)}. Acceptez ou refusez depuis votre tableau de bord (onglet Candidatures).")
    else:
        title = f"🎤 Proposition : {k['noun']}"
        msg = (f"{venue.get('name')} vous propose {k['de_verb']} {k['the']} le {_when(ev)}. "
               f"Conditions : {conditions_text(ev)}. Acceptez ou refusez depuis votre tableau de bord (onglet Candidatures).")
    await create_notification(m["user_id"], "jam_host", title, msg, "/musician?tab=my-applications",
                              data={"event_id": ev["id"], "kind": kind, "venue_id": venue.get("id"), "date": ev.get("date")})
    asyncio.create_task(_email(db, m["user_id"], title, msg, f"{kind}-{ev.get('series_id') or ev['id']}", cancelled))


async def _email(db, user_id, title, msg, key, cancelled):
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
    <a href="{app_url}/musician?tab=my-applications" style="display:inline-block;padding:14px 28px;background:linear-gradient(135deg,#38bdf8,#9333ea);color:#fff;text-decoration:none;border-radius:50px;font-weight:600">{'Voir mon planning' if cancelled else 'Accepter ou refuser'}</a>
  </div>
</div>"""
        await send_email(user["email"], title, html, from_email=f"Jam Connexion <{SENDER_EMAIL}>",
                         idempotency_key=f"host-{key}-{user_id}-{'cancel' if cancelled else 'ok'}")
    except Exception as e:
        logger.warning(f"Host email failed: {e}")


async def _remove_copy(db, musician_id, event_id):
    await db.musicians.update_one({"id": musician_id}, {"$pull": {"concerts": {"id": event_id, "source": {"$in": SOURCES}}}})


async def apply_jam_host(db, ev: dict, venue: dict, previous: dict = None, kind: str = "jams", notify: bool = True) -> None:
    """Après création / modification : proposer au nouveau projet Solo, prévenir l'ancien."""
    try:
        previous = previous or {}
        prev_id = previous.get("jam_host_musician_id") if previous.get("organizer_type") == "host" else None
        new_id = ev.get("jam_host_musician_id") if ev.get("organizer_type") == "host" else None
        if prev_id and prev_id != new_id:
            await _remove_copy(db, prev_id, ev["id"])
            if previous.get("jam_host_status") != "declined":
                await _notify(db, prev_id, ev, venue, cancelled=True, kind=kind)
        if not new_id:
            return
        if prev_id == new_id:
            if ev.get("jam_host_status") == "accepted":
                await sync_host_payment(db, ev["id"], kind)
            return
        if notify:
            await _notify(db, new_id, ev, venue, kind=kind)
    except Exception as e:
        logger.error(f"apply_jam_host failed for {ev.get('id')}: {e}")


async def respond(db, ev: dict, musician: dict, accept: bool, kind: str = "jams", notify_venue: bool = True) -> dict:
    """Le projet Solo accepte ou refuse : planning + comptabilité du musicien, notification à l'établissement."""
    from routes.planning import create_notification, fr_date
    k = _k(kind)
    status = "accepted" if accept else "declined"
    await db[kind].update_one({"id": ev["id"]}, {"$set": {"jam_host_status": status}})
    ev = {**ev, "jam_host_status": status}
    venue = await db.venues.find_one({"id": ev["venue_id"]}, {"_id": 0}) or {}
    await _remove_copy(db, musician["id"], ev["id"])
    if accept:
        await db.musicians.update_one({"id": musician["id"]}, {"$push": {"concerts": _copy(ev, venue, kind)}})
        await sync_host_payment(db, ev["id"], kind)
    if notify_venue and venue.get("user_id"):
        await create_notification(
            venue["user_id"], "jam_host_response",
            f"🎤 {k['noun'].capitalize()} confirmé" if accept else f"{k['noun'].capitalize()} refusé",
            f"{ev.get('jam_host_name')} {'a accepté' if accept else 'a refusé'} {k['de_verb']} {k['the']} du {fr_date(ev.get('date'))}."
            + ("" if accept else " Vous pouvez choisir quelqu'un d'autre."),
            "/venue", data={"event_id": ev["id"], "kind": kind, "status": status})
    return ev


async def sync_host_payment(db, event_id: str, kind: str = "jams") -> None:
    """Conditions et paiement validés par l'établissement → planning et comptabilité du projet Solo."""
    ev = await db[kind].find_one({"id": event_id}, {"_id": 0})
    if not ev or ev.get("organizer_type") != "host" or ev.get("jam_host_status") != "accepted":
        return
    m = await db.musicians.find_one({"id": ev.get("jam_host_musician_id")}, {"_id": 0, "id": 1, "user_id": 1})
    if not m:
        return
    venue = await db.venues.find_one({"id": ev["venue_id"]}, {"_id": 0, "id": 1, "name": 1, "city": 1}) or {}
    c = _copy(ev, venue, kind)
    if ev.get("host_invoice_file"):
        c["invoice_file"] = c["invoice_url"] = ev["host_invoice_file"]
    await db.musicians.update_one({"id": m["id"], "concerts.id": event_id}, {"$set": {"concerts.$": c}})
    if ev.get("payment_method") == "promotion":
        return
    amount = ev.get("amount")
    if not amount and ev.get("payment"):
        num = re.search(r"\d+(?:[.,]\d+)?", str(ev["payment"]))
        amount = float(num.group().replace(",", ".")) if num else None
    entry = {"event_id": event_id, "musician_id": m["user_id"], "event_type": _k(kind)["type"], "amount": amount,
             "payment_method": ev.get("payment_method") or "", "payment_status": c["payment_status"],
             "is_guso": ev.get("payment_method") == "guso", "notes": f"{_k(kind)['title']} — {venue.get('name', '')}"}
    if entry["is_guso"] and amount:
        from routes.musician_accounting import _calculate_guso
        entry["charges_sociales"], entry["cachet_net"] = _calculate_guso(amount)
    await db.musician_accounting.update_one(
        {"musician_id": m["user_id"], "event_id": event_id},
        {"$set": {**entry, "updated_at": datetime.now(timezone.utc)}, "$setOnInsert": {"created_at": datetime.now(timezone.utc)}},
        upsert=True)


async def remove_jam_host(db, ev: dict, venue: dict, kind: str = "jams") -> None:
    if ev.get("organizer_type") == "host" and ev.get("jam_host_musician_id"):
        await _remove_copy(db, ev["jam_host_musician_id"], ev["id"])
        if ev.get("jam_host_status") != "declined":
            await _notify(db, ev["jam_host_musician_id"], ev, venue, cancelled=True, kind=kind)


async def search_jam_hosts(db, query: str, limit: int = 8, kind: str = "jams", include_test: bool = False) -> list:
    from utils.visibility import public_musicians_filter
    flag = _k(kind)["flag"]
    q = (query or "").strip().lower()
    base = {} if include_test else await public_musicians_filter(db)  # Build 322 — un compte de test voit les musiciens de test
    out = []
    async for m in db.musicians.find({**base, "bands": {"$elemMatch": {"band_type": "Solo", flag: True}}},
                                     {"_id": 0, "id": 1, "pseudo": 1, "city": 1, "profile_image": 1, "bands": 1, "music_styles": 1}):
        solo = next((b for b in m.get("bands") or [] if isinstance(b, dict) and b.get("band_type") == "Solo" and b.get(flag)), None)
        name = (solo or {}).get("name") or m.get("pseudo") or ""
        if q and q not in name.lower() and q not in (m.get("pseudo") or "").lower():
            continue
        out.append({"musician_id": m["id"], "name": name, "pseudo": m.get("pseudo"), "city": (solo or {}).get("city") or m.get("city"),
                    "photo": (solo or {}).get("photo") or m.get("profile_image"),
                    "music_styles": (solo or {}).get("music_styles") or m.get("music_styles") or []})
        if len(out) >= limit:
            break
    return out
