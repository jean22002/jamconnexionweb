# Build 274 — Annonces « Musiciens dispo » (musician ads): options, CRUD, validation, filters, permissions, found/renew/expire
import os
from datetime import datetime, timezone, timedelta

import pytest
import requests
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

CREATED = []  # (token, ad_id)


def login(email, pwd):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pwd})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code} {r.text[:120]}")
    return r.json()["token"]


def h(t):
    return {"Authorization": f"Bearer {t}"}


@pytest.fixture(scope="module")
def mus():
    return login("test@gmail.com", "test")


@pytest.fixture(scope="module")
def mus2():
    return login("free.musicien@jamconnexion-test.fr", "Test1234!")


@pytest.fixture(scope="module")
def venue():
    return login("bar@gmail.com", "test")


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for tok, ad_id in CREATED:
        r = requests.delete(f"{API}/musician-ads/{ad_id}", headers=h(tok))
        print("cleanup", ad_id, r.status_code)


def base(**kw):
    p = {"profile": "Bassiste", "join_types": ["trio"], "styles": ["Funk"], "level": "advanced",
         "title": "TEST_Bassiste funk dispo", "description": "TEST desc", "department": "31", "city": "Toulouse"}
    p.update(kw)
    return p


def create(tok, **kw):
    r = requests.post(f"{API}/musician-ads", json=base(**kw), headers=h(tok))
    if r.status_code == 201:
        CREATED.append((tok, r.json()["id"]))
    return r


def ids(lst):
    return {a["id"] for a in lst}


# Options
def test_options_public():
    r = requests.get(f"{API}/musician-ads/options")
    assert r.status_code == 200
    d = r.json()
    assert d["lifetime_days"] == 180
    assert "Bassiste" in d["profiles"] and "Chanteuse" in d["profiles"] and "Autre" in d["profiles"]
    assert set(d["join_types"]) == {"duo", "trio", "quartet", "quintet", "band", "orchestra", "any"}
    assert set(d["levels"]) == {"beginner", "intermediate", "advanced", "pro"}


# Create + permissions
def test_create_and_get(mus):
    r = create(mus)
    assert r.status_code == 201, r.text
    ad = r.json()
    assert ad["region"] == "Occitanie" and ad["department"] == "31" and ad["country"] == "France"
    assert ad["status"] == "active" and "_id" not in ad
    exp = datetime.fromisoformat(ad["expires_at"])
    delta = exp - datetime.now(timezone.utc)
    assert timedelta(days=179) < delta <= timedelta(days=180)
    g = requests.get(f"{API}/musician-ads/{ad['id']}", headers=h(mus))
    assert g.status_code == 200 and g.json()["title"] == "TEST_Bassiste funk dispo"


def test_venue_forbidden(venue):
    r = requests.post(f"{API}/musician-ads", json=base(), headers=h(venue))
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "MUSICIAN_REQUIRED"


def test_unauth_list():
    r = requests.get(f"{API}/musician-ads")
    assert r.status_code in (401, 403)


# Validation
@pytest.mark.parametrize("kw,code", [
    ({"profile": "Licorne"}, "INVALID_PROFILE"),
    ({"profile": "Autre", "profile_other": ""}, "PROFILE_OTHER_REQUIRED"),
    ({"join_types": []}, "JOIN_TYPE_REQUIRED"),
    ({"join_types": ["xyz"]}, "JOIN_TYPE_REQUIRED"),
    ({"styles": []}, "STYLE_REQUIRED"),
    ({"level": "god"}, "INVALID_LEVEL"),
    ({"title": ""}, "INVALID_TITLE"),
    ({"title": "x" * 81}, "INVALID_TITLE"),
    ({"description": "x" * 1001}, "INVALID_DESCRIPTION"),
    ({"department": ""}, "DEPARTMENT_REQUIRED"),
])
def test_validation(mus, kw, code):
    r = create(mus, **kw)
    assert r.status_code == 400, r.text
    assert r.json()["detail"]["code"] == code


def test_autre_and_styles_truncated(mus):
    r = create(mus, profile="Autre", profile_other="Théréministe", styles=["Rock", "Jazz", "Funk", "Blues", "Pop", "Metal"], join_types=["any"], department="75")
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["profile_other"] == "Théréministe" and len(d["styles"]) == 5 and d["region"] == "Île-de-France"


def test_profile_other_dropped_when_not_autre(mus):
    r = create(mus, profile_other="foo")
    assert r.status_code == 201 and r.json()["profile_other"] is None


# Filters
def test_filters(mus, mus2):
    a = create(mus, profile="Chanteuse", join_types=["duo"], styles=["Jazz"], department="69", title="TEST_filter_a").json()
    b = create(mus, profile="Batteur", join_types=["any"], styles=["Metal"], department="13", title="TEST_filter_b").json()
    L = lambda **p: ids(requests.get(f"{API}/musician-ads", params=p, headers=h(mus2)).json())
    assert a["id"] in L(profile="Chanteuse") and b["id"] not in L(profile="Chanteuse")
    dj = L(join_type="duo")
    assert a["id"] in dj and b["id"] in dj  # 'any' matches
    assert a["id"] in L(style="Jazz") and b["id"] not in L(style="Jazz")
    assert a["id"] in L(region="Auvergne-Rhône-Alpes") and b["id"] not in L(region="Auvergne-Rhône-Alpes")
    assert b["id"] in L(department="13") and a["id"] not in L(department="13")
    # combined
    assert a["id"] in L(profile="Chanteuse", join_type="duo", style="Jazz", department="69")
    assert a["id"] not in L(profile="Chanteuse", join_type="trio")


# Update / permissions
def test_update_author_only(mus, mus2):
    ad = create(mus, title="TEST_upd").json()
    r = requests.put(f"{API}/musician-ads/{ad['id']}", json={"title": "TEST_upd2", "department": "33"}, headers=h(mus))
    assert r.status_code == 200 and r.json()["title"] == "TEST_upd2" and r.json()["region"] == "Nouvelle-Aquitaine"
    assert requests.get(f"{API}/musician-ads/{ad['id']}", headers=h(mus)).json()["title"] == "TEST_upd2"
    r2 = requests.put(f"{API}/musician-ads/{ad['id']}", json={"title": "hack"}, headers=h(mus2))
    assert r2.status_code == 403 and r2.json()["detail"]["code"] == "NOT_AUTHOR"
    assert requests.delete(f"{API}/musician-ads/{ad['id']}", headers=h(mus2)).status_code == 403
    assert requests.post(f"{API}/musician-ads/{ad['id']}/found", headers=h(mus2)).status_code == 403
    assert requests.put(f"{API}/musician-ads/doesnotexist", json={}, headers=h(mus)).status_code == 404


# found / renew / my
def test_found_and_renew(mus, mus2):
    ad = create(mus, title="TEST_found").json()
    r = requests.post(f"{API}/musician-ads/{ad['id']}/found", headers=h(mus))
    assert r.status_code == 200 and r.json()["status"] == "found"
    assert ad["id"] not in ids(requests.get(f"{API}/musician-ads", headers=h(mus2)).json())
    my = {a["id"]: a for a in requests.get(f"{API}/musician-ads/my", headers=h(mus)).json()}
    assert my[ad["id"]]["status"] == "found"
    r = requests.post(f"{API}/musician-ads/{ad['id']}/renew", headers=h(mus))
    assert r.status_code == 200 and r.json()["status"] == "active"
    assert ad["id"] in ids(requests.get(f"{API}/musician-ads", headers=h(mus2)).json())


def test_expired_hidden(mus, mus2):
    ad = create(mus, title="TEST_expire").json()
    url = os.environ.get("MONGO_URL_OVERRIDE")
    url = "".join(url.split()).rstrip(".") if url else os.environ["MONGO_URL"]
    db = MongoClient(url)[os.environ["DB_NAME"]]
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    res = db.musician_ads.update_one({"id": ad["id"]}, {"$set": {"expires_at": past}})
    if res.matched_count == 0:
        pytest.skip("local DB differs from preview API DB")
    assert ad["id"] not in ids(requests.get(f"{API}/musician-ads", headers=h(mus2)).json())
    my = {a["id"]: a for a in requests.get(f"{API}/musician-ads/my", headers=h(mus)).json()}
    assert my[ad["id"]]["status"] == "expired"
    r = requests.post(f"{API}/musician-ads/{ad['id']}/renew", headers=h(mus))
    assert r.status_code == 200 and r.json()["status"] == "active"
    assert datetime.fromisoformat(r.json()["expires_at"]) > datetime.now(timezone.utc) + timedelta(days=179)


# Delete
def test_delete(mus):
    ad = create(mus, title="TEST_del").json()
    r = requests.delete(f"{API}/musician-ads/{ad['id']}", headers=h(mus))
    assert r.status_code == 200
    assert requests.get(f"{API}/musician-ads/{ad['id']}", headers=h(mus)).status_code == 404


# Robustness: wrong types
def test_styles_as_string(mus):
    r = create(mus, styles="Rock")
    # should not split string into characters
    assert r.status_code in (201, 400)
    if r.status_code == 201:
        assert r.json()["styles"] == ["Rock"], f"styles string split into chars: {r.json()['styles']}"


def test_invalid_department(mus):
    r = create(mus, department="999")
    assert r.status_code == 400, f"invalid department accepted: {r.status_code} {r.text[:200]}"
