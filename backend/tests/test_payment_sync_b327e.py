"""Build 327e — paiement modifié par l'établissement → copie et comptabilité de l'artiste."""
import uuid
import requests
from test_tech_sheets_b324y import _test_db, BASE_URL

VENUE = ("test.etablissement@jamconnexion-test.fr", "Jc-g28_WZrkYDxzzqNt")


def _h():
    t = requests.post(f"{BASE_URL}/api/auth/login", json={"email": VENUE[0], "password": VENUE[1]}).json()["token"]
    return {"Authorization": f"Bearer {t}"}


def test_quick_pay_and_edit_sync_artist_copy():
    db, h = _test_db(), _h()
    me = requests.get(f"{BASE_URL}/api/auth/me", headers=h).json()
    venue = db.venues.find_one({"user_id": me["id"]})
    mus = db.musicians.find_one({"pseudo": {"$regex": "^TEST"}}) or db.musicians.find_one({})
    cid = f"TEST_{uuid.uuid4()}"
    db.concerts.insert_one({"id": cid, "venue_id": venue["id"], "date": "2026-11-20", "title": "TEST_ sync",
                            "amount": 200, "payment_method": "facture", "payment_mode": "virement",
                            "payment_status": "pending", "status": "confirmed", "bands": [], "created_at": "2026-11-01T00:00:00+00:00"})
    db.musicians.update_one({"id": mus["id"]}, {"$push": {"concerts": {"id": cid, "date": "2026-11-20", "amount": 200,
                            "cachet": 200, "payment_status": "pending", "venue_id": venue["id"]}}})
    try:
        r = requests.patch(f"{BASE_URL}/api/events/concert/{cid}/payment-status", json={"payment_status": "paid"}, headers=h)
        assert r.status_code == 200
        copy = next(c for c in db.musicians.find_one({"id": mus["id"]})["concerts"] if c["id"] == cid)
        assert copy["payment_status"] == "paid"
        r = requests.patch(f"{BASE_URL}/api/concerts/{cid}", json={"amount": 350, "payment_status": "pending"}, headers=h)
        assert r.status_code == 200, r.text
        copy = next(c for c in db.musicians.find_one({"id": mus["id"]})["concerts"] if c["id"] == cid)
        assert copy["payment_status"] == "pending" and copy["amount"] == 350 and copy["cachet"] == 350
        acc = requests.get(f"{BASE_URL}/api/accounting/events", headers=h).json()
        assert any(e.get("id") == cid and e.get("payment_status") == "pending" for e in (acc if isinstance(acc, list) else acc.get("events", [])))
    finally:
        db.concerts.delete_one({"id": cid})
        db.musicians.update_one({"id": mus["id"]}, {"$pull": {"concerts": {"id": cid}}})
