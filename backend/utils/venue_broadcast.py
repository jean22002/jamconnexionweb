"""Build 327k — notifications d'établissement : musiciens du département + quota de 3 messages (et non de destinataires) par semaine."""
from datetime import datetime, timezone, timedelta

from utils.france_departments import department_info, neighbor_departments, DEPARTEMENTS

WEEKLY_LIMIT = 3


def venue_department(venue: dict):
    code, nom, _r = department_info(venue.get("department") or venue.get("postal_code"))
    return code, nom


def neighbors_of(venue: dict) -> list:
    code, _ = venue_department(venue)
    return [{"code": c, "name": DEPARTEMENTS[c][0]} for c in neighbor_departments(code) if c in DEPARTEMENTS]


async def department_musicians(db, venue: dict, neighbors: bool = False) -> list:
    code, _nom = venue_department(venue)
    if not code:
        return []
    codes = {code, *(neighbor_departments(code) if neighbors else [])}
    from utils.visibility import public_musicians_filter
    out = []
    async for m in db.musicians.find(await public_musicians_filter(db),
                                     {"_id": 0, "user_id": 1, "department": 1, "postal_code": 1}):
        if m.get("user_id") and department_info(m.get("department") or m.get("postal_code"))[0] in codes:
            out.append(m["user_id"])
    return out


async def weekly_used(db, user_id: str) -> tuple:
    """(messages envoyés sur 7 jours glissants, date du plus ancien)."""
    since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    dates = [b["created_at"] async for b in db.venue_broadcasts.find(
        {"sender_id": user_id, "created_at": {"$gte": since}}, {"_id": 0, "created_at": 1})]
    # anciens envois (avant le journal) : un message = même texte, même minute
    legacy = set()
    async for n in db.notifications.find({"sender_id": user_id, "type": "broadcast", "broadcast_id": {"$exists": False},
                                          "created_at": {"$gte": since}}, {"_id": 0, "message": 1, "created_at": 1}):
        key = (n.get("message"), (n.get("created_at") or "")[:16])
        if key not in legacy:
            legacy.add(key)
            dates.append(n.get("created_at") or "")
    dates.sort()
    return len(dates), (dates[0] if dates else None)


async def check_quota(db, user_id: str) -> None:
    from fastapi import HTTPException
    used, _ = await weekly_used(db, user_id)
    if used >= WEEKLY_LIMIT:
        raise HTTPException(status_code=429, detail=(
            f"Limite hebdomadaire atteinte : vous avez déjà envoyé {used} messages cette semaine. "
            f"Maximum autorisé : {WEEKLY_LIMIT} messages/semaine. Réessayez dans quelques jours."))


async def log_broadcast(db, user_id: str, broadcast_id: str, target: str, message: str, recipients: int) -> None:
    await db.venue_broadcasts.insert_one({"id": broadcast_id, "sender_id": user_id, "target": target, "message": message[:500],
                                          "recipients_count": recipients, "created_at": datetime.now(timezone.utc).isoformat()})
