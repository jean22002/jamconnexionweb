"""Build 327z — relance unique de l'admin du groupe après 3 jours sans confirmation."""
import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from test_tech_sheets_b324y import _test_db

load_dotenv("/app/backend/.env")


def test_reminder_sent_once_after_3_days(monkeypatch):
    import sys
    sys.path.insert(0, "/app/backend")
    from motor.motor_asyncio import AsyncIOMotorClient
    import routes.planning as P
    import utils.email as E
    from utils import band_confirmation as BC
    db = _test_db()
    u = db.users.find_one({"email": "musicien.test@jamconnexion-test.fr"})
    bid, cid = f"band_TEST_{uuid.uuid4().hex[:8]}", f"TEST_{uuid.uuid4()}"
    db.musicians.update_one({"user_id": u["id"]}, {"$push": {"bands": {"id": bid, "band_id": bid, "name": "TEST_ Relance", "admin_id": u["id"]}}})
    old = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
    fresh = datetime.now(timezone.utc).isoformat()
    future = (datetime.now(timezone.utc) + timedelta(days=20)).date().isoformat()
    db.concerts.insert_many([
        {"id": cid, "venue_id": "x", "date": future, "status": "confirmed", "band_confirmations": {bid: "pending"},
         "band_confirmation_requested_at": {bid: old}},
        {"id": cid + "b", "venue_id": "x", "date": future, "status": "confirmed", "band_confirmations": {bid: "pending"},
         "band_confirmation_requested_at": {bid: fresh}}])
    calls = []

    async def fake_notif(uid, t, title, msg, **k):
        calls.append((uid, k.get("data", {}).get("event_id")))

    async def fake_mail(*a, **k):
        return True
    monkeypatch.setattr(P, "create_notification", fake_notif)
    monkeypatch.setattr(E, "send_email", fake_mail)

    async def run():
        mdb = AsyncIOMotorClient(os.environ["MONGO_URL"])["jamconnexion_test"]
        import routes.bands as RB
        monkeypatch.setattr(RB, "db", mdb, raising=False)
        first = await BC.send_confirmation_reminders(mdb)
        second = await BC.send_confirmation_reminders(mdb)
        return first, second
    try:
        first, second = asyncio.run(run())
        assert (u["id"], cid) in calls and (u["id"], cid + "b") not in calls
        assert second == 0 and first >= 1
    finally:
        db.concerts.delete_many({"id": {"$in": [cid, cid + "b"]}})
        db.musicians.update_one({"user_id": u["id"]}, {"$pull": {"bands": {"id": bid}}})
