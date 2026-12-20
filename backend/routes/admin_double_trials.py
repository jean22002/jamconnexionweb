"""Build 320zj — établissements ayant cumulé l'essai d'inscription et un essai Stripe (lecture seule)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from routes.reports import get_admin_user
from utils.db import db
from utils.trial_guard import signup_trial_end

router = APIRouter(prefix="/admin/trials", tags=["Admin"])


def _mask(email: str) -> str:
    name, _, dom = (email or "").partition("@")
    return f"{name[:2]}***@{dom}" if dom else "***"


def _dt(v):
    if not v:
        return None
    d = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


@router.get("/double")
async def double_trials(_: dict = Depends(get_admin_user)):
    rows, total, subscribed = [], 0, 0
    async for u in db.users.find({"role": "venue"}, {"_id": 0, "password": 0}):
        total += 1
        venue = await db.venues.find_one({"user_id": u["id"]}, {"_id": 0}) or {}
        if not (u.get("stripe_subscription_id") or venue.get("stripe_subscription_id")):
            continue
        subscribed += 1
        stripe_end = _dt(venue.get("stripe_trial_end") or u.get("subscription_trial_end"))
        tx = await db.payment_transactions.find_one({"user_id": u["id"], "trial_days": {"$gt": 0}}, {"_id": 0}, sort=[("created_at", 1)])
        signup_end = signup_trial_end(u)
        if not stripe_end and not tx:
            continue
        extra = (stripe_end - signup_end).days if stripe_end and signup_end else None
        rows.append({
            "name": venue.get("name") or u.get("name"),
            "email": _mask(u.get("email")),
            "signup_date": u.get("created_at"),
            "signup_trial_end": signup_end.isoformat() if signup_end else None,
            "subscribed_at": (tx or {}).get("created_at") or u.get("subscription_started"),
            "stripe_trial_end": stripe_end.isoformat() if stripe_end else None,
            "stripe_trial_days": (tx or {}).get("trial_days"),
            "billing_cycle": venue.get("billing_cycle") or (tx or {}).get("billing_cycle"),
            "status": venue.get("stripe_subscription_status") or u.get("subscription_status"),
            "extra_days": extra if extra and extra > 0 else 0,
        })
    rows.sort(key=lambda r: -r["extra_days"])
    return {"total_venues": total, "subscribed": subscribed, "affected": sum(1 for r in rows if r["extra_days"] > 0), "rows": rows}
