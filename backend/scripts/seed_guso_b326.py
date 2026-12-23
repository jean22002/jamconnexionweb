# Build 326 — données fictives pour tester l'Assistant GUSO dans la preview (base de test uniquement)
# python scripts/seed_guso_b326.py up|down
import sys
import requests

sys.path.insert(0, "tests")
from test_tech_sheets_b324y import _test_db, BASE_URL  # noqa: E402
from test_guso_assistant_b326 import ADMIN, MEMBER, FREE, VEN, GID  # noqa: E402

db = _test_db()


def login(c):
    j = requests.post(f"{BASE_URL}/api/auth/login", json={"email": c[0], "password": c[1]}).json()
    return {"Authorization": f"Bearer {j['token']}"}, j["user"]["id"]


if sys.argv[1] == "up":
    (adm, adm_uid), (_, mem_uid), (_, free_uid), (ven, _) = login(ADMIN), login(MEMBER), login(FREE), login(VEN)
    uids = {"adm": adm_uid, "mem": mem_uid, "free": free_uid}
    mus = {k: db.musicians.find_one({"user_id": u}, {"_id": 0, "id": 1, "pseudo": 1}) for k, u in uids.items()}
    if not db.bands.find_one({"id": GID}):
        db.bands.insert_one({"id": GID, "name": "TEST GUSO Groupe", "leader_id": mus["adm"]["id"], "admin_id": adm_uid, "band_type": "Groupe",
                             "members": [{"id": mus[k]["id"], "user_id": uids[k], "name": mus[k]["pseudo"]} for k in uids]})
        for u in uids.values():
            db.musicians.update_one({"user_id": u}, {"$push": {"bands": {"id": GID, "name": "TEST GUSO Groupe", "band_type": "Groupe", "admin_id": adm_uid}}})
    body = {"date": "2027-03-12", "start_time": "21:00", "end_time": "23:00", "title": "TEST_ GUSO concert",
            "bands": [{"name": "TEST GUSO Groupe", "id": GID, "musician_id": mus["adm"]["id"]}],
            "is_guso": True, "payment_method": "guso", "payment_mode": "virement", "amount": 300}
    print("concert", requests.post(f"{BASE_URL}/api/concerts", json=body, headers=ven).json()["id"])
else:
    ven, _ = login(VEN)
    for c in db.concerts.find({"title": "TEST_ GUSO concert"}, {"id": 1}):
        requests.delete(f"{BASE_URL}/api/concerts/{c['id']}", headers=ven)
        ids = [r["id"] for r in db.guso_requests.find({"concert_id": c["id"]}, {"id": 1})]
        db.guso_requests.delete_many({"concert_id": c["id"]})
        db.guso_dossiers.delete_many({"concert_id": c["id"]})
        db.guso_audit.delete_many({"concert_id": c["id"]})
        db.notifications.delete_many({"data.guso_request_id": {"$in": ids}})
    db.bands.delete_one({"id": GID})
    db.musicians.update_many({}, {"$pull": {"bands": {"id": GID}}})
    print("cleaned")
