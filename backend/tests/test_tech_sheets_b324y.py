# Build 324y — Fiche technique : upload/download/delete (admin projet), demandes établissement, approbation par lien email
import os
import subprocess
import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    for line in open('/app/frontend/.env'):
        if line.startswith('REACT_APP_BACKEND_URL='):
            BASE_URL = line.split('=', 1)[1].strip().rstrip('/')

MUS = ("test.musicien@jamconnexion-test.fr", "Jc-XJJAgedu8EQ4V4VG")
VEN = ("test.etablissement@jamconnexion-test.fr", "Jc-g28_WZrkYDxzzqNt")
MUSICIAN_ID = "de1f5020-9495-4fc6-bdc7-16344bd56056"
JAM_ID = "2e27f9d7-e8e4-4556-b080-3707e9c384e5"
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n" * 20


def _test_db():
    """Preview test DB only (jamconnexion_test) — URL read from the running backend's env."""
    pid = subprocess.check_output("pgrep -f 'uvicorn server' | head -1", shell=True).decode().strip()
    env = dict(l.split('=', 1) for l in open(f"/proc/{pid}/environ").read().split('\0') if '=' in l)
    url = "".join(env["MONGO_URL_TEST"].split()).rstrip('.')
    return MongoClient(url)["jamconnexion_test"]


def _login(cred):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": cred[0], "password": cred[1]})
    if r.status_code != 200:
        pytest.skip(f"login failed {cred[0]}: {r.status_code}")
    return {"Authorization": f"Bearer {r.json().get('token') or r.json().get('access_token')}"}


@pytest.fixture(scope="module")
def mus():
    return _login(MUS)


@pytest.fixture(scope="module")
def ven():
    return _login(VEN)


@pytest.fixture(scope="module")
def db():
    return _test_db()


@pytest.fixture(scope="module")
def solo_id(db):
    m = db.musicians.find_one({"id": MUSICIAN_ID}, {"_id": 0, "bands": 1})
    solo = next((b for b in m.get("bands") or [] if b.get("band_type") == "Solo"), None)
    assert solo and solo.get("id"), "Solo project with id expected"
    return solo["id"]


class TestTechSheetCRUD:
    def test_get_initially(self, mus, solo_id):
        r = requests.get(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus)
        assert r.status_code == 200 and "tech_sheet" in r.json()

    def test_venue_cannot_upload(self, ven, solo_id):
        r = requests.post(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=ven,
                          files={"file": ("TEST_fiche.pdf", PDF, "application/pdf")})
        assert r.status_code == 403

    def test_venue_cannot_get_or_download(self, ven, solo_id):
        assert requests.get(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=ven).status_code == 403
        assert requests.get(f"{BASE_URL}/api/tech-sheets/band/{solo_id}/file", headers=ven).status_code == 403

    def test_no_auth(self, solo_id):
        r = requests.get(f"{BASE_URL}/api/tech-sheets/band/{solo_id}")
        assert r.status_code in (401, 403)

    def test_too_big(self, mus, solo_id):
        r = requests.post(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus,
                          files={"file": ("TEST_big.pdf", b"0" * (6 * 1024 * 1024), "application/pdf")})
        assert r.status_code == 413

    def test_bad_type(self, mus, solo_id):
        r = requests.post(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus,
                          files={"file": ("TEST.txt", b"hello", "text/plain")})
        assert r.status_code == 422

    def test_empty_file(self, mus, solo_id):
        r = requests.post(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus,
                          files={"file": ("TEST_empty.pdf", b"", "application/pdf")})
        assert r.status_code == 422

    def test_unknown_band(self, mus):
        r = requests.get(f"{BASE_URL}/api/tech-sheets/band/does-not-exist-xyz", headers=mus)
        assert r.status_code == 404

    def test_upload_replace_download(self, mus, solo_id, db):
        r = requests.post(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus,
                          files={"file": ("TEST_fiche.pdf", PDF, "application/pdf")})
        assert r.status_code == 200, r.text
        assert r.json()["tech_sheet"]["filename"] == "TEST_fiche.pdf"
        r = requests.post(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus,
                          files={"file": ("TEST_fiche2.png", b"\x89PNG\r\n\x1a\n" + b"0" * 100, "image/png")})
        assert r.status_code == 200
        g = requests.get(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus).json()["tech_sheet"]
        assert g["filename"] == "TEST_fiche2.png" and g["size"] == 108
        assert db.tech_sheets.count_documents({"band_keys": solo_id}) == 1  # replaced, not duplicated
        d = requests.get(f"{BASE_URL}/api/tech-sheets/band/{solo_id}/file", headers=mus)
        assert d.status_code == 200 and d.content.startswith(b"\x89PNG")

    def test_non_ascii_filename_download(self, mus, solo_id):
        r = requests.post(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus,
                          files={"file": ("TEST_fiche_bœuf_🎸.pdf", PDF, "application/pdf")})
        assert r.status_code == 200
        d = requests.get(f"{BASE_URL}/api/tech-sheets/band/{solo_id}/file", headers=mus)
        assert d.status_code == 200, f"download non-ascii filename -> {d.status_code}"


class TestTechSheetRequests:
    def test_musician_cannot_request(self, mus):
        r = requests.post(f"{BASE_URL}/api/tech-sheet-requests", headers=mus,
                          json={"kind": "jams", "event_id": JAM_ID, "performer_ref": MUSICIAN_ID})
        assert r.status_code == 403

    def test_bad_kind(self, ven):
        r = requests.post(f"{BASE_URL}/api/tech-sheet-requests", headers=ven,
                          json={"kind": "foo", "event_id": JAM_ID, "performer_ref": MUSICIAN_ID})
        assert r.status_code == 422

    def test_wrong_performer(self, ven):
        r = requests.post(f"{BASE_URL}/api/tech-sheet-requests", headers=ven,
                          json={"kind": "jams", "event_id": JAM_ID, "performer_ref": "someone-else"})
        assert r.status_code == 422

    def test_full_flow(self, ven, mus, solo_id, db):
        # delete sheet first to test "no sheet" page
        requests.delete(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus)
        r = requests.post(f"{BASE_URL}/api/tech-sheet-requests", headers=ven,
                          json={"kind": "jams", "event_id": JAM_ID, "performer_ref": MUSICIAN_ID})
        assert r.status_code == 200, r.text
        req = r.json()
        assert req["status"] in ("pending", "sent")
        # idempotent within 24h
        r2 = requests.post(f"{BASE_URL}/api/tech-sheet-requests", headers=ven,
                           json={"kind": "jams", "event_id": JAM_ID, "performer_ref": MUSICIAN_ID})
        assert r2.json()["id"] == req["id"]
        lst = requests.get(f"{BASE_URL}/api/venues/me/tech-sheet-requests", headers=ven).json()
        assert any(x["id"] == req["id"] for x in lst)
        doc = db.tech_sheet_requests.find_one({"id": req["id"]})
        if doc["status"] == "sent":
            pytest.skip("request already sent earlier")
        # musician request email in outbox
        mail = db.email_outbox.find_one({"to": MUS[0], "html": {"$regex": req["id"]}})
        assert mail is not None, "musician request email not found in outbox"
        url = f"{BASE_URL}/api/tech-sheet-requests/{req['id']}/approve"
        assert "pas valide" in requests.get(url, params={"t": "wrong"}).text
        assert "Aucune fiche technique" in requests.get(url, params={"t": doc["token"]}).text
        requests.post(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus,
                      files={"file": ("TEST_fiche_flow.pdf", PDF, "application/pdf")})
        ok = requests.get(url, params={"t": doc["token"]}).text
        assert "Merci" in ok and "envoy" in ok
        assert "déjà été envoyée" in requests.get(url, params={"t": doc["token"]}).text
        out = db.email_outbox.find_one({"to": VEN[0], "attachments": "TEST_fiche_flow.pdf"})
        assert out is not None, "venue email with attachment not in outbox"
        lst = requests.get(f"{BASE_URL}/api/venues/me/tech-sheet-requests", headers=ven).json()
        assert next(x for x in lst if x["id"] == req["id"])["status"] == "sent"

    def test_cleanup_delete(self, mus, solo_id):
        r = requests.delete(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus)
        assert r.status_code == 200
        assert requests.get(f"{BASE_URL}/api/tech-sheets/band/{solo_id}", headers=mus).json()["tech_sheet"] is None
