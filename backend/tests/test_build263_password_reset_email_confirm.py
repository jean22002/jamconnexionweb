# Build 263 — forgot/reset password + mandatory email confirmation (register/login gating) + purge cron auth
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
REG_EMAIL = f"t263_{uuid.uuid4().hex[:8]}@jamconnexion-test.fr"
REG_PWD = "Test1234!"
STATE = {}


@pytest.fixture(scope="module")
def s():
    return requests.Session()


# --- Registration returns no token ---
def test_register_no_token(s):
    r = s.post(f"{API}/auth/register", json={"email": REG_EMAIL, "password": REG_PWD,
                                              "name": "TEST_B263", "role": "melomane"})
    if r.status_code == 429:
        pytest.skip("rate limited")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["token"] == ""
    assert d["email_verification_required"] is True
    assert d["user"]["email"] == REG_EMAIL
    STATE["registered"] = True


# --- Unverified login gated ---
def test_login_unverified_403(s):
    if not STATE.get("registered"):
        pytest.skip("no registration")
    r = s.post(f"{API}/auth/login", json={"email": REG_EMAIL, "password": REG_PWD})
    assert r.status_code == 403
    assert "vérifier" in r.json()["detail"]


def test_register_duplicate_400(s):
    if not STATE.get("registered"):
        pytest.skip("no registration")
    r = s.post(f"{API}/auth/register", json={"email": REG_EMAIL, "password": REG_PWD,
                                              "name": "TEST_B263", "role": "melomane"})
    assert r.status_code in (400, 429)


# --- Forgot password neutral ---
@pytest.mark.parametrize("email", ["nobody_x9@jamconnexion-test.fr", REG_EMAIL])
def test_forgot_password_neutral(s, email):
    r = s.post(f"{API}/auth/forgot-password", json={"email": email})
    if r.status_code == 429:
        pytest.skip("rate limited")
    assert r.status_code == 200
    assert "Si un compte existe" in r.json()["message"]


def test_forgot_password_invalid_payload(s):
    r = s.post(f"{API}/auth/forgot-password", json={})
    assert r.status_code in (422, 429)


# --- Reset password validation ---
def test_reset_bad_token_400(s):
    r = s.post(f"{API}/auth/reset-password", json={"token": "bogus-token-xyz", "password": "abcdef12"})
    assert r.status_code == 400
    assert "expiré" in r.json()["detail"]


def test_reset_short_password_400(s):
    r = s.post(f"{API}/auth/reset-password", json={"token": "bogus", "password": "abc"})
    assert r.status_code == 400
    assert "6 caractères" in r.json()["detail"]


# --- Cron auth ---
def test_purge_requires_bearer(s):
    r = s.post(f"{API}/cron/purge-unverified", json={})
    assert r.status_code == 401
    r2 = s.post(f"{API}/cron/purge-unverified", json={}, headers={"Authorization": "Bearer wrong"})
    assert r2.status_code == 401


# --- Regression: verified account ---
def test_verified_login_and_me(s):
    r = s.post(f"{API}/auth/login", json={"email": "test@gmail.com", "password": "test"})
    assert r.status_code == 200, r.text
    tok = r.json()["token"]
    assert tok
    me = s.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {tok}"})
    assert me.status_code == 200
    assert me.json()["email"] == "test@gmail.com"


def test_print_reg_email():
    print("REG_EMAIL", REG_EMAIL)
