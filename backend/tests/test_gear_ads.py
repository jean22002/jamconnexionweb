# Build 246 — Annonces matos (gear ads): CRUD, filters, validation, permissions, sold/renew/expire
import os
import uuid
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
        pytest.skip(f"login failed {email}: {r.status_code}")
    return r.json()["token"]


def h(t):
    return {"Authorization": f"Bearer {t}"}


@pytest.fixture(scope="module")
def mus():
    return login("test@gmail.com", "test")


@pytest.fixture(scope="module")
def venue():
    return login("bar@gmail.com", "test")


@pytest.fixture(scope="module")
def mus2():
    email = f"test_gear_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Test1234!", "name": "TEST_Gear2", "role": "musician"})
    if r.status_code != 200:
        pytest.skip(f"register failed {r.status_code} {r.text[:200]}")
    tok = r.json()["token"]
    yield tok
    d = requests.delete(f"{API}/account/delete", headers=h(tok), json={"password": "Test1234!"})
    print("delete 2nd musician:", d.status_code, d.text[:200])


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for tok, ad_id in CREATED:
        requests.delete(f"{API}/gear-ads/{ad_id}", headers=h(tok))


def base(**kw):
    p = {"type": "sell", "category": "instrument", "subcategory": "Basse", "title": "TEST_Basse Fender",
         "description": "TEST desc", "price": 450, "price_mode": "fixed", "condition": "good",
         "department": "34", "city": "Montpellier"}
    p.update(kw)
    return p


def create(tok, **kw):
    r = requests.post(f"{API}/gear-ads", json=base(**kw), headers=h(tok))
    if r.status_code == 201:
        CREATED.append((tok, r.json()["id"]))
    return r


class TestCreateValidation:
    def test_create_and_get(self, mus):
        r = create(mus, unknown_key="x", status="sold", author={"user_id": "hack"})
        assert r.status_code == 201, r.text
        ad = r.json()
        assert ad["status"] == "active" and "unknown_key" not in ad
        assert ad["author"]["user_id"] != "hack"
        assert ad["department"] == "34" and ad["region"] == "Occitanie"
        assert ad["subcategory_other"] is None and ad["price"] == 450.0
        exp = datetime.fromisoformat(ad["expires_at"]) - datetime.fromisoformat(ad["created_at"])
        assert exp.days == 180
        g = requests.get(f"{API}/gear-ads/{ad['id']}", headers=h(mus))
        assert g.status_code == 200 and g.json()["title"] == "TEST_Basse Fender"

    def test_department_name(self, mus):
        r = create(mus, department="Hérault", region=None)
        assert r.status_code == 201
        assert r.json()["department"] == "34" and r.json()["region"] == "Occitanie"

    def test_autre_requires_other(self, mus):
        r = create(mus, subcategory="Autre")
        assert r.status_code == 400
        assert r.json()["detail"]["code"] == "SUBCATEGORY_OTHER_REQUIRED"
        r2 = create(mus, subcategory="Autre", subcategory_other="Ukulélé")
        assert r2.status_code == 201 and r2.json()["subcategory_other"] == "Ukulélé"

    def test_title_too_long(self, mus):
        assert create(mus, title="TEST_" + "x" * 80).status_code == 400
        assert create(mus, title="TEST_" + "x" * 75).status_code == 201

    def test_description_too_long(self, mus):
        assert create(mus, description="x" * 1001).status_code == 400

    def test_price_none(self, mus):
        r = create(mus, price_mode="none", price=999)
        assert r.status_code == 201 and r.json()["price"] is None

    def test_invalid_price(self, mus):
        assert create(mus, price_mode="fixed", price=None).status_code == 400
        assert create(mus, price_mode="fixed", price=-5).status_code == 400

    def test_search_condition_null(self, mus):
        r = create(mus, type="search", condition="new")
        assert r.status_code == 201 and r.json()["condition"] is None

    def test_invalid_enums(self, mus):
        assert create(mus, type="rent").status_code == 400
        assert create(mus, category="drums").status_code == 400
        assert create(mus, condition="broken").status_code == 400
        assert create(mus, price_mode="free").status_code == 400

    def test_venue_forbidden(self, venue):
        r = requests.post(f"{API}/gear-ads", json=base(), headers=h(venue))
        assert r.status_code == 403
        assert r.json()["detail"]["code"] == "MUSICIAN_REQUIRED"

    def test_no_auth(self):
        assert requests.get(f"{API}/gear-ads").status_code in (401, 403)


class TestListFilters:
    def test_filters(self, mus):
        uniq = f"TEST_{uuid.uuid4().hex[:6]}"
        a = create(mus, title=uniq, type="sell", category="pedal", subcategory="Delay", department="75").json()
        lst = requests.get(f"{API}/gear-ads", headers=h(mus), params={"category": "pedal", "subcategory": "Delay"}).json()
        assert any(x["id"] == a["id"] for x in lst)
        assert all(x["category"] == "pedal" for x in lst)
        lst = requests.get(f"{API}/gear-ads", headers=h(mus), params={"region": "Île-de-France"}).json()
        assert any(x["id"] == a["id"] for x in lst), f"region of ad={a['region']}"
        lst = requests.get(f"{API}/gear-ads", headers=h(mus), params={"department": "Paris"}).json()
        assert any(x["id"] == a["id"] for x in lst)
        lst = requests.get(f"{API}/gear-ads", headers=h(mus), params={"type": "search"}).json()
        assert not any(x["id"] == a["id"] for x in lst)
        lst = requests.get(f"{API}/gear-ads", headers=h(mus)).json()
        assert len(lst) <= 200
        dates = [x["created_at"] for x in lst]
        assert dates == sorted(dates, reverse=True)
        assert all("_id" not in x for x in lst)

    def test_get_404(self, mus):
        assert requests.get(f"{API}/gear-ads/nope-{uuid.uuid4()}", headers=h(mus)).status_code == 404


class TestOwnership:
    def test_non_author_forbidden(self, mus, mus2):
        ad = create(mus).json()
        i = ad["id"]
        assert requests.put(f"{API}/gear-ads/{i}", json={"title": "TEST_hack"}, headers=h(mus2)).status_code == 403
        assert requests.delete(f"{API}/gear-ads/{i}", headers=h(mus2)).status_code == 403
        assert requests.post(f"{API}/gear-ads/{i}/sold", headers=h(mus2)).status_code == 403
        assert requests.post(f"{API}/gear-ads/{i}/renew", headers=h(mus2)).status_code == 403

    def test_update(self, mus):
        ad = create(mus).json()
        r = requests.put(f"{API}/gear-ads/{ad['id']}", json={"title": "TEST_Updated", "price_mode": "none", "foo": 1}, headers=h(mus))
        assert r.status_code == 200, r.text
        assert r.json()["title"] == "TEST_Updated" and r.json()["price"] is None and "foo" not in r.json()
        g = requests.get(f"{API}/gear-ads/{ad['id']}", headers=h(mus)).json()
        assert g["title"] == "TEST_Updated" and g["city"] == "Montpellier"

    def test_update_department_updates_region(self, mus):
        ad = create(mus, department="34").json()
        r = requests.put(f"{API}/gear-ads/{ad['id']}", json={"department": "75"}, headers=h(mus))
        assert r.status_code == 200
        assert r.json()["department"] == "75"
        assert r.json()["region"] == "Île-de-France", f"region stale: {r.json()['region']}"

    def test_update_invalid(self, mus):
        ad = create(mus).json()
        assert requests.put(f"{API}/gear-ads/{ad['id']}", json={"title": "x" * 81}, headers=h(mus)).status_code == 400

    def test_delete(self, mus):
        ad = create(mus).json()
        assert requests.delete(f"{API}/gear-ads/{ad['id']}", headers=h(mus)).status_code == 200
        assert requests.get(f"{API}/gear-ads/{ad['id']}", headers=h(mus)).status_code == 404


class TestLifecycle:
    def test_sold_and_renew(self, mus):
        ad = create(mus).json()
        i = ad["id"]
        r = requests.post(f"{API}/gear-ads/{i}/sold", headers=h(mus))
        assert r.status_code == 200 and r.json()["status"] == "sold"
        assert not any(x["id"] == i for x in requests.get(f"{API}/gear-ads", headers=h(mus)).json())
        my = requests.get(f"{API}/gear-ads/my", headers=h(mus)).json()
        assert any(x["id"] == i and x["status"] == "sold" for x in my)
        r = requests.post(f"{API}/gear-ads/{i}/renew", headers=h(mus))
        assert r.status_code == 200 and r.json()["status"] == "active"
        assert r.json()["expires_at"] >= ad["expires_at"]
        assert any(x["id"] == i for x in requests.get(f"{API}/gear-ads", headers=h(mus)).json())

    def test_expired(self, mus):
        ad = create(mus).json()
        i = ad["id"]
        cli = MongoClient(os.environ["MONGO_URL"])
        col = cli[os.environ["DB_NAME"]].gear_ads
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        col.update_one({"id": i}, {"$set": {"expires_at": past}})
        assert not any(x["id"] == i for x in requests.get(f"{API}/gear-ads", headers=h(mus)).json())
        assert col.find_one({"id": i})["status"] == "expired"
        my = requests.get(f"{API}/gear-ads/my", headers=h(mus)).json()
        assert any(x["id"] == i and x["status"] == "expired" for x in my)
        r = requests.post(f"{API}/gear-ads/{i}/renew", headers=h(mus))
        assert r.status_code == 200 and r.json()["status"] == "active"
        assert r.json()["expires_at"] > datetime.now(timezone.utc).isoformat()
        cli.close()
