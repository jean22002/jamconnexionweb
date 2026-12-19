"""Build 320d — les copies de concerts du musicien suivent les modifications et annulations de l'établissement."""
import logging

logger = logging.getLogger(__name__)

FIELDS = ("date", "start_time", "end_time", "title", "status")


def accountable(concerts: list) -> list:
    """Comptabilité / GUSO : ni concerts ajoutés manuellement, ni concerts annulés."""
    return [c for c in concerts or [] if isinstance(c, dict) and c.get("source") != "manual" and c.get("status") != "cancelled"]


async def sync_concert_copies(db, event_id: str, src: dict) -> None:
    fields = {k: src[k] for k in FIELDS if src.get(k) not in (None, "")}
    if not event_id or not fields:
        return
    for arr in ("concerts", "upcoming_concerts"):
        await db.musicians.update_many(
            {f"{arr}.id": event_id},
            {"$set": {f"{arr}.$[e].{k}": v for k, v in fields.items()}},
            array_filters=[{"e.id": event_id}],
        )
    if fields.get("status") == "cancelled":
        # Annulé : le cachet en attente ne compte plus (un cachet déjà payé reste tel quel)
        await db.musicians.update_many(
            {"concerts.id": event_id},
            {"$set": {"concerts.$[e].payment_status": "canceled"}},
            array_filters=[{"e.id": event_id, "e.payment_status": "pending"}],
        )


async def sync_slot_events(db, slot: dict) -> None:
    """Créneau modifié après acceptation : événements générés + copies chez les musiciens."""
    fields = {"date": slot.get("date"), "start_time": slot.get("time") or slot.get("start_time"), "end_time": slot.get("end_time")}
    fields = {k: v for k, v in fields.items() if v}
    if not slot.get("id") or not fields:
        return
    for coll in ("concerts", "karaoke", "spectacle"):
        async for ev in db[coll].find({"planning_slot_id": slot["id"]}, {"_id": 0, "id": 1}):
            await db[coll].update_one({"id": ev["id"]}, {"$set": fields})
            await sync_concert_copies(db, ev["id"], fields)
    for arr in ("concerts", "upcoming_concerts"):
        await db.musicians.update_many(
            {f"{arr}.planning_slot_id": slot["id"]},
            {"$set": {f"{arr}.$[e].{k}": v for k, v in fields.items()}},
            array_filters=[{"e.planning_slot_id": slot["id"]}],
        )
