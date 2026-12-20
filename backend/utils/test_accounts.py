"""Build 322 — comptes de test en production : créés depuis l'admin, exclus des stats, de la carte et des emails automatiques."""
import secrets
import uuid
from datetime import datetime, timezone, timedelta

from utils.auth import hash_password

NOT_TEST = {"is_test_account": {"$ne": True}}
DOMAIN = "jamconnexion-test.fr"
ACCOUNTS = [
    {"key": "venue", "role": "venue", "label": "Établissement (essai)", "email": f"test.etablissement@{DOMAIN}", "name": "TEST Établissement Jam Connexion"},
    {"key": "musician", "role": "musician", "label": "Musicien majeur (Solo)", "email": f"test.musicien@{DOMAIN}", "name": "TEST Musicien"},
    {"key": "minor", "role": "musician", "label": "Musicien mineur (16 ans)", "email": f"test.mineur@{DOMAIN}", "name": "TEST Musicien Mineur"},
    {"key": "melomane", "role": "melomane", "label": "Mélomane (Narbonne)", "email": f"test.melomane@{DOMAIN}", "name": "TEST Mélomane"},
]
# Ville de test : Narbonne (coordonnées réelles, adresse fictive marquée TEST)
LOC = {"city": "Narbonne", "postal_code": "11100", "department": "11", "region": "Occitanie", "latitude": 43.1833, "longitude": 3.0042}


def _birth(years: int) -> str:
    today = datetime.now(timezone.utc).date()
    return today.replace(year=today.year - years).isoformat()


async def _profile(db, acc: dict, user_id: str, now: str) -> None:
    flag = {"is_test_account": True}
    if acc["role"] == "venue":
        if not await db.venues.find_one({"user_id": user_id}):
            await db.venues.insert_one({"id": str(uuid.uuid4()), "user_id": user_id, "name": acc["name"], "address": "1 rue du Test (compte de test)",
                                        "description": "Compte de test interne — ne pas contacter.", "music_styles": [], "created_at": now,
                                        "subscription_status": "trial", **LOC, **flag})
        await db.venues.update_one({"user_id": user_id}, {"$set": flag})
    elif acc["role"] == "musician":
        m = await db.musicians.find_one({"user_id": user_id}, {"_id": 0, "id": 1})
        if not m:
            m = {"id": str(uuid.uuid4())}
            await db.musicians.insert_one({"id": m["id"], "user_id": user_id, "pseudo": acc["name"], "artist_type": "Musicien",
                                           "instruments": ["Guitare"], "music_styles": ["Rock"], "created_at": now,
                                           "subscription_tier": "free", "subscription_status": "inactive", "is_pro": False,
                                           **LOC, **flag})
        await db.musicians.update_one({"user_id": user_id}, {"$set": flag})
        band = await db.bands.find_one({"leader_id": m["id"], "band_type": "Solo"}, {"_id": 0, "id": 1})
        if not band:
            band = {"id": str(uuid.uuid4())}
            await db.bands.insert_one({"id": band["id"], "name": f"{acc['name']} (Solo)", "leader_id": m["id"], "leader_name": acc["name"],
                                       "admin_id": user_id, "band_type": "Solo", "description": "Projet Solo de test", "music_styles": ["Rock"],
                                       "city": LOC["city"], "members_count": 1, "is_public": False, "created_at": now,
                                       "members": [{"id": m["id"], "user_id": user_id, "name": acc["name"], "role": "leader"}], **flag})
        # projet Solo visible dans le profil (copie dans musicians.bands, comme après une sauvegarde)
        await db.musicians.update_one({"user_id": user_id, "bands.band_type": {"$ne": "Solo"}}, {"$push": {"bands": {
            "id": band["id"], "band_id": band["id"], "name": f"{acc['name']} (Solo)", "band_type": "Solo",
            "admin_id": user_id, "description": "Projet Solo de test", "music_styles": ["Rock"], "city": LOC["city"],
            "postal_code": LOC["postal_code"], "department": LOC["department"], "region": LOC["region"], "members_count": 1,
            "is_public": False, "jam_host": False, "karaoke_host": False, "spectacle_host": False}}})
    else:
        if not await db.melomanes.find_one({"user_id": user_id}):
            await db.melomanes.insert_one({"id": str(uuid.uuid4()), "user_id": user_id, "pseudo": acc["name"], "favorite_styles": [],
                                           "created_at": now, **LOC, **flag})
        await db.melomanes.update_one({"user_id": user_id}, {"$set": flag})


async def create_or_reset(db) -> list:
    """Crée les 4 comptes (ou réinitialise leur mot de passe) ; les mots de passe ne sont renvoyés qu'ici, jamais stockés en clair."""
    now = datetime.now(timezone.utc).isoformat()
    out = []
    for acc in ACCOUNTS:
        password = "Jc-" + secrets.token_urlsafe(12)
        fields = {"password": hash_password(password), "email_verified": True, "is_test_account": True,
                  "weekend_digest_opt_out": True, "winback_opt_out": True, "auto_delete_if_unverified": False}
        if acc["role"] == "venue":
            end = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
            fields.update(subscription_status="trial", trial_end=end, signup_trial_end=end)
        if acc["role"] == "musician":
            fields["birth_date"] = _birth(16 if acc["key"] == "minor" else 30)
        user = await db.users.find_one({"email": acc["email"]}, {"_id": 0, "id": 1})
        if user:
            await db.users.update_one({"id": user["id"]}, {"$set": fields})
            user_id = user["id"]
        else:
            user_id = str(uuid.uuid4())
            await db.users.insert_one({"id": user_id, "email": acc["email"], "name": acc["name"], "role": acc["role"], "created_at": now, **fields})
        await _profile(db, acc, user_id, now)
        out.append({"key": acc["key"], "label": acc["label"], "role": acc["role"], "email": acc["email"], "password": password})
    return out


async def status(db) -> list:
    out = []
    for acc in ACCOUNTS:
        u = await db.users.find_one({"email": acc["email"]}, {"_id": 0, "created_at": 1})
        out.append({"key": acc["key"], "label": acc["label"], "role": acc["role"], "email": acc["email"], "exists": bool(u)})
    return out


async def is_test_user(db, user_id: str) -> bool:
    return bool(await db.users.find_one({"id": user_id, "is_test_account": True}, {"_id": 1}))


DEMO = {"is_test_account": True, "test_pro_demo": True}


async def seed_pro_demo(db) -> dict:
    """Build 323a — test.musicien en PRO de test (sans Stripe) + 2 soirées acceptées (bœuf animé, DJ), sans notification."""
    from utils.jam_host import respond
    mu = await db.users.find_one({"email": ACCOUNTS[1]["email"], "is_test_account": True}, {"_id": 0, "id": 1})
    vu = await db.users.find_one({"email": ACCOUNTS[0]["email"], "is_test_account": True}, {"_id": 0, "id": 1})
    if not mu or not vu:
        return {"ok": False, "detail": "Créez d'abord les comptes de test"}
    m = await db.musicians.find_one({"user_id": mu["id"]}, {"_id": 0})
    venue = await db.venues.find_one({"user_id": vu["id"]}, {"_id": 0})
    now = datetime.now(timezone.utc)
    await db.musicians.update_one({"id": m["id"]}, {"$set": {"subscription_tier": "pro", "subscription_status": "active", "is_pro": True,
                                                            "test_pro": True, "subscription_started": now.isoformat()}})
    # nettoyage d'un précédent jeu de démo (idempotent)
    old = [e["id"] async for e in db.jams.find(DEMO, {"_id": 0, "id": 1})] + [e["id"] async for e in db.concerts.find(DEMO, {"_id": 0, "id": 1})]
    await db.jams.delete_many(DEMO)
    await db.concerts.delete_many(DEMO)
    if old:
        await db.musicians.update_one({"id": m["id"]}, {"$pull": {"concerts": {"id": {"$in": old}}}})
        await db.musician_accounting.delete_many({"event_id": {"$in": old}})
    solo = next((b.get("name") for b in m.get("bands") or [] if b.get("band_type") == "Solo"), m.get("pseudo"))
    base = {"venue_id": venue["id"], "venue_name": venue["name"], "city": venue.get("city"), "created_at": now.isoformat(), **DEMO}
    jam = {**base, "id": str(uuid.uuid4()), "title": "TEST Bœuf animé", "date": (now + timedelta(days=14)).date().isoformat(),
           "start_time": "21:00", "end_time": "23:30", "music_styles": ["Rock"], "organizer_type": "host",
           "jam_host_musician_id": m["id"], "jam_host_name": solo, "jam_host_status": "pending",
           "payment": "80 €", "amount": 80.0, "payment_method": "facture", "payment_mode": "virement", "payment_status": "pending"}
    await db.jams.insert_one(dict(jam))
    await respond(db, jam, m, True, kind="jams", notify_venue=False)
    invoice_url = _demo_invoice(mu["id"], jam, venue, solo)
    await db.jams.update_one({"id": jam["id"]}, {"$set": {"invoice_file": invoice_url, "host_invoice_file": invoice_url, "host_invoice_at": now.isoformat()}})
    await db.musician_accounting.update_one({"musician_id": mu["id"], "event_id": jam["id"]}, {"$set": {"invoice_file": invoice_url}})
    await db.musicians.update_one({"id": m["id"], "concerts.id": jam["id"]}, {"$set": {"concerts.$.invoice_file": invoice_url, "concerts.$.invoice_url": invoice_url}})
    dj = {**base, "id": str(uuid.uuid4()), "title": "TEST Soirée DJ", "date": (now + timedelta(days=21)).date().isoformat(),
          "start_time": "22:00", "end_time": "02:00", "bands": [{"name": solo}], "status": "confirmed",
          "amount": 150.0, "payment": "150 €", "payment_method": "facture", "payment_mode": "virement", "payment_status": "pending"}
    await db.concerts.insert_one(dict(dj))
    await db.musicians.update_one({"id": m["id"]}, {"$push": {"concerts": {
        "id": dj["id"], "event_kind": "dj", "title": dj["title"], "date": dj["date"], "start_time": dj["start_time"], "time": dj["start_time"],
        "end_time": dj["end_time"], "venue_id": venue["id"], "venue_name": venue["name"], "city": venue.get("city"),
        "region": venue.get("region"), "department": venue.get("department"), "band_name": solo, "status": "confirmed",
        "amount": 150.0, "payment": "150 €", "payment_method": "facture", "payment_mode": "virement", "is_guso": False,
        "payment_status": "pending", "source": "venue"}}})
    await db.musician_accounting.update_one(
        {"musician_id": mu["id"], "event_id": dj["id"]},
        {"$set": {"event_id": dj["id"], "musician_id": mu["id"], "event_type": "concert", "amount": 150.0, "payment_method": "facture",
                  "payment_status": "pending", "is_guso": False, "notes": f"Soirée DJ — {venue['name']}", "updated_at": now},
         "$setOnInsert": {"created_at": now}}, upsert=True)
    return {"ok": True, "musician_pro": True, "events": [{"event_kind": "jams", "id": jam["id"], "date": jam["date"], "cachet": 80.0, "invoice_url": invoice_url},
                                                         {"event_kind": "dj", "id": dj["id"], "date": dj["date"], "cachet": 150.0}]}


def _demo_invoice(user_id: str, jam: dict, venue: dict, solo: str) -> str:
    """Build 323c — facture PDF d'exemple (marquée TEST) déposée par l'animateur test."""
    import io
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from utils.storage import upload_document
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    lines = ["FACTURE D'EXEMPLE - COMPTE DE TEST (sans valeur)", "", f"Émetteur : {solo}", f"Client : {venue['name']}",
             f"Prestation : animation « {jam['title']} » du {jam['date']} ({jam['start_time']}-{jam['end_time']})",
             "Montant : 80,00 EUR", "Règlement : virement", f"Référence : TEST-{jam['id'][:8]}"]
    y = 780
    for i, t in enumerate(lines):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 14 if i == 0 else 11)
        c.drawString(60, y, t)
        y -= 24
    c.save()
    return upload_document(file_data=buf.getvalue(), user_id=user_id, filename=f"{jam['id']}-animateur.pdf",
                           content_type="application/pdf", folder="invoices")["url"]
