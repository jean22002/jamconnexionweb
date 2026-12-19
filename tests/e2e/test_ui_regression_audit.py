"""Audit de non-régression complémentaire (parcours profonds) — PREVIEW UNIQUEMENT.
Complète test_ui_regression.py (ne duplique pas ses 18 tests). Nettoie tout ce qu'il crée (préfixe TEST_).
Lancer : cd /app && python3 -m pytest -q -p no:xdist tests/e2e/test_ui_regression_audit.py
"""
import json
import re
import time

import pytest
import requests

from test_ui_regression import ACCOUNTS, BASE, PASSWORD, assert_alive, browser, login, page  # noqa: F401

API = f"{BASE}/api"


def api_token(who):
    r = requests.post(f"{API}/auth/login", json={"email": ACCOUNTS[who], "password": PASSWORD}, timeout=20)
    r.raise_for_status()
    return r.json().get("token") or r.json().get("access_token")


def hdr(tok):
    return {"Authorization": f"Bearer {tok}"}


def open_profile(page):
    page.wait_for_selector('[data-testid="profile-btn"]', timeout=20000)
    page.click('[data-testid="profile-btn"]')
    page.wait_for_selector('[data-testid="edit-profile-btn"]', timeout=10000)


def pick_city(page, scope, name, dept):
    """Tape une ville dans le CityAutocomplete du scope et choisit la suggestion du département donné."""
    inp = page.locator(f"{scope} input").first
    inp.fill("")
    inp.type(name, delay=40)
    sugg = page.locator(f"{scope} button", has_text=f"({dept})").first
    sugg.wait_for(timeout=10000)
    sugg.click()


# ---------- Musicien : profil Infos / Styles ----------
def test_musicien_instruments_libre_et_styles_croix(page):
    login(page, "musician")
    open_profile(page)
    page.click('[data-testid="edit-profile-btn"]')
    before = page.locator('[data-testid^="remove-instruments-"]').count()
    free = page.get_by_placeholder("Autre instrument : tapez puis Entrée")
    free.fill("TEST_Kazoo")
    free.press("Enter")
    assert page.locator('[data-testid^="remove-instruments-"]').count() == before + 1, "saisie libre instrument KO"
    page.locator('[data-testid="profile-fieldset-infotab"]').get_by_text("TEST_Kazoo").wait_for(timeout=3000)
    page.locator(f'[data-testid="remove-instruments-{before}"]').click()
    assert page.locator('[data-testid^="remove-instruments-"]').count() == before, "✕ instrument KO"
    page.get_by_role("tab", name="Styles").click()
    sel = page.locator('[data-testid="profile-fieldset-stylestab"] select')
    n0 = page.locator('[data-testid^="remove-music_styles-"]').count()
    opts = [o for o in sel.locator("option").all_inner_texts() if o and o != "Sélectionner un style"]
    chosen = next(o for o in opts if page.locator('[data-testid="profile-fieldset-stylestab"]').get_by_text(o, exact=True).count() <= 1)
    sel.select_option(label=chosen)
    assert page.locator('[data-testid^="remove-music_styles-"]').count() == n0 + 1, "ajout style KO"
    page.locator(f'[data-testid="remove-music_styles-{n0}"]').click()
    assert page.locator('[data-testid^="remove-music_styles-"]').count() == n0, "✕ style KO"
    page.click('[data-testid="cancel-profile-edit-btn"]')
    assert page.locator('[data-testid="profile-locked-hint"]').is_visible()
    assert_alive(page, "instruments/styles")


def test_musicien_ville_lyon_departement_region(page):
    """Choisir Lyon => 69 / Auvergne-Rhône-Alpes dans la requête de sauvegarde (requête interceptée, rien n'est écrit)."""
    login(page, "musician")
    open_profile(page)
    page.click('[data-testid="edit-profile-btn"]')
    pick_city(page, '[data-testid="musician-city-field"]', "Lyon", "69")
    captured = {}

    def handle(route):
        if route.request.method in ("PUT", "POST", "PATCH"):
            captured["body"] = route.request.post_data
            route.abort()
        else:
            route.continue_()

    page.route("**/api/musicians", handle)
    page.route("**/api/musicians/me", handle)
    page.click('[data-testid="save-profile-btn"]')
    for _ in range(30):
        if "body" in captured:
            break
        page.wait_for_timeout(500)
    assert "body" in captured, "aucune requête de sauvegarde envoyée"
    body = json.loads(captured["body"])
    assert body.get("city") == "Lyon", body.get("city")
    assert body.get("department") == "69", f"département incohérent : {body.get('department')}"
    assert body.get("region") == "Auvergne-Rhône-Alpes", f"région incohérente : {body.get('region')}"
    assert str(body.get("postal_code", "")).startswith("69"), body.get("postal_code")
    page.unroute("**/api/musicians")
    page.unroute("**/api/musicians/me")
    page.click('[data-testid="cancel-profile-edit-btn"]')


# ---------- Musicien : concerts manuels ----------
def test_musicien_concert_manuel_ajout_sauvegarde_suppression(page):
    tok = api_token("musician")
    venue = f"TEST_Venue_{int(time.time())}"
    try:
        login(page, "musician")
        open_profile(page)
        page.click('[data-testid="edit-profile-btn"]')
        page.get_by_role("tab", name="Concerts").click()
        n0 = page.locator('[data-testid^="concert-item-"]').count()
        page.click('[data-testid="manual-concert-date-btn"]')
        day = page.locator('[role="gridcell"] button:not([disabled]), button[name="day"]:not([disabled])').nth(9)
        day.click()
        assert "Choisir la date" not in page.inner_text('[data-testid="manual-concert-date-btn"]'), "date non choisie"
        page.fill('[data-testid="manual-concert-venue-input"]', venue)
        pick_city(page, '[data-testid="manual-concert-form"] .relative.space-y-2', "Lyon", "69")
        page.click('[data-testid="manual-concert-add-btn"]')
        page.locator('[data-testid="concerts-list"]').get_by_text(venue).wait_for(timeout=5000)
        assert page.locator('[data-testid^="concert-item-"]').count() == n0 + 1
        assert "(69)" in page.inner_text('[data-testid="concerts-list"]')
        page.click('[data-testid="save-profile-btn"]')
        page.wait_for_selector('[data-testid="edit-profile-btn"]', timeout=10000)
        me = requests.get(f"{API}/musicians/me", headers=hdr(tok), timeout=20).json()
        saved = [c for c in (me.get("concerts") or []) if isinstance(c, dict) and c.get("venue_name") == venue]
        assert saved, "concert manuel non persisté"
        assert saved[0].get("department") == "69" and saved[0].get("source") == "manual", saved[0]
        assert_alive(page, "concert manuel")
    finally:
        me = requests.get(f"{API}/musicians/me", headers=hdr(tok), timeout=20).json()
        rest = [c for c in (me.get("concerts") or []) if not (isinstance(c, dict) and c.get("venue_name", "").startswith("TEST_Venue_"))]
        if len(rest) != len(me.get("concerts") or []):
            me["concerts"] = rest
            r = requests.put(f"{API}/musicians", json=me, headers=hdr(tok), timeout=20)
            print("nettoyage concerts :", r.status_code)


# ---------- Musicien : groupes ----------
def _cleanup_bands(tok, prefix):
    me = requests.get(f"{API}/musicians/me", headers=hdr(tok), timeout=20).json()
    bands = me.get("bands") or []
    keep = [b for b in bands if not str(b.get("name", "")).startswith(prefix)]
    if len(keep) != len(bands):
        r = requests.patch(f"{API}/musicians/me", json={"bands": keep}, headers=hdr(tok), timeout=20)
        if r.status_code >= 400:
            me["bands"] = keep
            requests.put(f"{API}/musicians", json=me, headers=hdr(tok), timeout=20)
    return len(bands) - len(keep)


def _fill_band_dialog(page, name):
    dlg = page.locator('[role="dialog"]').last
    dlg.locator("input").first.fill(name)
    page.locator('[data-testid="band-type-select"]').click()
    page.wait_for_timeout(300)
    page.get_by_role("option").first.click(force=True)


def test_musicien_groupe_double_clic_un_seul(page):
    tok = api_token("musician")
    name = f"TEST_Band_{int(time.time())}"
    try:
        login(page, "musician")
        open_profile(page)
        page.get_by_role("tab", name="Projets").click()
        page.click('[data-testid="add-band-btn"]')  # profil verrouillé
        page.wait_for_selector('[data-testid="band-dialog-save-btn"]', timeout=8000)
        _fill_band_dialog(page, name)
        page.locator('[data-testid="band-dialog-save-btn"]').dblclick()
        page.wait_for_timeout(4000)
        me = requests.get(f"{API}/musicians/me", headers=hdr(tok), timeout=20).json()
        cnt = sum(1 for b in (me.get("bands") or []) if b.get("name") == name)
        assert cnt == 1, f"{cnt} groupe(s) créé(s) au lieu de 1"
        assert_alive(page, "ajout groupe")
    finally:
        _cleanup_bands(tok, "TEST_Band_")


def test_musicien_groupe_puis_annuler_ne_perd_pas_le_groupe(page):
    """Parcours : Modifier -> Projets -> Ajouter un groupe -> Annuler -> Modifier -> Sauvegarder : le groupe doit rester."""
    tok = api_token("musician")
    name = f"TEST_BandCancel_{int(time.time())}"
    try:
        login(page, "musician")
        open_profile(page)
        page.click('[data-testid="edit-profile-btn"]')
        page.get_by_role("tab", name="Projets").click()
        page.click('[data-testid="add-band-btn"]')
        page.wait_for_selector('[data-testid="band-dialog-save-btn"]', timeout=8000)
        _fill_band_dialog(page, name)
        page.click('[data-testid="band-dialog-save-btn"]')
        page.wait_for_timeout(3500)
        me0 = requests.get(f"{API}/musicians/me", headers=hdr(tok), timeout=20).json()
        assert any(b.get("name") == name for b in (me0.get("bands") or [])), "groupe non créé (pré-condition)"
        page.click('[data-testid="cancel-profile-edit-btn"]')
        page.wait_for_timeout(500)
        visible_after_cancel = page.locator('[role="dialog"]').get_by_text(name).count()
        page.click('[data-testid="edit-profile-btn"]')
        page.click('[data-testid="save-profile-btn"]')
        page.wait_for_selector('[data-testid="edit-profile-btn"]', timeout=15000)
        me = requests.get(f"{API}/musicians/me", headers=hdr(tok), timeout=20).json()
        cnt = sum(1 for b in (me.get("bands") or []) if b.get("name") == name)
        assert cnt == 1, f"groupe perdu après Annuler puis Sauvegarder (visible après Annuler: {visible_after_cancel})"
    finally:
        _cleanup_bands(tok, "TEST_BandCancel_")


# ---------- Musicien : préférences de notifications ----------
def test_musicien_preferences_notifications_persistantes(page):
    login(page, "musician")
    open_profile(page)
    page.get_by_role("tab", name="Paramètres").click()
    sw = page.locator('[data-testid="notif-pref-badges_unlocked"]')
    sw.wait_for(timeout=10000)
    initial = sw.get_attribute("data-state")
    sw.click()
    page.wait_for_timeout(1500)
    try:
        assert sw.get_attribute("data-state") != initial
        page.reload()
        open_profile(page)
        page.get_by_role("tab", name="Paramètres").click()
        sw = page.locator('[data-testid="notif-pref-badges_unlocked"]')
        sw.wait_for(timeout=10000)
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1500)
        assert sw.get_attribute("data-state") != initial, "préférence non persistée après rechargement"
    finally:
        if sw.get_attribute("data-state") != initial:
            sw.click()
            page.wait_for_timeout(1500)
    assert sw.get_attribute("data-state") == initial


# ---------- Fiche publique musicien ----------
def test_fiche_musicien_bouton_ami_et_ville_sans_zero(page):
    login(page, "musician")
    page.wait_for_selector('[data-testid="profile-btn"]', timeout=20000)
    page.goto(f"{BASE}/musician/dffefd04-0baa-4b83-b87c-27c68d82adc4")
    page.wait_for_selector('[data-testid="musician-detail"]', timeout=15000)
    page.wait_for_selector('[data-testid="friend-add-btn"], [data-testid="friend-status-sent"], [data-testid="friend-accept-btn"], [data-testid="friend-status-friends"]', timeout=15000)
    states = [t for t in ("friend-add-btn", "friend-status-sent", "friend-accept-btn", "friend-status-friends")
              if page.locator(f'[data-testid="{t}"]').count()]
    assert len(states) == 1, f"bouton ami : états {states}"
    txt = page.inner_text('[data-testid="musician-detail"] main')
    import re
    assert not re.search(r"(^|\n)0(\n|$)", txt), "« 0 » parasite isolé sur la fiche"
    assert_alive(page, "fiche musicien")


def test_fiche_musicien_visiteur_non_connecte(page):
    page.goto(f"{BASE}/musician/e46b8184-cabb-452f-8b40-66d2eba4cb39")
    page.wait_for_selector('[data-testid="musician-detail"]', timeout=15000)
    assert page.locator('[data-testid^="friend-"]').count() == 0
    assert_alive(page, "fiche musicien visiteur")


# ---------- Annuaire musiciens ----------
def _sum_counts(page, scope_text):
    total = 0
    for t in page.locator('[role="tabpanel"][data-state="active"] button').all_inner_texts():
        m = re.search(r"(\d+)\s*musiciens?", t)
        if m:
            total += int(m.group(1))
    return total


def test_annuaire_region_departement_coherents_sans_admin(page):
    """Chaque musicien rangé dans un département doit aussi être compté dans sa région ; aucun compte admin listé."""
    login(page, "musician")
    page.wait_for_selector('[data-testid="profile-btn"]', timeout=20000)
    tab = page.get_by_role("tab", name=re.compile(r"Musiciens$")).first
    tab.focus(); tab.click(force=True)
    page.wait_for_timeout(2500)
    page.locator('[role=tab]:has-text("Région")').first.click(force=True)
    page.wait_for_timeout(800)
    n_region = _sum_counts(page, "région")
    page.locator('[role=tab]:has-text("Département")').first.click(force=True)
    page.wait_for_timeout(800)
    n_dept = _sum_counts(page, "département")
    print(f"total régions={n_region} total départements={n_dept}")
    body = page.inner_text("body").lower()
    assert "admin.test" not in body and "admin test" not in body, "profil admin visible dans l'annuaire"
    assert_alive(page, "annuaire")
    assert n_region == n_dept, f"annuaire incohérent : {n_region} musicien(s) par région vs {n_dept} par département"


import re  # noqa: E402


# ---------- Toast temps réel ----------
def test_toast_temps_reel_une_seule_fois(page):
    page.add_init_script("""
      window.__wsToasts = 0;
      new MutationObserver(() => {
        document.querySelectorAll('[data-sonner-toast]').forEach(t => {
          if (!t.__seen && t.textContent.includes('Notifications temps réel activées')) { t.__seen = 1; window.__wsToasts++; }
        });
      }).observe(document, {subtree: true, childList: true});
      window.addEventListener('beforeunload', () => sessionStorage.setItem('__wsT', String((+sessionStorage.getItem('__wsT')||0) + window.__wsToasts)));
    """)
    login(page, "musician")
    page.wait_for_selector('[data-testid="profile-btn"]', timeout=20000)
    page.wait_for_timeout(4000)
    for name in ("Planning", "Amis", "Groupes"):
        t = page.get_by_role("tab", name=re.compile(name)).first
        t.focus(); t.click(force=True)
        page.wait_for_timeout(1500)
    page.goto(f"{BASE}/musician/dffefd04-0baa-4b83-b87c-27c68d82adc4")
    page.wait_for_timeout(2500)
    page.go_back()
    page.wait_for_selector('[data-testid="profile-btn"]', timeout=20000)
    page.wait_for_timeout(4000)
    total = page.evaluate("(+sessionStorage.getItem('__wsT')||0) + window.__wsToasts")
    assert total <= 1, f"toast « Notifications temps réel activées » affiché {total} fois"


# ---------- Mélomane / admin / public ----------
def test_melomane_carte_tuiles_osm(page):
    login(page, "melomane")
    page.wait_for_timeout(4000)
    tiles = page.locator("img.leaflet-tile")
    if tiles.count() == 0:
        t = page.get_by_role("tab", name=re.compile("Carte")).first
        if t.count():
            t.click(force=True)
            page.wait_for_timeout(3000)
    page.wait_for_selector("img.leaflet-tile-loaded", timeout=15000)
    srcs = page.eval_on_selector_all("img.leaflet-tile-loaded", "els => els.map(e => e.src)")
    assert any("openstreetmap" in s or "tile" in s for s in srcs), srcs[:3]
    assert_alive(page, "carte mélomane")


def test_admin_stripe_verifier_et_doublons_analyser(page):
    login(page, "admin")
    page.wait_for_selector('[data-testid="admin-tab-stripe"]', timeout=20000)
    page.click('[data-testid="admin-tab-stripe"]', force=True)
    page.wait_for_timeout(1500)
    btn = page.get_by_role("button", name=re.compile("Vérifier", re.I)).first
    btn.click()
    page.wait_for_timeout(5000)
    txt = page.inner_text("body")
    assert re.search(r"test", txt, re.I), "mode test Stripe non affiché"
    assert_alive(page, "admin stripe")
    page.click('[data-testid="admin-tab-band-duplicates"]', force=True)
    page.wait_for_timeout(1500)
    page.get_by_role("button", name=re.compile("Analyser", re.I)).first.click()
    page.wait_for_timeout(5000)
    assert_alive(page, "admin doublons")


@pytest.mark.parametrize("path", ["/map", "/leaderboard", "/badges", "/cookies"])
def test_pages_publiques_complementaires(page, path):
    page.goto(BASE + path)
    page.wait_for_load_state("networkidle", timeout=25000)
    assert_alive(page, path)


def test_contact_formulaire_validation(page):
    page.goto(f"{BASE}/contact")
    page.wait_for_load_state("networkidle", timeout=20000)
    assert page.locator("form input, form textarea").count() >= 3, "formulaire contact incomplet"
    page.locator('form button[type="submit"], form button').last.click()
    page.wait_for_timeout(1000)
    assert "/contact" in page.url
    assert_alive(page, "contact")


# ---------- Établissement : créneau de planning (création puis suppression) ----------
def test_etablissement_creneau_creer_puis_supprimer(page):
    tok = api_token("venue")
    title = f"TEST_Slot_{int(time.time())}"
    created = []
    try:
        login(page, "venue")
        page.wait_for_selector('[data-testid="venue-dashboard"]', timeout=20000)
        t = page.get_by_role("tab", name="Planning").first
        t.focus(); t.click(force=True)
        page.wait_for_timeout(2500)
        page.locator('button:has-text("Libre")').nth(5).click()
        dlg = page.locator('[role="dialog"]').last
        dlg.get_by_placeholder("Ex: Soirée Rock, Concert acoustique...").fill(title)
        dlg.get_by_role("button", name="Créer le créneau").click()
        page.wait_for_timeout(3500)
        slots = requests.get(f"{API}/planning", headers=hdr(tok), timeout=20).json()
        created = [s for s in slots if s.get("title") == title]
        assert len(created) == 1, f"créneau non créé ({len(created)})"
        assert_alive(page, "création créneau")
        # suppression via l'interface : clic sur le jour du créneau puis bouton Supprimer
        day = int(created[0]["date"][-2:])
        page.locator(f'button:has-text("{day}")').filter(has_not_text="Libre").first.click()
        page.wait_for_timeout(1500)
        print("MODALE:", page.locator('[role="dialog"]').last.inner_text()[:300].replace("\n", " | "))
        page.once("dialog", lambda d: d.accept())
        page.locator('[role="dialog"]').last.get_by_role("button", name=re.compile("Supprimer")).first.click()
        page.wait_for_timeout(1500)
        confirm = page.locator('[role="alertdialog"] button, [role="dialog"] button', has_text=re.compile("Supprimer|Confirmer|Oui"))
        if confirm.count():
            confirm.last.click()
        page.wait_for_timeout(3000)
        slots = requests.get(f"{API}/planning", headers=hdr(tok), timeout=20).json()
        assert not [s for s in slots if s.get("title") == title], "créneau non supprimé via l'interface"
        created = []
        assert_alive(page, "suppression créneau")
    finally:
        for s in created:
            requests.delete(f"{API}/planning/{s['id']}", headers=hdr(tok), timeout=20)
