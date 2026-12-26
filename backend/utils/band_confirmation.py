"""Build 327x — date ajoutée par un établissement à un groupe inscrit : l'administrateur du groupe confirme ou décline."""
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

# Build 327y — motifs de refus proposés au groupe
DECLINE_REASONS = {"indisponible": "indisponible à cette date", "cachet": "cachet insuffisant",
                   "distance": "trop loin", "autre": "autre raison"}


async def request_confirmation(db, band_ids: list, concert: dict, venue: dict) -> None:
    """Marque la date « à confirmer » pour chaque groupe rattaché et prévient son administrateur."""
    from routes.bands import _band_people
    from routes.planning import create_notification
    if not band_ids:
        return
    now = datetime.now(timezone.utc).isoformat()
    await db.concerts.update_one({"id": concert["id"]}, {"$set": {
        **{f"band_confirmations.{b}": "pending" for b in band_ids},
        **{f"band_confirmation_requested_at.{b}": now for b in band_ids}}})
    for bid in band_ids:
        try:
            name, admins, _m = await _band_people(bid)
            for uid in admins:
                await create_notification(
                    uid, "band_confirmation", f"📅 Date à confirmer — {name}",
                    f"{venue.get('name', 'Un établissement')} a ajouté « {name} » le {concert.get('date')}"
                    f"{' à ' + concert['start_time'] if concert.get('start_time') else ''}. Confirmez ou déclinez depuis le planning du groupe.",
                    link=f"/musician?tab=profile&band={bid}", data={"event_id": concert["id"], "band_id": bid})
        except Exception as e:
            logger.warning(f"band confirmation notify failed: {e}")


async def answer(db, band_id: str, concert: dict, accept: bool, band_name: str, reason: str = None, comment: str = "") -> dict:
    from routes.planning import create_notification
    cid = concert["id"]
    if accept:
        await db.concerts.update_one({"id": cid}, {"$set": {f"band_confirmations.{band_id}": "confirmed"}})
    else:
        bands = [b for b in (concert.get("bands") or []) if not (isinstance(b, dict) and band_id in (b.get("id"), b.get("band_id")))]
        ids = [b.get("id") for b in bands if isinstance(b, dict) and b.get("id")]
        await db.concerts.update_one({"id": cid}, {
            "$set": {"bands": bands, "band_id": ids[0] if ids else None, "band_ids": ids},
            "$unset": {f"band_confirmations.{band_id}": ""},
            "$push": {"band_declines": {"band_id": band_id, "name": band_name, "reason": reason, "comment": comment,
                                        "at": datetime.now(timezone.utc).isoformat()}}})
    venue = await db.venues.find_one({"id": concert.get("venue_id")}, {"_id": 0, "user_id": 1})
    if venue and venue.get("user_id"):
        await create_notification(
            venue["user_id"], "band_confirmation_answer",
            f"{'✅' if accept else '❌'} {band_name} {'a confirmé' if accept else 'a décliné'} le {concert.get('date')}",
            f"« {band_name} » {'confirme sa venue' if accept else 'ne peut pas jouer et a été retiré du concert'}"
            f"{' : ' + concert['title'] if concert.get('title') else ''}."
            + ("" if accept else f" Motif : {DECLINE_REASONS.get(reason, 'non précisé')}{' — « ' + comment + ' »' if comment else ''}."),
            link="/venue?tab=concerts", data={"event_id": cid, "band_id": band_id})
    return {"band_confirmation": "confirmed" if accept else "declined"}


async def send_confirmation_reminders(db, days: int = 3) -> int:
    """Build 327z — relance unique de l'administrateur si la date n'est pas confirmée après 3 jours (cron quotidien)."""
    import html
    import os
    from routes.bands import _band_people
    from routes.planning import create_notification
    from utils.email import send_email
    from utils.venue_welcome import _p, _button, _wrap, ASSETS_BASE
    now = datetime.now(timezone.utc)
    cutoff, today = (now - timedelta(days=days)).isoformat(), now.date().isoformat()
    base = os.environ["APP_URL"].rstrip("/")
    sent = 0
    async for c in db.concerts.find({"band_confirmations": {"$exists": True}, "date": {"$gte": today}, "status": {"$ne": "cancelled"}},
                                    {"_id": 0}):
        for bid, st in (c.get("band_confirmations") or {}).items():
            asked = (c.get("band_confirmation_requested_at") or {}).get(bid) or c.get("created_at") or ""
            if st != "pending" or asked > cutoff or (c.get("band_confirmation_reminded") or {}).get(bid):
                continue
            await db.concerts.update_one({"id": c["id"]}, {"$set": {f"band_confirmation_reminded.{bid}": now.isoformat()}})
            venue = await db.venues.find_one({"id": c.get("venue_id")}, {"_id": 0, "name": 1}) or {}
            name, admins, _m = await _band_people(bid)
            msg = (f"{venue.get('name', 'Un établissement')} attend votre réponse pour le {c.get('date')}"
                   f"{' à ' + c['start_time'] if c.get('start_time') else ''}. Confirmez ou déclinez depuis le planning du groupe.")
            for uid in admins:
                try:
                    await create_notification(uid, "band_confirmation", f"⏰ Rappel : date à confirmer — {name}", msg,
                                              link=f"/musician?tab=profile&band={bid}", data={"event_id": c["id"], "band_id": bid})
                    u = await db.users.find_one({"id": uid}, {"_id": 0, "email": 1})
                    if (u or {}).get("email"):
                        body = (_p(f"Bonjour,") + _p(html.escape(msg))
                                + _button("Répondre dans le planning du groupe", f"{base}/musician?tab=profile&band={bid}")
                                + _p("Sans réponse de votre part, la date reste « en attente » pour l'établissement. Ce rappel n'est envoyé qu'une fois."))
                        await send_email(u["email"], f"⏰ Date à confirmer — {name}",
                                         _wrap("Date à confirmer", msg, body, f"{ASSETS_BASE}/email/logo-jamconnexion.png"))
                    sent += 1
                except Exception as e:  # noqa: BLE001
                    logger.warning(f"[band_confirmation_reminder] {c['id']}/{bid}: {type(e).__name__}")
    return sent
