# Build 319 — preview isolée : contrôle Stripe test, checkout/portail test, statut abonnement annulé, webhook, mineur
import os
import re
import requests
import pytest
from dotenv import dotenv_values

FE = dotenv_values("/app/frontend/.env")
BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or FE["REACT_APP_BACKEND_URL"]).rstrip("/")
PW = open("/app/memory/.test_pw").read().strip()
ORIGIN = {"Origin": BASE_URL}
_tok = {}


def token(prefix):
    if prefix not in _tok:
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": f"{prefix}@jamconnexion-test.fr", "password": PW}, timeout=30)
        assert r.status_code == 200, r.text
        d = r.json()
        _tok[prefix] = d.get("token") or d.get("access_token")
    return _tok[prefix]


def H(prefix):
    return {"Authorization": f"Bearer {token(prefix)}", **ORIGIN}


# --- Contrôle Stripe admin ---
def test_stripe_health_admin():
    r = requests.get(f"{BASE_URL}/api/admin/stripe-health", headers=H("admin.test"), timeout=60)
    assert r.status_code == 200, r.text
    d = r.json()
    print(d)
    assert d["mode_cle"] == "test"
    assert d["base"] == "jamconnexion_test"
    assert d["conforme_production"] is False
    for k in ("compte", "tarifs", "portails_client", "webhooks"):
        assert d["checks"][k]["ok"] is True, (k, d["checks"][k])
    assert d["checks"]["compte"]["livemode"] is False
    assert d["checks"]["tarifs"].get("actifs") is True, d["checks"]["tarifs"]
    assert not re.search(r"(sk|rk)_(test|live)_[A-Za-z0-9]{8,}|whsec_[A-Za-z0-9]{8,}", r.text)


def test_stripe_health_musician_403():
    r = requests.get(f"{BASE_URL}/api/admin/stripe-health", headers=H("musicien.test"), timeout=30)
    assert r.status_code == 403


def test_stripe_health_no_token_401():
    r = requests.get(f"{BASE_URL}/api/admin/stripe-health", timeout=30)
    assert r.status_code in (401, 403)
    assert r.status_code == 401, r.status_code


# --- Statut abonnement musicien (annulé fin de période) ---
def test_subscription_status_canceled_at_period_end():
    r = requests.get(f"{BASE_URL}/api/musicians/me/subscription-status", headers=H("musicien.test"), timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    print(d)
    assert d["tier"] == "pro"
    assert d["status"] == "trialing"
    assert d["cancel_at_period_end"] is True


# --- Checkout musicien PRO ---
def test_subscribe_pro_musicien_test():
    r = requests.post(f"{BASE_URL}/api/musicians/me/subscribe-pro", headers=H("musicien.test"), json={"billing_cycle": "monthly"}, timeout=60)
    print(r.status_code, r.text[:300])
    if r.status_code == 200:
        assert "checkout.stripe.com" in r.json()["url"] and "cs_test_" in r.json()["url"]
    else:
        assert r.status_code == 400 and "ALREADY_SUBSCRIBED" in r.text


def test_subscribe_pro_musicien_pro_test():
    r = requests.post(f"{BASE_URL}/api/musicians/me/subscribe-pro", headers=H("musicien.pro.test"), json={"billing_cycle": "monthly"}, timeout=60)
    print(r.status_code, r.text[:300])
    if r.status_code == 200:
        url = r.json()["url"]
        assert url.startswith("https://checkout.stripe.com/") and "cs_test_" in url
    else:
        assert r.status_code == 400 and "ALREADY_SUBSCRIBED" in r.text


def test_subscribe_pro_minor_refused():
    r = requests.post(f"{BASE_URL}/api/musicians/me/subscribe-pro", headers=H("mineur.test"), json={}, timeout=30)
    assert r.status_code == 403, r.text
    assert "ADULT_REQUIRED" in r.text


# --- Checkout établissement ---
def test_venue_checkout():
    r = requests.post(f"{BASE_URL}/api/payments/checkout", headers=H("etablissement.test"),
                      json={"origin_url": BASE_URL, "billing_cycle": "monthly"}, timeout=60)
    print(r.status_code, r.text[:300])
    if r.status_code == 200:
        url = r.json()["url"]
        assert url.startswith("https://checkout.stripe.com/") and "cs_test_" in url
    else:
        assert r.status_code == 400 and "ALREADY_SUBSCRIBED" in r.text


# --- Portails client ---
def test_musician_billing_portal():
    r = requests.post(f"{BASE_URL}/api/musicians/me/billing-portal", headers=H("musicien.test"), timeout=60)
    print(r.status_code, r.text[:300])
    assert r.status_code == 200, r.text
    assert r.json()["url"].startswith("https://billing.stripe.com/") and "secret=test_" in r.json()["url"]


def test_venue_billing_portal():
    r = requests.post(f"{BASE_URL}/api/payments/billing-portal", headers=H("etablissement.test"), timeout=60)
    print(r.status_code, r.text[:300])
    assert r.status_code == 200, r.text
    assert r.json()["url"].startswith("https://billing.stripe.com/") and "secret=test_" in r.json()["url"]


# --- Webhook signature invalide ---
@pytest.mark.parametrize("path", ["/api/webhook/stripe", "/api/webhooks/stripe"])
def test_webhook_invalid_signature(path):
    r = requests.post(f"{BASE_URL}{path}", data=b'{"type":"checkout.session.completed"}',
                      headers={"Stripe-Signature": "t=1,v1=deadbeef", "Content-Type": "application/json"}, timeout=30)
    print(path, r.status_code, r.text[:200])
    if r.status_code == 404:
        pytest.skip("route absente")
    assert r.status_code == 400


def test_webhook_missing_signature():
    r = requests.post(f"{BASE_URL}/api/webhook/stripe", data=b'{}', headers={"Content-Type": "application/json"}, timeout=30)
    assert r.status_code == 400, r.status_code


# --- Comptes réels absents ---
def test_real_account_absent():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "test@gmail.com", "password": "test"}, timeout=30)
    assert r.status_code == 401


# --- simulate-successful-payment refusé hors admin ---
def test_simulate_payment_forbidden_for_venue():
    r = requests.post(f"{BASE_URL}/api/payments/simulate-successful-payment", headers=H("etablissement.test"), timeout=30)
    assert r.status_code == 403
