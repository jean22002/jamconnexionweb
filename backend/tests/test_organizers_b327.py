# Build 327 — festivals / associations : fiches Événement, appels multiples, places, publication, permissions
import concurrent.futures as cf
import pytest
import requests

from test_tech_sheets_b324y import _test_db, BASE_URL

VEN = ("test.etablissement@jamconnexion-test.fr", "Jc-g28_WZrkYDxzzqNt")
OTHER_VEN = ("etablissement.test@jamconnexion-test.fr", "JcTest-qwvfEhPsrAPa")
MUSICIANS = [("test.musicien@jamconnexion-test.fr", "Jc-XJJAgedu8EQ4V4VG"), ("musicien.test@jamconnexion-test.fr", "JcTest-qwvfEhPsrAPa"),
             ("musicien.pro.test@jamconnexion-test.fr", "JcTest-qwvfEhPsrAPa")]
DAY = "2027-07-10"
STATE = {}


def _login(cred):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": cred[0], "password": cred[1]})
    if r.status_code != 200:
        pytest.skip(f"login failed {cred[0]}: {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module", autouse=True)
def festival():
    db = _test_db()
    ven = _login(VEN)
    me = requests.get(f"{BASE_URL}/api/venues/me", headers=ven).json()
    old = db.venues.find_one({"id": me["id"]}, {"_id": 0, "venue_type": 1, "show_admin_address": 1})
    db.venues.update_one({"id": me["id"]}, {"$set": {"venue_type": "Festival", "show_admin_address": False}})
    STATE.update(ven=ven, venue_id=me["id"], db=db)
    yield
    for sid in STATE.get("slots", []):
        app_ids = [a["id"] for a in db.applications.find({"planning_slot_id": sid}, {"_id": 0, "id": 1})]
        db.concerts.delete_many({"application_id": {"$in": app_ids}})
        db.musicians.update_many({}, {"$pull": {"concerts": {"application_id": {"$in": app_ids}}}})
        db.applications.delete_many({"planning_slot_id": sid})
        db.planning_slots.delete_one({"id": sid})
    db.organizer_events.delete_many({"name": {"$regex": "^TEST_"}})
    db.notifications.delete_many({"title": {"$regex": "pour votre festival TEST_"}})
    db.venues.update_one({"id": me["id"]}, {"$set": {"venue_type": (old or {}).get("venue_type"), "show_admin_address": (old or {}).get("show_admin_address", False)}})


def test_event_crud_and_permissions():
    ven = STATE["ven"]
    r = requests.post(f"{BASE_URL}/api/organizer-events", headers=ven, json={
        "name": "TEST_ Festival Vignes", "start_date": DAY, "end_date": "2027-07-12", "location_name": "Parc", "city": "Narbonne",
        "postal_code": "11100", "department": "11", "region": "Occitanie", "stages": ["Grande scène", "Découverte"]})
    assert r.status_code == 200, r.text
    ev = r.json()
    assert ev["program_published"] is False and ev["latitude"], ev
    STATE["event"] = ev
    other = _login(OTHER_VEN)
    assert requests.get(f"{BASE_URL}/api/organizer-events/{ev['id']}/program", headers=other).status_code in (403, 404)
    assert requests.put(f"{BASE_URL}/api/organizer-events/{ev['id']}", headers=other, json={"name": "hack", "start_date": DAY, "city": "X"}).status_code in (403, 404)
    bad = requests.post(f"{BASE_URL}/api/organizer-events", headers=ven, json={"name": "TEST_ x", "start_date": DAY, "end_date": "2027-07-01", "city": "Narbonne"})
    assert bad.status_code == 422


def test_admin_address_hidden_publicly():
    v = requests.get(f"{BASE_URL}/api/venues/{STATE['venue_id']}").json()
    assert v["venue_type"] == "Festival" and v["address"] is None and v["latitude"] is None


def test_two_calls_same_day_and_search():
    ven, ev = STATE["ven"], STATE["event"]
    ids = []
    for stage in ("Grande scène", "Découverte"):
        r = requests.post(f"{BASE_URL}/api/planning", headers=ven, json={
            "date": DAY, "time": "20:00", "title": f"TEST_ {stage}", "music_styles": ["Jazz"], "organizer_event_id": ev["id"], "stage": stage,
            "num_bands_needed": 2, "performance_duration": "45 min", "application_deadline": "2027-06-30"})
        assert r.status_code == 200, r.text
        ids.append(r.json()["id"])
    STATE["slots"] = ids
    other = requests.post(f"{BASE_URL}/api/planning", headers=_login(OTHER_VEN), json={"date": DAY, "organizer_event_id": ev["id"]})
    assert other.status_code in (400, 403)
    slots = requests.get(f"{BASE_URL}/api/planning", params={"organizer_category": "festival", "date_from": DAY, "date_to": DAY, "department": "11"}).json()
    mine = [s for s in slots if s["id"] in ids]
    assert len(mine) == 2 and mine[0]["organizer_event_name"] == "TEST_ Festival Vignes" and mine[0]["organizer_category"] == "festival"
    assert not [s for s in requests.get(f"{BASE_URL}/api/planning", params={"organizer_category": "association"}).json() if s["id"] in ids]


def test_places_limit_concurrency_and_unpublished_program():
    ven, sid, db = STATE["ven"], STATE["slots"][0], STATE["db"]
    app_ids = []
    for cred in MUSICIANS:
        h = _login(cred)
        r = requests.post(f"{BASE_URL}/api/planning/{sid}/apply", headers=h)
        assert r.status_code == 200, r.text
        app_ids.append(r.json()["application_id"])
    notif = db.notifications.find_one({"user_id": db.venues.find_one({"id": STATE["venue_id"]})["user_id"], "title": {"$regex": "pour votre festival TEST_ Festival Vignes"}})
    assert notif, "notification festival manquante"
    with cf.ThreadPoolExecutor(3) as ex:
        codes = list(ex.map(lambda a: requests.post(f"{BASE_URL}/api/applications/{a}/accept", headers=ven).status_code, app_ids))
    assert codes.count(200) <= 2 and 409 in codes, codes
    for a in app_ids:  # séquentiel : complète jusqu'à 2 places, la 3e est refusée
        if db.applications.find_one({"id": a})["status"] != "accepted":
            requests.post(f"{BASE_URL}/api/applications/{a}/accept", headers=ven)
    assert db.applications.count_documents({"planning_slot_id": sid, "status": "accepted"}) == 2
    c = db.concerts.find_one({"planning_slot_id": sid})
    assert c["unpublished"] is True and c["organizer_event_id"] == STATE["event"]["id"] and c["event_city"] == "Narbonne"
    pub = requests.get(f"{BASE_URL}/api/venues/{STATE['venue_id']}/concerts").json()
    assert not [x for x in pub if x.get("planning_slot_id") == sid]
    own = requests.get(f"{BASE_URL}/api/venues/{STATE['venue_id']}/concerts", headers=ven).json()
    assert [x for x in own if x.get("planning_slot_id") == sid]
    prog = requests.get(f"{BASE_URL}/api/organizer-events/{STATE['event']['id']}/program", headers=ven).json()
    assert prog["stats"]["confirmed"] == 2 and len(prog["calls"]) == 2
    assert requests.get(f"{BASE_URL}/api/organizer-events/{STATE['event']['id']}/public").json()["lineup"] == []


def test_publish_program():
    ven, ev = STATE["ven"], STATE["event"]
    r = requests.post(f"{BASE_URL}/api/organizer-events/{ev['id']}/publish", headers=ven, json={"published": True})
    assert r.status_code == 200
    assert len(requests.get(f"{BASE_URL}/api/organizer-events/{ev['id']}/public").json()["lineup"]) == 2
    pub = requests.get(f"{BASE_URL}/api/venues/{STATE['venue_id']}/concerts").json()
    assert len([x for x in pub if x.get("planning_slot_id") == STATE["slots"][0]]) == 2
    assert requests.delete(f"{BASE_URL}/api/organizer-events/{ev['id']}", headers=ven).status_code == 409


def test_bar_cannot_create_event():
    r = requests.post(f"{BASE_URL}/api/organizer-events", headers=_login(OTHER_VEN), json={"name": "TEST_ bar", "start_date": DAY, "city": "Lyon"})
    assert r.status_code == 403
