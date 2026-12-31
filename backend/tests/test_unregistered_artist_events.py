"""Établissement : événements avec un artiste NON inscrit sur Jam Connexion — les infos doivent être conservées."""
import os
import requests

API = "http://localhost:8001/api"
PWD = os.environ.get("JC_TEST_PWD", "JcTest-qwvfEhPsrAPa")
DATE = "2027-03-12"


def _tok(email):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": PWD})
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _find(h, kind, eid):
    r = requests.get(f"{API}/venues/me/{kind}", headers=h)
    r.raise_for_status()
    return next((e for e in r.json() if e["id"] == eid), None)


def test_unregistered_artists_kept():
    h = _tok("demo.video@jamconnexion-test.fr")
    created = []
    try:
        # Concert avec groupe non inscrit
        c = requests.post(f"{API}/concerts", headers=h, json={
            "date": DATE, "start_time": "21:00", "end_time": "23:30", "title": "TEST Concert non inscrit",
            "bands": [{"name": "Les Inconnus du Sud", "members_count": 4, "facebook": "https://facebook.com/inconnus", "instagram": "@inconnus"}],
            "music_styles": ["Rock", "Blues"], "payment_method": "facture", "payment_mode": "virement", "amount": 350,
            "has_catering": True, "catering_drinks": 2, "price": "8 €"})
        assert c.status_code == 200, c.text
        cid = c.json()["id"]; created.append(("concerts", cid))
        got = _find(h, "concerts", cid)
        b = got["bands"][0]
        assert (b["name"], b["members_count"], b["facebook"], b["instagram"]) == ("Les Inconnus du Sud", 4, "https://facebook.com/inconnus", "@inconnus")
        assert b.get("id") in (None, "") and b.get("musician_id") in (None, "")
        assert got["music_styles"] == ["Rock", "Blues"] and got["catering_drinks"] == 2 and got["price"] == "8 €"
        assert float(got.get("amount") or 0) == 350
        assert got.get("confirmation_status") in (None, "", "confirmed"), got.get("confirmation_status")

        # Modification : renommer le groupe non inscrit
        u = requests.put(f"{API}/concerts/{cid}", headers=h, json={**got, "bands": [{**b, "name": "Les Inconnus du Nord", "members_count": 5}]})
        assert u.status_code == 200, u.text
        got = _find(h, "concerts", cid)
        assert got["bands"][0]["name"] == "Les Inconnus du Nord" and got["bands"][0]["members_count"] == 5

        # Plateau : 2 groupes non inscrits sur le même concert
        p = requests.post(f"{API}/concerts", headers=h, json={"date": DATE, "start_time": "20:00", "title": "TEST Plateau non inscrits",
                                                              "bands": [{"name": "Groupe A"}, {"name": "Groupe B", "members_count": 3}]})
        assert p.status_code == 200, p.text
        created.append(("concerts", p.json()["id"]))
        assert [x["name"] for x in _find(h, "concerts", p.json()["id"])["bands"]] == ["Groupe A", "Groupe B"]

        # Bœuf / karaoké animés par une personne non inscrite (nom libre, aucune invitation)
        for kind, extra in (("jams", {}), ("karaoke", {"title": "TEST Karaoké libre"})):
            j = requests.post(f"{API}/{kind}", headers=h, json={"date": DATE, "start_time": "20:00", "end_time": "23:00",
                                                                 "organizer_type": "external", "jam_host_name": "  Paulo Guitare ", **extra})
            assert j.status_code == 200, j.text
            jid = j.json()["id"]; created.append((kind, jid))
            ev = _find(h, kind, jid)
            assert (ev["organizer_type"], ev["jam_host_name"], ev.get("jam_host_musician_id"), ev.get("jam_host_status")) == ("external", "Paulo Guitare", None, None)
            if kind == "karaoke":
                assert ev["host_name"] == "Paulo Guitare"
            pt = requests.patch(f"{API}/{kind}/{jid}", headers=h, json={"jam_host_name": "Paula Micro"})
            assert pt.status_code == 200, pt.text
            assert _find(h, kind, jid)["jam_host_name"] == "Paula Micro"
            bad = requests.post(f"{API}/{kind}", headers=h, json={"date": DATE, "start_time": "20:00", "organizer_type": "external", "jam_host_name": " "})
            assert bad.status_code == 400, bad.text
            back = requests.patch(f"{API}/{kind}/{jid}", headers=h, json={"organizer_type": "venue"})
            assert back.status_code == 200 and _find(h, kind, jid)["jam_host_name"] is None

        # Spectacle avec artiste non inscrit
        s = requests.post(f"{API}/spectacle", headers=h, json={"date": DATE, "start_time": "20:30", "end_time": "22:00", "title": "TEST Spectacle non inscrit",
                                                               "type": "Humour", "artist_name": "Jeanne Rire"})
        assert s.status_code == 200, s.text
        created.append(("spectacle", s.json()["id"]))
        sp = _find(h, "spectacle", s.json()["id"])
        assert sp["artist_name"] == "Jeanne Rire" and sp.get("jam_host_musician_id") in (None, "")
        u = requests.put(f"{API}/spectacle/{sp['id']}", headers=h, json={**sp, "artist_name": "Jeanne Rire & Co"})
        assert u.status_code == 200, u.text
        assert _find(h, "spectacle", sp["id"])["artist_name"] == "Jeanne Rire & Co"
    finally:
        for kind, eid in created:
            requests.delete(f"{API}/{kind}/{eid}", headers=h)
