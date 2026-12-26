"""Build 327af — modifier / supprimer toutes les dates d'une série hebdomadaire."""
import requests
from test_tech_sheets_b324y import _test_db, BASE_URL


def test_series_update_and_delete():
    db = _test_db()
    H = {"Authorization": "Bearer " + requests.post(f"{BASE_URL}/api/auth/login", json={"email": "test.etablissement@jamconnexion-test.fr", "password": "Jc-g28_WZrkYDxzzqNt"}).json()["token"]}
    dates = ["2027-05-07", "2027-05-14", "2027-05-21"]
    r = requests.post(f"{BASE_URL}/api/host-series/karaoke", headers=H, json={"event": {"start_time": "20:00", "end_time": "23:00", "title": "TEST_ série", "music_styles": ["Pop"], "organizer_type": "venue"}, "dates": dates})
    assert r.status_code == 200, r.text
    sid = r.json()["series_id"]
    try:
        assert requests.get(f"{BASE_URL}/api/venues/me/series/karaoke/{sid}", headers=H).json()["count"] == 3
        r = requests.put(f"{BASE_URL}/api/venues/me/series/karaoke/{sid}", headers=H,
                         json={"from_date": "2027-05-14", "title": "TEST_ série modifiée", "start_time": "21:00", "date": "2030-01-01"})
        assert r.json()["updated"] == 2
        evs = {e["date"]: e for e in db.karaoke.find({"series_id": sid}, {"_id": 0})}
        assert evs["2027-05-07"]["title"] == "TEST_ série" and evs["2027-05-14"]["title"] == "TEST_ série modifiée"
        assert evs["2027-05-21"]["start_time"] == "21:00" and "2030-01-01" not in evs
        r = requests.delete(f"{BASE_URL}/api/venues/me/series/karaoke/{sid}", headers=H)
        assert r.json()["deleted"] == 3 and db.karaoke.count_documents({"series_id": sid}) == 0
    finally:
        db.karaoke.delete_many({"series_id": sid})
