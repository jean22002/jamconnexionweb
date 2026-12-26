"""Build 327s — un membre ayant rejoint par code voit le planning (y compris concerts passés)."""
import uuid
import requests
from test_tech_sheets_b324y import _test_db, BASE_URL

PWD = "JcTest-qwvfEhPsrAPa"


def _login(email):
    return {"Authorization": "Bearer " + requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PWD}).json()["token"]}


def test_joined_member_sees_band_planning_with_past_concert():
    db = _test_db()
    admin_h, member_h = _login("musicien.pro.test@jamconnexion-test.fr"), _login("musicien.test@jamconnexion-test.fr")
    admin_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=admin_h).json()["id"]
    member_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=member_h).json()["id"]
    bid, cid = f"band_TEST_{uuid.uuid4().hex[:8]}", f"TEST_{uuid.uuid4()}"
    band = {"id": bid, "band_id": bid, "name": "TEST_ Les Taloches", "admin_id": admin_uid, "members": []}
    db.musicians.update_one({"user_id": admin_uid}, {"$push": {"bands": band}})
    db.musicians.update_one({"user_id": member_uid}, {"$push": {"bands": dict(band)}})
    db.concerts.insert_one({"id": cid, "venue_id": "x", "date": "2026-12-23", "title": "TEST_ passé", "status": "confirmed",
                            "bands": [{"id": bid, "name": "TEST_ Les Taloches"}], "created_at": "2026-12-01T00:00:00+00:00"})
    try:
        for h in (admin_h, member_h):
            r = requests.get(f"{BASE_URL}/api/bands/{bid}/events", params={"month": 12, "year": 2026}, headers=h)
            assert r.status_code == 200, r.text
            assert any(e.get("id") == cid for e in r.json())
    finally:
        db.musicians.update_many({}, {"$pull": {"bands": {"id": bid}}})
        db.concerts.delete_one({"id": cid})


def test_code_joined_member_without_admin_id_is_not_admin():
    db = _test_db()
    admin_h, member_h = _login("musicien.pro.test@jamconnexion-test.fr"), _login("musicien.test@jamconnexion-test.fr")
    admin_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=admin_h).json()["id"]
    member_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=member_h).json()["id"]
    bid = f"band_TEST_{uuid.uuid4().hex[:8]}"
    db.musicians.update_one({"user_id": admin_uid}, {"$push": {"bands": {"id": bid, "band_id": bid, "name": "TEST_ B", "members": []}}})
    db.musicians.update_one({"user_id": member_uid}, {"$push": {"bands": {"id": bid, "band_id": bid, "name": "TEST_ B", "admin_id": None}}})
    db.band_invite_codes.insert_one({"id": f"TEST_{bid}", "band_id": bid, "code": "TESTCODE", "used_by": [member_uid]})
    try:
        me_admin = requests.get(f"{BASE_URL}/api/bands/{bid}/me", headers=admin_h).json()
        me_member = requests.get(f"{BASE_URL}/api/bands/{bid}/me", headers=member_h).json()
        assert me_admin["is_admin"] is True and me_member["is_admin"] is False
        assert requests.get(f"{BASE_URL}/api/bands/{bid}/events", headers=member_h).status_code == 200
    finally:
        db.musicians.update_many({}, {"$pull": {"bands": {"id": bid}}})
        db.band_invite_codes.delete_one({"id": f"TEST_{bid}"})
