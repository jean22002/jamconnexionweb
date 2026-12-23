# Build 325 — Disponibilités anonymisées des groupes/projets + propositions de prestations des établissements
import os
import pytest
import requests

from test_tech_sheets_b324y import _test_db, BASE_URL

MUS = ("test.musicien@jamconnexion-test.fr", "Jc-XJJAgedu8EQ4V4VG")
VEN = ("test.etablissement@jamconnexion-test.fr", "Jc-g28_WZrkYDxzzqNt")
MEL = ("test.melomane@jamconnexion-test.fr", "Jc-5Vc3JkdFziPhBVUp")
OTHER_MUS = ("musicien.test@jamconnexion-test.fr", "JcTest-qwvfEhPsrAPa")
BID = "bed84ba0-97c8-4a2e-bc40-84af2b556595"
ADMIN_UID = "4d96a020-b4f0-4e55-ac46-9dee70b722d5"
MSG = "TEST_ Bonjour, nous aimerions vous accueillir pour une soirée concert dans notre bar."
D_OK, D_DECL, D_CANCEL, D_BLOCK = "2027-01-20", "2027-01-21", "2027-01-22", "2027-01-25"
CREATED = []


def _login(cred):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": cred[0], "password": cred[1]})
    if r.status_code != 200:
        pytest.skip(f"login failed {cred[0]}: {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def mus():
    return _login(MUS)


@pytest.fixture(scope="module")
def ven():
    return _login(VEN)


@pytest.fixture(scope="module")
def db():
    return _test_db()


@pytest.fixture(scope="module", autouse=True)
def cleanup(db):
    yield
    if CREATED:
        db.performance_proposals.delete_many({"id": {"$in": CREATED}})
        db.notifications.delete_many({"data.proposal_id": {"$in": CREATED}})
        db.email_outbox.delete_many({"html": {"$regex": "|".join(CREATED)}})
    db.band_availability.update_one({"band_keys": BID}, {"$set": {"share": False}, "$pull": {"blocked_dates": D_BLOCK}})


def _avail(h, month="2027-01"):
    return requests.get(f"{BASE_URL}/api/bands/{BID}/availability", params={"month": month}, headers=h)


def _share(h, on):
    return requests.put(f"{BASE_URL}/api/bands/{BID}/availability-settings", json={"share": on}, headers=h)


# --- Paramètres / partage ---
def test_sharing_off_venue_403(mus, ven):
    assert _share(mus, False).status_code == 200
    assert _avail(ven).status_code == 403
    r = requests.post(f"{BASE_URL}/api/bands/{BID}/proposals", json={"date": D_OK, "message": MSG}, headers=ven)
    assert r.status_code == 403


def test_settings_only_admin(ven):
    assert requests.get(f"{BASE_URL}/api/bands/{BID}/availability-settings", headers=ven).status_code == 403
    assert _share(ven, True).status_code == 403


def test_sharing_on_persisted_and_status_only_payload(mus, ven):
    assert _share(mus, True).json() == {"share": True}
    s = requests.get(f"{BASE_URL}/api/bands/{BID}/availability-settings", headers=mus).json()
    assert s["share"] is True
    r = _avail(ven)
    assert r.status_code == 200
    days = r.json()["days"]
    assert len(days) == 31
    assert all(set(d.keys()) == {"date", "status"} for d in days)
    st = {d["date"]: d["status"] for d in days}
    assert st["2027-01-03"] == "unavailable" and st["2027-01-10"] == "unavailable"
    assert st[D_OK] == "available"


def test_melomane_and_other_musician_403(ven):
    for cred in (MEL, OTHER_MUS):
        h = _login(cred)
        assert _avail(h).status_code == 403, cred[0]


def test_past_and_horizon(ven):
    past = {d["status"] for d in _avail(ven, "2026-11").json()["days"]}
    assert past == {"past"}
    far = {d["status"] for d in _avail(ven, "2028-03").json()["days"]}
    assert far == {"unknown"}
    assert _avail(ven, "2027-1").status_code == 422


# --- Blocage manuel ---
def test_toggle_block_masked_for_venue(mus, ven):
    t = lambda d: requests.post(f"{BASE_URL}/api/bands/{BID}/availability/toggle", json={"date": d}, headers=mus)
    assert t(D_BLOCK).json()["status"] == "blocked"
    adm = {d["date"]: d["status"] for d in _avail(mus).json()["days"]}
    assert adm[D_BLOCK] == "blocked"
    vv = {d["date"]: d["status"] for d in _avail(ven).json()["days"]}
    assert vv[D_BLOCK] == "unavailable"
    assert "blocked" not in vv.values()
    r = requests.post(f"{BASE_URL}/api/bands/{BID}/proposals", json={"date": D_BLOCK, "message": MSG}, headers=ven)
    assert r.status_code == 409
    assert t(D_BLOCK).json()["status"] == "available"
    assert t("2027-01-03").status_code == 409  # event date not toggleable
    assert t("2026-01-01").status_code == 422
    assert requests.post(f"{BASE_URL}/api/bands/{BID}/availability/toggle", json={"date": D_OK}, headers=ven).status_code == 403


# --- Propositions : validations ---
def test_proposal_validations(mus, ven):
    url = f"{BASE_URL}/api/bands/{BID}/proposals"
    assert requests.post(url, json={"date": D_OK, "message": "trop court"}, headers=ven).status_code == 422
    assert requests.post(url, json={"date": D_OK, "message": " " * 60 + "abc"}, headers=ven).status_code == 422
    assert requests.post(url, json={"date": "2027-01-03", "message": MSG}, headers=ven).status_code == 409
    assert requests.post(url, json={"date": "2026-01-05", "message": MSG}, headers=ven).status_code == 409
    assert requests.post(url, json={"date": D_OK, "message": MSG}, headers=mus).status_code == 403
    assert requests.post(f"{BASE_URL}/api/bands/nonexistent-band/proposals", json={"date": D_OK, "message": MSG}, headers=ven).status_code == 404


# --- Propositions : flux intéressé ---
def test_create_interested_flow(mus, ven, db):
    events_before = requests.get(f"{BASE_URL}/api/musician/calendar-events", headers=mus).json()["events"]
    r = requests.post(f"{BASE_URL}/api/bands/{BID}/proposals", json={"date": D_OK, "message": MSG}, headers=ven)
    assert r.status_code == 201, r.text
    p = r.json()
    CREATED.append(p["id"])
    assert p["status"] == "pending" and p["status_label"] == "En attente de réponse"
    assert p["admin_user_id"] == ADMIN_UID
    assert "venue_user_id" not in p
    # duplicate
    dup = requests.post(f"{BASE_URL}/api/bands/{BID}/proposals", json={"date": D_OK, "message": MSG}, headers=ven)
    assert dup.status_code == 409
    # email + notification
    mail = db.email_outbox.find_one({"html": {"$regex": p["id"]}})
    assert mail and mail["to"] == MUS[0]
    assert mail["subject"] == "Nouvelle proposition de prestation pour TEST Musicien (Solo)"
    assert f"/propositions/{p['id']}?action=interested" in mail["html"]
    assert "preview.emergentagent.com" in mail["html"]
    assert db.notifications.count_documents({"user_id": ADMIN_UID, "type": "performance_proposal", "data.proposal_id": p["id"]}) == 1
    # lists
    vl = requests.get(f"{BASE_URL}/api/venues/me/proposals", headers=ven).json()
    assert any(x["id"] == p["id"] for x in vl)
    bl = requests.get(f"{BASE_URL}/api/bands/{BID}/proposals", headers=mus).json()
    mine = next(x for x in bl if x["id"] == p["id"])
    assert mine["venue_name"] and mine["message"] == MSG
    # GET (no status change)
    g = requests.get(f"{BASE_URL}/api/proposals/{p['id']}", headers=mus).json()
    assert g["status"] == "pending" and g["date_still_available"] is True
    other = _login(OTHER_MUS)
    assert requests.get(f"{BASE_URL}/api/proposals/{p['id']}", headers=other).status_code == 404
    # venue cannot respond
    assert requests.post(f"{BASE_URL}/api/proposals/{p['id']}/respond", json={"action": "interested"}, headers=ven).status_code == 404
    assert requests.post(f"{BASE_URL}/api/proposals/{p['id']}/respond", json={"action": "maybe"}, headers=mus).status_code == 422
    # respond
    rr = requests.post(f"{BASE_URL}/api/proposals/{p['id']}/respond", json={"action": "interested"}, headers=mus)
    assert rr.status_code == 200 and rr.json()["status_label"] == "Intéressé"
    again = requests.post(f"{BASE_URL}/api/proposals/{p['id']}/respond", json={"action": "declined"}, headers=mus)
    assert again.status_code == 409
    assert db.notifications.count_documents({"type": "performance_proposal_interested", "data.proposal_id": p["id"]}) == 1
    assert db.notifications.count_documents({"type": "performance_proposal_declined", "data.proposal_id": p["id"]}) == 0
    # no concert / date stays available
    events_after = requests.get(f"{BASE_URL}/api/musician/calendar-events", headers=mus).json()["events"]
    assert len(events_after) == len(events_before)
    assert not any(str(e.get("date"))[:10] == D_OK for e in events_after)
    st = {d["date"]: d["status"] for d in _avail(ven).json()["days"]}
    assert st[D_OK] == "available"
    vs = requests.get(f"{BASE_URL}/api/proposals/{p['id']}", headers=ven).json()
    assert vs["status"] == "interested" and vs["admin_user_id"] == ADMIN_UID


# --- Propositions : décliner + annuler ---
def test_declined_and_cancel(mus, ven, db):
    url = f"{BASE_URL}/api/bands/{BID}/proposals"
    p1 = requests.post(url, json={"date": D_DECL, "message": MSG}, headers=ven).json()
    CREATED.append(p1["id"])
    r = requests.post(f"{BASE_URL}/api/proposals/{p1['id']}/respond", json={"action": "declined"}, headers=mus)
    assert r.status_code == 200 and r.json()["status"] == "declined"
    assert db.notifications.count_documents({"type": "performance_proposal_declined", "data.proposal_id": p1["id"]}) == 1
    assert requests.post(f"{BASE_URL}/api/proposals/{p1['id']}/cancel", headers=ven).status_code == 409
    p2 = requests.post(url, json={"date": D_CANCEL, "message": MSG}, headers=ven).json()
    CREATED.append(p2["id"])
    assert requests.post(f"{BASE_URL}/api/proposals/{p2['id']}/cancel", headers=mus).status_code == 404
    c = requests.post(f"{BASE_URL}/api/proposals/{p2['id']}/cancel", headers=ven)
    assert c.status_code == 200 and c.json()["status_label"] == "Annulée"
    assert requests.post(f"{BASE_URL}/api/proposals/{p2['id']}/cancel", headers=ven).status_code == 409
    assert requests.post(f"{BASE_URL}/api/proposals/{p2['id']}/respond", json={"action": "interested"}, headers=mus).status_code == 409
    assert db.notifications.count_documents({"type": "performance_proposal_cancelled", "data.proposal_id": p2["id"]}) == 1
    # after cancel, venue can re-propose same date
    p3 = requests.post(url, json={"date": D_CANCEL, "message": MSG}, headers=ven)
    assert p3.status_code == 201
    CREATED.append(p3.json()["id"])

    # dates déjà proposées : marquées pour CET établissement seulement
    vd = {d["date"]: d for d in _avail(ven).json()["days"]}
    assert vd[D_OK]["proposal"] == "interested"
    assert vd[D_DECL]["proposal"] == "declined"
    assert vd[D_CANCEL]["proposal"] == "pending"
    assert "proposal" not in vd["2027-01-27"]
    assert all(set(d.keys()) <= {"date", "status", "proposal"} for d in vd.values())
    ad = _avail(mus).json()["days"]
    assert all("proposal" not in d for d in ad)



# --- Annuaire : availability_shared ---
def test_directory_flag(mus, ven, db):
    # the seeded Solo test project is is_public=False -> temporarily public, then restored
    q = {"user_id": ADMIN_UID, "bands.id": BID}
    prev = next(b for b in db.musicians.find_one(q, {"bands": 1})["bands"] if b.get("id") == BID).get("is_public", True)
    db.musicians.update_one(q, {"$set": {"bands.$.is_public": True}})
    try:
        _share(mus, True)
        items = requests.get(f"{BASE_URL}/api/bands", headers=ven).json()
        solo = [b for b in items if b.get("name") == "TEST Musicien (Solo)"]
        assert solo and solo[0].get("availability_shared") is True
        _share(mus, False)
        items = requests.get(f"{BASE_URL}/api/bands", headers=ven).json()
        solo = [b for b in items if b.get("name") == "TEST Musicien (Solo)"]
        assert solo and solo[0].get("availability_shared") is False
    finally:
        db.musicians.update_one(q, {"$set": {"bands.$.is_public": prev}})
