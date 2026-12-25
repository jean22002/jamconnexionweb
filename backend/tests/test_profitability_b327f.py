"""Build 327f — historique & rentabilité + montant requis pour « payé »."""
import uuid
import requests
from test_tech_sheets_b324y import _test_db, BASE_URL


def _h():
    t = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "test.etablissement@jamconnexion-test.fr", "password": "Jc-g28_WZrkYDxzzqNt"}).json()["token"]
    return {"Authorization": f"Bearer {t}"}


def test_history_profitability_and_amount_required():
    db, h = _test_db(), _h()
    me = requests.get(f"{BASE_URL}/api/auth/me", headers=h).json()
    venue = db.venues.find_one({"user_id": me["id"]})
    mus = db.musicians.find_one({})
    ids = {k: f"TEST_{uuid.uuid4()}" for k in ("concerts", "karaoke")}
    base = {"venue_id": venue["id"], "date": "2026-11-15", "start_time": "20:00", "payment_status": "pending",
            "status": "confirmed", "created_at": "2026-11-01T00:00:00+00:00"}
    db.concerts.insert_one({**base, "id": ids["concerts"], "title": "TEST_ histo", "bands": []})
    db.karaoke.insert_one({**base, "id": ids["karaoke"], "title": "TEST_ karaoke histo", "amount": 120})
    db.musicians.update_one({"id": mus["id"]}, {"$push": {"concerts": {"id": ids["concerts"], "date": "2026-11-15", "payment_status": "pending"}}})
    try:
        past = requests.get(f"{BASE_URL}/api/venues/me/past-events", headers=h).json()
        got = {e["id"]: e for e in past}
        assert ids["concerts"] in got and ids["karaoke"] in got
        assert got[ids["karaoke"]]["type"] == "karaoke" and got[ids["karaoke"]]["profitability"]["artist_cost"] == 120
        r = requests.patch(f"{BASE_URL}/api/events/concert/{ids['concerts']}/payment-status", json={"payment_status": "paid"}, headers=h)
        assert r.status_code == 422
        r = requests.patch(f"{BASE_URL}/api/events/concert/{ids['concerts']}/payment-status", json={"payment_status": "paid", "amount": 300}, headers=h)
        assert r.status_code == 200 and r.json()["amount"] == 300
        r = requests.put(f"{BASE_URL}/api/venues/me/events/concert/{ids['concerts']}/profitability",
                         json={"revenue": 1000, "other_costs": 150, "artist_cost": 350, "notes": "ok"}, headers=h)
        assert r.status_code == 200, r.text
        p = r.json()["profitability"]
        assert p["expenses"] == 500 and p["profit"] == 500 and p["filled"]
        assert db.concerts.find_one({"id": ids["concerts"]})["amount"] == 350
        copy = next(c for c in db.musicians.find_one({"id": mus["id"]})["concerts"] if c["id"] == ids["concerts"])
        assert copy["amount"] == 350 and copy["cachet"] == 350 and copy["payment_status"] == "paid"
        acc = requests.get(f"{BASE_URL}/api/accounting/events", headers=h).json()
        rows = acc if isinstance(acc, list) else acc.get("events", [])
        assert any(e.get("id") == ids["concerts"] and float(e.get("amount")) == 350 for e in rows)
    finally:
        db.concerts.delete_one({"id": ids["concerts"]})
        db.karaoke.delete_one({"id": ids["karaoke"]})
        db.musicians.update_one({"id": mus["id"]}, {"$pull": {"concerts": {"id": ids["concerts"]}}})
