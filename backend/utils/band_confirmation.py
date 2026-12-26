"""Build 327x — date ajoutée par un établissement à un groupe inscrit : l'administrateur du groupe confirme ou décline."""
import logging
from datetime import datetime, timezone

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
    await db.concerts.update_one({"id": concert["id"]}, {"$set": {f"band_confirmations.{b}": "pending" for b in band_ids}})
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
