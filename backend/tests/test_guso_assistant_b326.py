# Build 326 — Assistant GUSO : coffre privé, demandes, transmissions individuelles, permissions, absence de fuite
import sys
import time
sys.path.insert(0, "/app/backend")
import pytest
import requests

from test_tech_sheets_b324y import _test_db, BASE_URL

ADMIN = ("test.musicien@jamconnexion-test.fr", "Jc-XJJAgedu8EQ4V4VG")          # PRO active, admin du groupe
MEMBER = ("musicien.test@jamconnexion-test.fr", "JcTest-qwvfEhPsrAPa")          # PRO trialing
FREE = ("musicien.pro.test@jamconnexion-test.fr", "JcTest-qwvfEhPsrAPa")        # gratuit
VEN = ("test.etablissement@jamconnexion-test.fr", "Jc-g28_WZrkYDxzzqNt")
GID = "test-guso-groupe-b326"
FAKE_NUM = "999900001111"
FULL = {"legal_last_name": "TESTNOM", "first_name": "Fictif", "guso_number": FAKE_NUM, "birth_date": "1990-01-01",
        "birth_city": "Testville", "birth_country": "France", "address_line": "1 rue des Tests",
        "postal_code": "11100", "city": "Narbonne"}
S = {}


def _login(c):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": c[0], "password": c[1]})
    assert r.status_code == 200, c[0]
    j = r.json()
    return {"Authorization": f"Bearer {j['token']}"}, j["user"]["id"]


@pytest.fixture(scope="module", autouse=True)
def setup():
    db = _test_db()
    S["db"] = db
    for k, c in (("adm", ADMIN), ("mem", MEMBER), ("free", FREE), ("ven", VEN)):
        S[k], S[k + "_uid"] = _login(c)
    mus = {k: db.musicians.find_one({"user_id": S[k + "_uid"]}, {"_id": 0, "id": 1, "pseudo": 1}) for k in ("adm", "mem", "free")}
    S["mus"] = mus
    S["saved_profiles"] = {u: db.guso_profiles.find_one({"user_id": u}, {"_id": 0}) for u in (S["adm_uid"], S["mem_uid"], S["free_uid"])}
    db.bands.insert_one({"id": GID, "name": "TEST GUSO Groupe", "leader_id": mus["adm"]["id"], "admin_id": S["adm_uid"], "band_type": "Groupe",
                         "members": [{"id": mus[k]["id"], "user_id": S[k + "_uid"], "name": mus[k]["pseudo"]} for k in ("adm", "mem", "free")]})
    for k in ("adm", "mem", "free"):
        db.musicians.update_one({"user_id": S[k + "_uid"]}, {"$push": {"bands": {"id": GID, "name": "TEST GUSO Groupe", "band_type": "Groupe", "admin_id": S["adm_uid"]}}})
    body = {"date": "2027-03-12", "start_time": "21:00", "end_time": "23:00", "title": "TEST_ GUSO concert",
            "bands": [{"name": "TEST GUSO Groupe", "id": GID, "musician_id": mus["adm"]["id"]}],
            "is_guso": True, "payment_method": "guso", "payment_mode": "virement", "amount": 300}
    r = requests.post(f"{BASE_URL}/api/concerts", json=body, headers=S["ven"])
    assert r.status_code == 200, r.text
    S["cid"] = r.json()["id"]
    r2 = requests.post(f"{BASE_URL}/api/concerts", json={**body, "is_guso": False, "payment_method": "facture"}, headers=S["ven"])
    S["cid_plain"] = r2.json()["id"]
    yield
    for cid in (S.get("cid"), S.get("cid_plain")):
        if cid:
            requests.delete(f"{BASE_URL}/api/concerts/{cid}", headers=S["ven"])
    ids = [r["id"] for r in db.guso_requests.find({"concert_id": {"$in": [S["cid"], S["cid_plain"]]}}, {"id": 1})]
    db.guso_requests.delete_many({"concert_id": {"$in": [S["cid"], S["cid_plain"]]}})
    db.guso_dossiers.delete_many({"concert_id": {"$in": [S["cid"], S["cid_plain"]]}})
    db.guso_audit.delete_many({"concert_id": {"$in": [S["cid"], S["cid_plain"]]}})
    db.notifications.delete_many({"data.guso_request_id": {"$in": ids}})
    db.email_outbox.delete_many({"html": {"$regex": "|".join(ids) or "^$"}})
    db.bands.delete_one({"id": GID})
    db.musicians.update_many({}, {"$pull": {"bands": {"id": GID}}})
    for u, doc in S["saved_profiles"].items():
        db.guso_profiles.delete_one({"user_id": u})
        if doc:
            db.guso_profiles.insert_one(doc)
        db.musicians.update_one({"user_id": u}, {"$set": {"guso_number_set": bool(doc)}})


def _dossier():
    r = requests.get(f"{BASE_URL}/api/guso/concerts/{S['cid']}", headers=S["ven"])
    assert r.status_code == 200, r.text
    return r.json()


def _req(d, key):
    return next(x for x in d["requests"] if x["musician_id"] == S["mus"][key]["id"])


def test_profile_private_and_public_badge():
    r = requests.put(f"{BASE_URL}/api/guso/profile", json={"guso_number": "123"}, headers=S["adm"])
    assert r.status_code == 422
    r = requests.put(f"{BASE_URL}/api/guso/profile", json={k: v for k, v in FULL.items() if k != "birth_date"}, headers=S["adm"])
    assert r.status_code == 200 and r.json()["data"]["guso_number"] == FAKE_NUM
    assert r.json()["labels"]["dob"] == "Date de naissance" and "dob" in r.json()["data"]
    mid = S["mus"]["adm"]["id"]
    pub = requests.get(f"{BASE_URL}/api/musicians/{mid}").json()
    assert pub.get("guso_number") is None and pub["guso_ready"] is True
    assert FAKE_NUM not in requests.get(f"{BASE_URL}/api/musicians/{mid}").text
    assert FAKE_NUM not in requests.get(f"{BASE_URL}/api/musicians", params={"limit": 100}).text
    assert FAKE_NUM not in requests.get(f"{BASE_URL}/api/venues/me/gusotools/musicians", headers=S["ven"]).text
    me = requests.get(f"{BASE_URL}/api/musicians/me", headers=S["adm"]).json()
    assert me["guso_number"] == FAKE_NUM
    raw = S["db"].musicians.find_one({"id": mid}, {"_id": 0, "guso_number": 1, "guso_number_set": 1})
    assert "guso_number" not in raw and raw["guso_number_set"] is True
    enc = S["db"].guso_profiles.find_one({"user_id": S["adm_uid"]})["enc"]
    assert FAKE_NUM not in enc and "TESTNOM" not in enc
    # compat : ancien champ via PATCH /musicians/me → coffre, pas le profil
    requests.patch(f"{BASE_URL}/api/musicians/me", json={"guso_number": FAKE_NUM}, headers=S["mem"])
    assert "guso_number" not in S["db"].musicians.find_one({"user_id": S["mem_uid"]}, {"_id": 0, "guso_number": 1})


def test_access_rules():
    assert requests.get(f"{BASE_URL}/api/guso/concerts/{S['cid']}", headers=S["adm"]).status_code == 403
    assert requests.get(f"{BASE_URL}/api/guso/concerts/{S['cid_plain']}", headers=S["ven"]).status_code == 409
    assert requests.get(f"{BASE_URL}/api/guso/concerts/unknown-id", headers=S["ven"]).status_code == 404
    d = _dossier()
    members = {m["musician_id"] for b in d["candidates"] for m in b["members"]}
    assert members == {S["mus"][k]["id"] for k in ("adm", "mem", "free")}
    assert d["requests"] == [] and d["guso_url"] == "https://www.guso.fr/"
    assert all(not m.get("guso_number") for b in d["candidates"] for m in b["members"])


def test_selection_and_send():
    bad = requests.put(f"{BASE_URL}/api/guso/concerts/{S['cid']}/selection", json={"musician_ids": ["someone-else"]}, headers=S["ven"])
    assert bad.status_code == 422
    body = {"musician_ids": [S["mus"]["adm"]["id"], S["mus"]["mem"]["id"]], "externals": [{"name": "Batteur Externe", "function": "Batterie"}]}
    d = requests.put(f"{BASE_URL}/api/guso/concerts/{S['cid']}/selection", json=body, headers=S["ven"]).json()
    st = {r["display_name"]: r["status"] for r in d["requests"]}
    assert st["Batteur Externe"] == "external" and list(st.values()).count("not_sent") == 2
    assert d["progress"]["total"] == 0 and d["progress"]["not_sent"] == 2 and d["progress"]["external"] == 1
    r = requests.post(f"{BASE_URL}/api/guso/concerts/{S['cid']}/send", headers=S["ven"])
    assert r.status_code == 200 and r.json()["sent"] == 2
    assert requests.post(f"{BASE_URL}/api/guso/concerts/{S['cid']}/send", headers=S["ven"]).status_code == 409
    d = _dossier()
    S["r_adm"], S["r_mem"] = _req(d, "adm")["id"], _req(d, "mem")["id"]
    assert d["progress"]["label"] == "0 musicien sur 2 a transmis ses informations"
    time.sleep(2)
    db = S["db"]
    mail = db.email_outbox.find_one({"html": {"$regex": S["r_mem"]}})
    assert mail and mail["subject"] == "Informations GUSO demandées pour votre prochain concert"
    assert f"/guso/demandes/{S['r_mem']}" in mail["html"] and FAKE_NUM not in mail["html"]
    assert db.notifications.count_documents({"user_id": S["mem_uid"], "type": "guso_request", "data.guso_request_id": S["r_mem"]}) == 1
    # relance trop tôt
    assert requests.post(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/remind", headers=S["ven"]).status_code == 429


def test_musician_page_and_permissions():
    assert requests.get(f"{BASE_URL}/api/guso/requests/{S['r_mem']}", headers=S["adm"]).status_code == 404
    assert requests.get(f"{BASE_URL}/api/guso/requests/{S['r_mem']}", headers=S["free"]).status_code == 404
    r = requests.get(f"{BASE_URL}/api/guso/requests/{S['r_mem']}", headers=S["mem"]).json()
    assert r["venue_name"] and r["band_name"] == "TEST GUSO Groupe" and r["concert_date"] == "2027-03-12"
    # admin cannot see member data
    p = requests.get(f"{BASE_URL}/api/guso/bands/{GID}/progress", headers=S["adm"])
    assert p.status_code == 200
    assert set(p.json()[0]["requests"][0].keys()) == {"id", "display_name", "band_name", "status", "status_label", "external"}
    assert requests.get(f"{BASE_URL}/api/guso/bands/{GID}/progress", headers=S["mem"]).status_code == 403
    assert requests.get(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/data", headers=S["ven"]).status_code == 403


def test_incomplete_then_transmit():
    S["db"].guso_profiles.delete_one({"user_id": S["mem_uid"]})
    r = requests.post(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/transmit", json={"confirm": True, "profile": {"first_name": "Fictif"}}, headers=S["mem"])
    assert r.status_code == 422 and "manquantes" in r.json()["detail"]
    assert _req(_dossier(), "mem")["status"] == "incomplete"
    assert requests.post(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/transmit", json={"confirm": False, "profile": FULL}, headers=S["mem"]).status_code == 422
    r = requests.post(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/transmit", json={"confirm": True, "profile": FULL}, headers=S["mem"])
    assert r.status_code == 200 and r.json()["message"] == "Vos informations GUSO ont été transmises à l'établissement pour cette prestation."
    assert requests.post(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/transmit", json={"confirm": True}, headers=S["mem"]).status_code == 409
    d = _dossier()
    assert d["progress"]["label"] == "1 musicien sur 2 a transmis ses informations"
    v = requests.get(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/data", headers=S["ven"]).json()
    vals = {f["key"]: f["value"] for f in v["fields"]}
    assert vals["guso_number"] == FAKE_NUM and vals["dob"] and "/" in vals["dob"]


def test_snapshot_frozen_and_all_done():
    requests.put(f"{BASE_URL}/api/guso/profile", json={"address_line": "2 rue Modifiée"}, headers=S["mem"])
    v = requests.get(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/data", headers=S["ven"]).json()
    assert {f["key"]: f["value"] for f in v["fields"]}["address_line"] == "1 rue des Tests"
    r = requests.post(f"{BASE_URL}/api/guso/requests/{S['r_adm']}/transmit", json={"confirm": True}, headers=S["adm"])
    assert r.status_code == 200, r.text
    d = _dossier()
    assert d["progress"]["complete"] is True and d["progress"]["label"] == "2 musiciens sur 2 ont transmis leurs informations"
    rids = [S["r_adm"], S["r_mem"]]
    assert S["db"].notifications.count_documents({"user_id": S["ven_uid"], "type": "guso_all_transmitted", "data.guso_request_id": {"$in": rids}}) == 1
    rec = requests.get(f"{BASE_URL}/api/guso/concerts/{S['cid']}/recap", headers=S["ven"]).json()
    assert len(rec["items"]) == 3 and "pas un document officiel" in rec["disclaimer"]
    assert S["db"].guso_audit.count_documents({"concert_id": S["cid"], "action": "data_viewed"}) >= 1
    assert FAKE_NUM not in str(list(S["db"].guso_audit.find({"concert_id": S["cid"]}, {"_id": 0})))


def test_mark_incomplete_and_free_musician():
    r = requests.post(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/incomplete", json={"note": "Adresse à vérifier"}, headers=S["ven"])
    assert r.status_code == 200
    assert _dossier()["progress"]["complete"] is False
    assert requests.post(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/transmit", json={"confirm": True}, headers=S["mem"]).status_code == 200
    body = {"musician_ids": [S["mus"][k]["id"] for k in ("adm", "mem", "free")], "externals": [{"name": "Batteur Externe", "function": "Batterie"}]}
    ext_before = [r["id"] for r in _dossier()["requests"] if r["external"]]
    assert requests.post(f"{BASE_URL}/api/guso/concerts/{S['cid']}/send", json=body, headers=S["ven"]).status_code == 200
    assert [r["id"] for r in _dossier()["requests"] if r["external"]] == ext_before
    rf = _req(_dossier(), "free")["id"]
    r = requests.post(f"{BASE_URL}/api/guso/requests/{rf}/transmit", json={"confirm": True, "profile": FULL}, headers=S["free"])
    assert r.status_code == 403 and "PRO" in r.json()["detail"]


def test_remove_member_and_cancel():
    body = {"musician_ids": [S["mus"]["adm"]["id"]], "externals": []}
    d = requests.put(f"{BASE_URL}/api/guso/concerts/{S['cid']}/selection", json=body, headers=S["ven"]).json()
    assert len(d["requests"]) == 1
    assert requests.get(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/data", headers=S["ven"]).status_code == 404 or \
        requests.get(f"{BASE_URL}/api/guso/requests/{S['r_mem']}/data", headers=S["ven"]).status_code == 403
    assert "snapshot_enc" not in S["db"].guso_requests.find_one({"id": S["r_mem"]})
    requests.patch(f"{BASE_URL}/api/concerts/{S['cid']}", json={"status": "cancelled"}, headers=S["ven"])
    doc = S["db"].guso_requests.find_one({"id": S["r_adm"]})
    assert doc["status"] == "cancelled" and "snapshot_enc" not in doc
    assert requests.get(f"{BASE_URL}/api/guso/concerts/{S['cid']}", headers=S["ven"]).status_code == 409


def test_no_leak_in_logs():
    import glob
    for f in glob.glob("/var/log/supervisor/backend.*.log"):
        assert FAKE_NUM not in open(f, errors="ignore").read()[-3_000_000:]


def test_access_three_months():
    from routes.guso import ACCESS_DAYS, _access_until
    assert 89 <= ACCESS_DAYS <= 92
    assert _access_until("2027-03-12").startswith("2027-06-12")
