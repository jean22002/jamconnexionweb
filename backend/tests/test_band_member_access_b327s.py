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


def test_manual_concert_with_listed_band_shows_in_band_planning():
    db = _test_db()
    venue_h = {"Authorization": "Bearer " + requests.post(f"{BASE_URL}/api/auth/login", json={"email": "test.etablissement@jamconnexion-test.fr", "password": "Jc-g28_WZrkYDxzzqNt"}).json()["token"]}
    admin_h, member_h = _login("musicien.pro.test@jamconnexion-test.fr"), _login("musicien.test@jamconnexion-test.fr")
    admin_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=admin_h).json()["id"]
    member_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=member_h).json()["id"]
    bid = f"band_TEST_{uuid.uuid4().hex[:8]}"
    band = {"id": bid, "band_id": bid, "name": f"TEST_ Liste {bid[-4:]}", "admin_id": admin_uid}
    db.musicians.update_one({"user_id": admin_uid}, {"$push": {"bands": band}})
    db.musicians.update_one({"user_id": member_uid}, {"$push": {"bands": dict(band)}})
    cid = None
    try:
        found = requests.get(f"{BASE_URL}/api/bands/search", params={"query": band["name"]}).json()
        hit = next(b for b in found if (b.get("id") or b.get("band_id")) == bid)
        r = requests.post(f"{BASE_URL}/api/concerts", headers=venue_h, json={
            "date": "2027-02-14", "start_time": "21:00", "end_time": "23:00", "title": "TEST_ manuel",
            "bands": [{"name": hit["name"], "id": hit.get("id") or hit.get("band_id"), "musician_id": hit.get("musician_id")}]})
        assert r.status_code == 200, r.text
        cid = r.json()["id"]
        assert db.concerts.find_one({"id": cid})["band_id"] == bid
        ev = requests.get(f"{BASE_URL}/api/bands/{bid}/events", params={"month": 2, "year": 2027}, headers=member_h).json()
        assert any(e.get("id") == cid for e in ev)
        assert db.notifications.count_documents({"recipient_id": member_uid, "data.event_id": cid}) >= 1 or \
            db.notifications.count_documents({"user_id": member_uid, "data.event_id": cid}) >= 1
    finally:
        db.musicians.update_many({}, {"$pull": {"bands": {"id": bid}}})
        if cid:
            db.concerts.delete_one({"id": cid})
            db.notifications.delete_many({"data.event_id": cid})


def test_edit_concert_relinks_band():
    db = _test_db()
    venue_h = {"Authorization": "Bearer " + requests.post(f"{BASE_URL}/api/auth/login", json={"email": "test.etablissement@jamconnexion-test.fr", "password": "Jc-g28_WZrkYDxzzqNt"}).json()["token"]}
    member_h = _login("musicien.test@jamconnexion-test.fr")
    member_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=member_h).json()["id"]
    bid = f"band_TEST_{uuid.uuid4().hex[:8]}"
    db.musicians.update_one({"user_id": member_uid}, {"$push": {"bands": {"id": bid, "band_id": bid, "name": "TEST_ Relink", "admin_id": member_uid}}})
    cid = None
    try:
        r = requests.post(f"{BASE_URL}/api/concerts", headers=venue_h, json={"date": "2027-03-01", "start_time": "21:00", "end_time": "23:00", "title": "TEST_ relink", "bands": [{"name": "TEST_ Relink"}]})
        cid = r.json()["id"]
        assert not db.concerts.find_one({"id": cid}).get("band_id")
        r = requests.patch(f"{BASE_URL}/api/concerts/{cid}", headers=venue_h, json={"bands": [{"name": "TEST_ Relink", "id": bid}]})
        assert r.status_code == 200, r.text
        assert db.concerts.find_one({"id": cid})["band_id"] == bid
        ev = requests.get(f"{BASE_URL}/api/bands/{bid}/events", params={"month": 3, "year": 2027}, headers=member_h).json()
        assert any(e.get("id") == cid for e in ev)
        requests.patch(f"{BASE_URL}/api/concerts/{cid}", headers=venue_h, json={"bands": []})
        assert not db.concerts.find_one({"id": cid}).get("band_id")
    finally:
        db.musicians.update_many({}, {"$pull": {"bands": {"id": bid}}})
        if cid:
            db.concerts.delete_one({"id": cid})
            db.notifications.delete_many({"data.event_id": cid})


def test_directory_shows_one_card_per_band_with_member_count():
    db = _test_db()
    admin_h, member_h = _login("musicien.pro.test@jamconnexion-test.fr"), _login("musicien.test@jamconnexion-test.fr")
    admin_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=admin_h).json()["id"]
    member_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=member_h).json()["id"]
    bid = f"band_TEST_{uuid.uuid4().hex[:8]}"
    name = f"TEST_ Dir {bid[-4:]}"
    db.musicians.update_one({"user_id": admin_uid}, {"$push": {"bands": {"id": bid, "band_id": bid, "name": name, "admin_id": admin_uid, "members_count": 1, "is_public": True}}})
    db.musicians.update_one({"user_id": member_uid}, {"$push": {"bands": {"id": bid, "band_id": bid, "name": name, "admin_id": None, "is_public": True}}})
    db.band_invite_codes.insert_one({"id": f"TEST_{bid}", "band_id": bid, "code": "TESTDIR", "used_by": [member_uid]})
    try:
        cards = [b for b in requests.get(f"{BASE_URL}/api/bands").json() if b.get("name") == name]
        assert len(cards) == 1, cards
        assert cards[0]["musician_user_id"] == admin_uid and cards[0]["members_count"] == 2
    finally:
        db.musicians.update_many({}, {"$pull": {"bands": {"id": bid}}})
        db.band_invite_codes.delete_one({"id": f"TEST_{bid}"})


def test_admin_confirms_or_declines_venue_added_date():
    db = _test_db()
    venue_h = {"Authorization": "Bearer " + requests.post(f"{BASE_URL}/api/auth/login", json={"email": "test.etablissement@jamconnexion-test.fr", "password": "Jc-g28_WZrkYDxzzqNt"}).json()["token"]}
    admin_h, member_h = _login("musicien.pro.test@jamconnexion-test.fr"), _login("musicien.test@jamconnexion-test.fr")
    admin_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=admin_h).json()["id"]
    member_uid = requests.get(f"{BASE_URL}/api/auth/me", headers=member_h).json()["id"]
    bid = f"band_TEST_{uuid.uuid4().hex[:8]}"
    band = {"id": bid, "band_id": bid, "name": "TEST_ Confirm", "admin_id": admin_uid}
    db.musicians.update_one({"user_id": admin_uid}, {"$push": {"bands": band}})
    db.musicians.update_one({"user_id": member_uid}, {"$push": {"bands": {**band}}})
    ids = []
    try:
        for d in ("2027-04-01", "2027-04-02"):
            r = requests.post(f"{BASE_URL}/api/concerts", headers=venue_h, json={"date": d, "start_time": "21:00", "end_time": "23:00",
                              "title": "TEST_ confirm", "bands": [{"name": "TEST_ Confirm", "id": bid}]})
            ids.append(r.json()["id"])
        ev = {e["id"]: e for e in requests.get(f"{BASE_URL}/api/bands/{bid}/events", params={"month": 4, "year": 2027}, headers=admin_h).json()}
        assert ev[ids[0]]["band_confirmation"] == "pending"
        assert db.notifications.count_documents({"user_id": admin_uid, "type": "band_confirmation", "data.event_id": ids[0]}) == 1
        url = f"{BASE_URL}/api/bands/{bid}/concerts/{{}}/confirmation"
        assert requests.post(url.format(ids[0]), json={"accept": True}, headers=member_h).status_code == 403
        assert requests.post(url.format(ids[0]), json={"accept": True}, headers=admin_h).json()["band_confirmation"] == "confirmed"
        assert db.concerts.find_one({"id": ids[0]})["band_confirmations"][bid] == "confirmed"
        assert requests.post(url.format(ids[1]), json={"accept": False}, headers=admin_h).status_code == 422
        assert requests.post(url.format(ids[1]), json={"accept": False, "reason": "cachet", "comment": "300 € minimum"}, headers=admin_h).status_code == 200
        c = db.concerts.find_one({"id": ids[1]})
        assert c["bands"] == [] and not c.get("band_id")
        assert c["band_declines"][-1]["reason"] == "cachet" and c["band_declines"][-1]["comment"] == "300 € minimum"
        n = db.notifications.find_one({"type": "band_confirmation_answer", "data.event_id": ids[1]})
        assert "cachet insuffisant" in n["message"] and "300 € minimum" in n["message"]
        ev = requests.get(f"{BASE_URL}/api/bands/{bid}/events", params={"month": 4, "year": 2027}, headers=admin_h).json()
        assert all(e["id"] != ids[1] for e in ev)
    finally:
        db.musicians.update_many({}, {"$pull": {"bands": {"id": bid}}})
        db.concerts.delete_many({"id": {"$in": ids}})
        db.notifications.delete_many({"data.event_id": {"$in": ids}})
