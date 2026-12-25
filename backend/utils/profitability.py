"""Build 327f — Historique & rentabilité : événements passés, cachet (comptabilité) + frais + recettes saisis par l'établissement."""
from datetime import datetime, timezone

from utils.concert_sync import _num

KINDS = {"concert": "concerts", "jam": "jams", "karaoke": "karaoke", "spectacle": "spectacle"}


def artist_cost(ev: dict) -> float:
    if ev.get("payment_method") == "promotion":
        return 0.0
    return _num(ev.get("amount")) or _num(ev.get("payment")) or 0.0


def compute(ev: dict) -> dict:
    p = ev.get("profitability") if isinstance(ev.get("profitability"), dict) else {}
    revenue = _num(p.get("revenue")) or 0.0
    other = _num(p.get("other_costs")) or 0.0
    cost = artist_cost(ev)
    return {
        "revenue": round(revenue, 2), "artist_cost": round(cost, 2), "other_costs": round(other, 2),
        "expenses": round(cost + other, 2), "profit": round(revenue - cost - other, 2),
        "notes": p.get("notes") or "", "filled": "revenue" in p,
    }


async def past_events(db, venue_id: str) -> list:
    today = datetime.now(timezone.utc).date().isoformat()
    out = []
    for kind, col in KINDS.items():
        async for ev in db[col].find({"venue_id": venue_id, "date": {"$lte": today}}, {"_id": 0}).sort("date", -1).limit(500):
            if ev.get("status") == "cancelled" and ev.get("payment_status") != "paid":
                continue
            ev["type"] = kind
            ev["profitability"] = compute(ev)
            out.append(ev)
    out.sort(key=lambda e: e.get("date") or "", reverse=True)
    return out
