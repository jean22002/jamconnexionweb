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


@router.get("/winback")
async def winback_stats(_: dict = Depends(get_admin_user)):
    """Build 320zm — relances envoyées et comptes réabonnés après une relance."""
    per_user = {}
    async for l in db.winback_log.find({}, {"_id": 0}).sort("sent_at", 1):
        p = per_user.setdefault(l["user_id"], {"role": l["role"], "first": l["sent_at"], "last": l["sent_at"], "count": 0})
        p["count"] += 1
        p["last"] = l["sent_at"]
    stats = {r: {"sent": 0, "accounts": 0, "second": 0, "resubscribed": 0} for r in ("venue", "musician")}
    rows = []
    for uid, p in per_user.items():
        u = await db.users.find_one({"id": uid}, {"_id": 0, "email": 1, "name": 1, "has_active_subscription": 1, "subscription_started": 1, "winback_opt_out": 1}) or {}
        if p["role"] == "musician":
            m = await db.musicians.find_one({"user_id": uid}, {"_id": 0, "subscription_tier": 1}) or {}
            active = m.get("subscription_tier") == "pro"
        else:
            active = bool(u.get("has_active_subscription"))
        started = _dt(u.get("subscription_started"))
        back = active and started and started > _dt(p["first"])
        st = stats[p["role"]]
        st["sent"] += p["count"]
        st["accounts"] += 1
        st["second"] += p["count"] >= 2
        st["resubscribed"] += bool(back)
        rows.append({"name": u.get("name"), "email": _mask(u.get("email")), "role": p["role"], "count": p["count"],
                     "last": p["last"], "resubscribed_at": started.isoformat() if back else None, "opt_out": bool(u.get("winback_opt_out"))})
    for st in stats.values():
        st["rate"] = round(100 * st["resubscribed"] / st["accounts"]) if st["accounts"] else 0
    rows.sort(key=lambda r: r["last"], reverse=True)
    return {"stats": stats, "rows": rows[:200]}
