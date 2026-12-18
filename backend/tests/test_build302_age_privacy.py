# Build 302 — age (birth date), privacy (phone/email), store tokens, applications contact
import base64
import json
import os
import uuid
from datetime import date

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

FREE = ("free.musicien@jamconnexion-test.fr", "Test1234!")
NOBD = ("test@gmail.com", "test")
VENUE = ("bar@gmail.com", "test")


def _login(creds):
    r = requests.post(f"{API}/auth/login", json={"email": creds[0], "password": creds[1]}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {creds[0]}: {r.status_code} {r.text[:200]}")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}", "Content-Type": "application/json"})
    return s


def _code(r):
    d = r.json().get("detail")
    return d.get("code") if isinstance(d, dict) else d


def _years_ago(n, extra_days=0):
    t = date.today()
    try:
        d = t.replace(year=t.year - n)
    except ValueError:
        d = t.replace(year=t.year - n, day=28)
    return d.isoformat()


def _ios_token(bundle="com.jamconnexion.mobile", pid="SANDBOX_qa_1"):
    raw = json.dumps({"bundleId": bundle, "externalPurchaseId": pid}).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _walk_keys(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(_walk_keys(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(_walk_keys(v, key) for v in obj)
    return False


@pytest.fixture(scope="module")
def free():
    return _login(FREE)


@pytest.fixture(scope="module")
def nobd():
    return _login(NOBD)


@pytest.fixture(scope="module")
def venue():
    return _login(VENUE)


# --- /me age info
class TestMeAgeInfo:
    def test_nobd_me(self, nobd):
        r = nobd.get(f"{API}/musicians/me")
        assert r.status_code == 200
        d = r.json()
        assert d["is_adult"] is None and d["birth_date_missing"] is True
        assert d.get("phone_public") is False
        assert "birth_date" not in d

    def test_venue_me(self, venue):
        r = venue.get(f"{API}/venues/me")
        assert r.status_code == 200
        d = r.json()
        assert "is_adult" in d and "birth_date_missing" in d
        assert "birth_date" not in d

    def test_free_me(self, free):
        r = free.get(f"{API}/musicians/me")
        assert r.status_code == 200
        d = r.json()
        assert d["is_adult"] is True and d["birth_date_missing"] is False
        assert "birth_date" not in d

    def test_free_birth_date_already_set(self, free):
        r = free.patch(f"{API}/musicians/me", json={"birth_date": "1991-01-01"})
        assert r.status_code == 400
        assert _code(r) == "BIRTH_DATE_ALREADY_SET"

    def test_auth_me_no_birth_date(self, free):
        r = free.get(f"{API}/auth/me")
        assert r.status_code == 200
        assert "birth_date" not in r.json()


# --- phone privacy
class TestPhonePrivacy:
    def test_phone_flow(self, free):
        me = free.get(f"{API}/musicians/me").json()
        mid = me["id"]
        orig_phone = me.get("phone")
        try:
            r = free.patch(f"{API}/musicians/me", json={"phone": "0611223344"})
            assert r.status_code == 200, r.text
            pub = requests.get(f"{API}/musicians/{mid}").json()
            assert pub.get("phone") is None
            assert not pub.get("email")
            assert "birth_date" not in pub
            r = free.patch(f"{API}/musicians/me", json={"phone_public": True})
            assert r.status_code == 200, r.text
            pub = requests.get(f"{API}/musicians/{mid}").json()
            assert pub.get("phone") == "0611223344"
            assert not pub.get("email")
        finally:
            r = free.patch(f"{API}/musicians/me", json={"phone_public": False, "phone": orig_phone or ""})
            assert r.status_code == 200

    def test_nobd_phone_public_forbidden(self, nobd):
        r = nobd.patch(f"{API}/musicians/me", json={"phone_public": True})
        assert r.status_code == 403
        assert _code(r) == "ADULT_REQUIRED"

    def test_nobd_phone_public_via_put_bypass(self, nobd):
        """PUT /api/musicians (full update) must also enforce ADULT_REQUIRED for phone_public."""
        me = nobd.get(f"{API}/musicians/me").json()
        body = {k: me.get(k) for k in ("pseudo", "instruments", "music_styles", "city", "bio") if me.get(k) is not None}
        body["phone_public"] = True
        r = nobd.put(f"{API}/musicians", json=body)
        after = nobd.get(f"{API}/musicians/me").json()
        leaked = after.get("phone_public") is True
        if leaked:
            # restore via PUT (PATCH false is always allowed)
            nobd.patch(f"{API}/musicians/me", json={"phone_public": False})
        assert not leaked, f"PUT /api/musicians allowed phone_public=true for non-adult (status {r.status_code})"


# --- subscriptions
class TestSubscriptionGate:
    def test_nobd_subscribe_pro(self, nobd):
        # test@gmail.com is already PRO -> ALREADY_SUBSCRIBED checked before the age gate
        r = nobd.post(f"{API}/musicians/me/subscribe-pro", json={})
        assert r.status_code in (400, 403)
        assert _code(r) in ("BIRTH_DATE_REQUIRED", "ALREADY_SUBSCRIBED")

    def test_venue_checkout(self, venue):
        r = venue.post(f"{API}/payments/checkout", json={"origin_url": "https://jamconnexion.com"})
        assert r.status_code in (400, 403), r.text
        d = r.json()["detail"]
        assert isinstance(d, dict) and "message" in d
        assert d["code"] in ("BIRTH_DATE_REQUIRED", "ALREADY_SUBSCRIBED")

    def test_ios_no_token(self, free):
        r = free.post(f"{API}/musicians/me/subscribe-pro", json={"store_platform": "ios"})
        assert r.status_code == 400 and _code(r) == "EXTERNAL_TOKEN_REQUIRED"

    def test_ios_bad_token(self, free):
        r = free.post(f"{API}/musicians/me/subscribe-pro", json={
            "store_platform": "ios", "external_purchase_token": "abc", "external_token_type": "services"})
        assert r.status_code == 400 and _code(r) == "INVALID_EXTERNAL_TOKEN"

    def test_ios_wrong_bundle(self, free):
        r = free.post(f"{API}/musicians/me/subscribe-pro", json={
            "store_platform": "ios", "external_purchase_token": _ios_token(bundle="com.evil.app"),
            "external_token_type": "services"})
        assert r.status_code == 400 and _code(r) == "INVALID_EXTERNAL_TOKEN"

    def test_ios_bad_type(self, free):
        r = free.post(f"{API}/musicians/me/subscribe-pro", json={
            "store_platform": "ios", "external_purchase_token": _ios_token(), "external_token_type": "foo"})
        assert r.status_code == 400 and _code(r) == "INVALID_EXTERNAL_TOKEN"

    def test_ios_valid_token_checkout(self, free):
        r = free.post(f"{API}/musicians/me/subscribe-pro", json={
            "store_platform": "ios", "external_purchase_token": _ios_token(),
            "external_token_type": "services"})
        assert r.status_code == 200, r.text
        assert "checkout_url" in r.json() and r.json()["checkout_url"].startswith("https://")

    def test_web_checkout(self, free):
        r = free.post(f"{API}/musicians/me/subscribe-pro", json={})
        assert r.status_code == 200, r.text
        assert r.json().get("checkout_url")


# --- store tokens
class TestStoreTokens:
    def test_ios_token_idempotent(self, free):
        tok = _ios_token(pid="SANDBOX_qa_store_1")
        r1 = free.post(f"{API}/store/external-tokens", json={"platform": "ios", "token": tok, "token_type": "services"})
        assert r1.status_code == 200, r1.text
        r2 = free.post(f"{API}/store/external-tokens", json={"platform": "ios", "token": tok, "token_type": "services"})
        assert r2.status_code == 200
        assert r1.json()["ref"] == r2.json()["ref"]
        assert "token" not in r1.json()

    def test_android_token(self, free):
        r = free.post(f"{API}/store/external-tokens", json={"platform": "android", "token": "qa-android-token"})
        assert r.status_code == 200, r.text
        assert isinstance(r.json()["ref"], str)

    def test_token_other_account(self, nobd):
        tok = _ios_token(pid="SANDBOX_qa_store_1")
        r = nobd.post(f"{API}/store/external-tokens", json={"platform": "ios", "token": tok, "token_type": "services"})
        assert r.status_code == 400 and _code(r) == "INVALID_EXTERNAL_TOKEN"

    def test_token_unauth(self):
        r = requests.post(f"{API}/store/external-tokens", json={"platform": "android", "token": "x"})
        assert r.status_code in (401, 403)


# --- registration
class TestRegister:
    def _reg(self, role="musician", bd=None, email=None):
        body = {"email": email or f"qa302+{uuid.uuid4().hex[:8]}@example.com", "password": "Test1234!",
                "name": "TEST_QA302", "role": role}
        if bd is not None:
            body["birth_date"] = bd
        return requests.post(f"{API}/auth/register", json=body, timeout=30)

    def test_under_15(self):
        r = self._reg(bd=_years_ago(14))
        assert r.status_code == 400 and _code(r) == "MINIMUM_AGE_REQUIRED"

    def test_venue_16(self):
        r = self._reg(role="venue", bd=_years_ago(16))
        assert r.status_code == 400 and _code(r) == "ADULT_REQUIRED"

    def test_future_date(self):
        r = self._reg(bd="2099-01-01")
        assert r.status_code == 400 and _code(r) == "BIRTH_DATE_REQUIRED"

    def test_garbage_date(self):
        r = self._reg(bd="notadate")
        assert r.status_code == 400 and _code(r) == "BIRTH_DATE_REQUIRED"

    def test_valid_adult(self):
        r = self._reg(bd="1990-06-15")
        assert r.status_code == 200, r.text
        assert "birth_date" not in json.dumps(r.json())

    def test_without_birth_date(self):
        r = self._reg()
        assert r.status_code == 200, r.text


# --- public lists
class TestPublicLists:
    @pytest.mark.parametrize("path", ["/musicians", "/venues", "/bands"])
    def test_no_birth_date(self, path):
        r = requests.get(f"{API}{path}", timeout=60)
        assert r.status_code == 200
        assert not _walk_keys(r.json(), "birth_date")

    def test_musicians_phone_hidden(self):
        data = requests.get(f"{API}/musicians", timeout=60).json()
        items = data if isinstance(data, list) else data.get("musicians", data.get("items", []))
        assert items
        for m in items:
            if m.get("phone_public") is not True:
                assert m.get("phone") in (None, ""), m.get("id")
            assert not m.get("email")


# --- applications contact
class TestApplicationContact:
    def test_apply_no_contact(self, venue, free):
        r = venue.post(f"{API}/planning", json={"date": "2027-05-10", "time": "21:00", "title": "TEST 302"})
        assert r.status_code in (200, 201), r.text
        slot_id = r.json()["id"]
        app_id = None
        try:
            r = free.post(f"{API}/planning/{slot_id}/apply?band_id=solo")
            assert r.status_code in (200, 201), r.text
            resp = r.json()
            app_id = resp.get("id") or resp.get("application_id") or (resp.get("application") or {}).get("id")
            r = venue.get(f"{API}/planning/{slot_id}/applications")
            assert r.status_code == 200, r.text
            apps = r.json() if isinstance(r.json(), list) else r.json().get("applications", [])
            mine = [a for a in apps if a.get("planning_slot_id") == slot_id] or apps
            assert mine
            a = mine[0]
            app_id = app_id or a.get("id")
            assert a.get("contact_email") is None
            assert a.get("contact_via_messages_only") is True
        finally:
            if app_id:
                d = free.delete(f"{API}/applications/my/{app_id}")
                assert d.status_code in (200, 204, 404), d.text
            d = venue.delete(f"{API}/planning/{slot_id}")
            assert d.status_code in (200, 204), d.text
