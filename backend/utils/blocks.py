"""Build 303 — blocage : aucun échange entre deux utilisateurs dont l'un a bloqué l'autre."""
from fastapi import HTTPException


async def is_blocked_between(db, a: str, b: str) -> bool:
    if not a or not b or a == b:
        return False
    return bool(await db.blocked_users.find_one({
        "$or": [
            {"blocker_id": a, "blocked_id": b},
            {"blocker_id": b, "blocked_id": a},
        ]
    }, {"_id": 1}))


async def ensure_not_blocked(db, a: str, b: str):
    if await is_blocked_between(db, a, b):
        raise HTTPException(status_code=403, detail={
            "code": "USER_BLOCKED",
            "message": "Action impossible : l'un de vous a bloqué l'autre.",
        })
