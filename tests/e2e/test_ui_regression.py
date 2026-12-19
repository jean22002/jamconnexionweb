"""Tests fonctionnels de non-régression (interfaces, formulaires, boutons, parcours) — PREVIEW UNIQUEMENT.
Lancer : cd /app && python3 -m pytest -q tests/e2e/test_ui_regression.py
"""
import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ENV = Path("/app/frontend/.env").read_text()
BASE = re.search(r"REACT_APP_BACKEND_URL=(\S+)", ENV).group(1).rstrip("/")
assert "preview.emergentagent.com" in BASE, "Tests e2e autorisés uniquement sur le preview"
PW_FILE = Path("/app/memory/.test_pw")
PASSWORD = os.environ.get("JC_TEST_PW") or (PW_FILE.read_text().strip() if PW_FILE.exists() else "JcTest-qwvfEhPsrAPa")
ACCOUNTS = {
    "musician": "musicien.pro.test@jamconnexion-test.fr",
    "musician2": "musicien.test@jamconnexion-test.fr",
    "venue": "etablissement.test@jamconnexion-test.fr",
    "melomane": "melomane.test@jamconnexion-test.fr",
    "admin": "admin.test@jamconnexion-test.fr",
}


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, locale="fr-FR")
    pg = ctx.new_page()
    pg.js_errors = []
    pg.on("pageerror", lambda e: pg.js_errors.append(str(e)))
    yield pg
    ctx.close()


def login(page, who):
    page.goto(f"{BASE}/auth")
    page.wait_for_selector('input[type="email"]', timeout=20000)
    page.fill('input[type="email"]', ACCOUNTS[who])
    page.fill('input[type="password"]', PASSWORD)
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_function("!location.pathname.startsWith('/auth')", timeout=20000)
    page.wait_for_function("document.body.innerText.trim().length > 200", timeout=20000)
    page.wait_for_timeout(2500)


def assert_alive(page, what):
    body = page.inner_text("body")
    assert len(body.strip()) > 40, f"{what} : page vide"
    assert not page.js_errors, f"{what} : erreurs JavaScript {page.js_errors[:2]}"


def click_all_tabs(page, scope="body", skip=()):
    tabs = page.locator(f"{scope} [role=tab]")
    names = [t.strip() for t in tabs.all_inner_texts()]
    for i, name in enumerate(names):
        if any(s in name for s in skip):
            continue
        tab = tabs.nth(i)
        tab.scroll_into_view_if_needed()
        tab.focus()  # Radix : le focus active l'onglet (barre défilante hors écran)
        if tab.get_attribute("data-state") != "active":
            tab.click(force=True)
        page.wait_for_timeout(500)
        assert tab.get_attribute("data-state") == "active", f"onglet « {name} » ne s'active pas"
        assert_alive(page, f"onglet « {name} »")
    return names


# ---------- Public ----------
@pytest.mark.parametrize("path,text", [
    ("/", "Jam"), ("/tarifs", "TVA incluse"), ("/blog", "Blog"), ("/contact", "Contact"),
    ("/faq", ""), ("/cgu", ""), ("/cgv", ""), ("/a-propos", ""), ("/auth", "Se connecter"),
])
def test_pages_publiques(page, path, text):
    page.goto(BASE + path)
    page.wait_for_load_state("networkidle", timeout=20000)
    assert_alive(page, path)
    if text:
        assert text in page.inner_text("body"), f"{path} : « {text} » absent"


def test_connexion_mauvais_mot_de_passe(page):
    page.goto(f"{BASE}/auth")
    page.fill('input[type="email"]', ACCOUNTS["musician"])
    page.fill('input[type="password"]', "mauvais-mot-de-passe")
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_timeout(2500)
    assert "/musician" not in page.url, "connexion acceptée avec un mauvais mot de passe"


# ---------- Musicien ----------
def test_musicien_tous_les_onglets(page):
    login(page, "musician")
    page.wait_for_selector('[data-testid="profile-btn"]', timeout=20000)
    names = click_all_tabs(page)
    for expected in ("Planning", "Amis", "Groupes", "Plateaux"):
        assert any(expected in n for n in names), f"onglet musicien « {expected} » manquant"


def test_musicien_profil_verrouillage_instruments_styles(page):
    login(page, "musician")
    page.click('[data-testid="profile-btn"]')
    page.wait_for_selector('[data-testid="edit-profile-btn"]', timeout=10000)
    assert page.locator('[data-testid="profile-locked-hint"]').is_visible(), "profil non verrouillé à l'ouverture"
    assert page.locator('[data-testid="instrument-choice-Basse"], [data-testid="instrument-choices"] button').first.is_disabled(), "instruments modifiables alors que verrouillé"
    page.click('[data-testid="edit-profile-btn"]')
    choice = page.locator('[data-testid="instrument-choices"] button').first
    name = choice.inner_text().strip()
    choice.click()
    assert page.locator('[data-testid^="remove-instruments-"]').count() >= 1, "instrument choisi non ajouté"
    assert page.locator(f'[data-testid="instrument-choice-{name}"]').count() == 0, "instrument encore proposé après ajout"
    page.click('[data-testid="cancel-profile-edit-btn"]')
    assert page.locator(f'[data-testid="instrument-choice-{name}"]').count() == 1, "Annuler n'a pas restauré les instruments"
    page.get_by_role("tab", name="Styles").click()
    assert page.locator('[data-testid="profile-fieldset-stylestab"] select').count() == 1, "liste des styles absente"
    assert_alive(page, "profil")


def test_musicien_onglets_profil_concerts_parametres(page):
    login(page, "musician")
    page.click('[data-testid="profile-btn"]')
    page.wait_for_selector('[data-testid="edit-profile-btn"]', timeout=10000)
    tabs = click_all_tabs(page, '[role="dialog"]')
    assert len(tabs) >= 5, f"onglets du profil manquants : {tabs}"
    page.get_by_role("tab", name="Concerts").click()
    for tid in ("manual-concert-date-btn", "manual-concert-venue-input", "manual-concert-add-btn", "concerts-list"):
        assert page.locator(f'[data-testid="{tid}"]').count() == 1, f"concerts : {tid} absent"
    assert "Concerts passés / Références" in page.inner_text('[role="dialog"]')
    page.get_by_role("tab", name="Paramètres").click()
    page.wait_for_timeout(1000)
    assert page.locator('[data-testid^="notif-pref-"]').count() >= 5, "préférences de notifications absentes"
    page.get_by_role("tab", name="Projets").click()
    assert page.locator('[data-testid="add-band-btn"]').is_enabled(), "Projets doit rester utilisable profil verrouillé"


def test_musicien_sauvegarde_reste_sur_le_profil(page):
    login(page, "musician")
    page.click('[data-testid="profile-btn"]')
    page.click('[data-testid="edit-profile-btn"]')
    page.click('[data-testid="save-profile-btn"]')
    page.wait_for_selector('[data-testid="edit-profile-btn"]', timeout=15000)
    assert page.locator('[data-testid="edit-profile-btn"]').is_visible(), "la sauvegarde a fermé le profil"
    assert_alive(page, "sauvegarde profil")


def test_bouton_ami_a_un_etat(page):
    login(page, "musician")
    page.wait_for_selector('[data-testid="profile-btn"]', timeout=20000)
    page.goto(f"{BASE}/musician/dffefd04-0baa-4b83-b87c-27c68d82adc4")
    page.wait_for_selector('[data-testid^="friend-"]', timeout=15000)
    assert_alive(page, "fiche musicien")
    assert "0" not in page.locator("h1").first.inner_text()[-2:], "« 0 » parasite près du nom"


# ---------- Établissement / mélomane / admin ----------
def test_etablissement_onglets(page):
    login(page, "venue")
    page.wait_for_selector('[data-testid="venue-dashboard"]', timeout=20000)
    names = click_all_tabs(page)
    assert len(names) >= 8, f"onglets établissement manquants : {names}"


def test_melomane_onglets(page):
    login(page, "melomane")
    page.wait_for_load_state("networkidle")
    names = click_all_tabs(page)
    assert len(names) >= 4, f"onglets mélomane manquants : {names}"


def test_admin_onglets(page):
    login(page, "admin")
    page.wait_for_selector('[data-testid="admin-tab-stripe"]', timeout=20000)
    for tid in ("admin-tab-stripe", "admin-tab-band-duplicates", "admin-tab-backups", "admin-tab-apple"):
        assert page.locator(f'[data-testid="{tid}"]').count() == 1, f"admin : {tid} absent"
    click_all_tabs(page)
