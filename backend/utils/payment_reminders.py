"""Build 327d — rappel à l'établissement : prestation passée depuis 7 jours encore « Paiement en attente »."""
import html
import logging
import os
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)
KINDS = {"concerts": "Concert", "jams": "Bœuf", "karaoke": "Karaoké", "spectacle": "Spectacle"}


def _fr(d: str) -> str:
    try:
        return datetime.strptime(d[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:  # noqa: BLE001
        return d or ""


def _due_query(today):
    return {"date": {"$lte": (today - timedelta(days=7)).isoformat(), "$gte": (today - timedelta(days=90)).isoformat()},
            "payment_status": {"$in": ["pending", None]}, "status": {"$nin": ["cancelled", "canceled"]},
            "payment_reminder_sent": {"$ne": True}, "amount": {"$nin": [None, 0, "", "0"]}}


async def send_payment_reminders(db, today=None) -> int:
    from routes.planning import create_notification
    from utils.email import send_email
    from utils.venue_welcome import _p, _button, _ul, _wrap, ASSETS_BASE
    today = today or datetime.now(timezone.utc).date()
    by_venue = {}
    for col, label in KINDS.items():
        async for e in db[col].find(_due_query(today), {"_id": 0, "id": 1, "venue_id": 1, "date": 1, "title": 1, "amount": 1, "bands": 1, "artist_name": 1}):
            by_venue.setdefault(e.get("venue_id"), []).append((col, label, e))
    sent = 0
    base = os.environ["APP_URL"].rstrip("/")
    for vid, items in by_venue.items():
        venue = await db.venues.find_one({"id": vid}, {"_id": 0, "user_id": 1, "name": 1})
        if not venue:
            continue
        # Marqué avant l'envoi : jamais deux rappels pour la même prestation, même si le job est relancé
        for col, _l, e in items:
            await db[col].update_one({"id": e["id"]}, {"$set": {"payment_reminder_sent": True,
                                                              "payment_reminder_at": datetime.now(timezone.utc).isoformat()}})
        n = len(items)
        msg = f"{n} prestation{'s' if n > 1 else ''} passée{'s' if n > 1 else ''} depuis plus de 7 jours {'sont' if n > 1 else 'est'} encore « Paiement en attente »."
        await create_notification(venue["user_id"], "payment_reminder", "💶 Paiement en attente", msg, "/venue?tab=accounting")
        u = await db.users.find_one({"id": venue["user_id"]}, {"_id": 0, "email": 1})
        if not (u or {}).get("email"):
            continue
        lines = []
        for _c, label, e in sorted(items, key=lambda x: x[2].get("date") or "")[:15]:
            who = e.get("artist_name") or ", ".join(b.get("name", "") for b in (e.get("bands") or []) if isinstance(b, dict)) or e.get("title") or ""
            lines.append(f"{label} du <strong>{_fr(e.get('date'))}</strong>{(' — ' + html.escape(who)) if who else ''} · {e.get('amount')} €")
        body = (_p(f"Bonjour {html.escape(venue.get('name') or '')},")
                + _p(msg + " Si le règlement a été fait, marquez-le simplement « Payé » ; sinon pensez à régler l'artiste.")
                + _ul(lines)
                + _button("Mettre à jour mes paiements", f"{base}/venue?tab=accounting")
                + _p("Ce rappel n'est envoyé qu'une seule fois par prestation."))
        try:
            await send_email(u["email"], "💶 Paiement en attente pour une prestation passée",
                             _wrap("Paiement en attente", msg, body, f"{ASSETS_BASE}/email/logo-jamconnexion.png"))
            sent += 1
        except Exception as ex:  # noqa: BLE001
            logger.warning(f"[payment_reminder] {vid}: {type(ex).__name__}")
    return sent
