"""Données fictives pour la vidéo pub : ajoutées sur un compte établissement, supprimables en un clic (marque video_demo)."""
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from utils.auth import hash_password

TAG = {"video_demo": True}
ASSETS = Path(__file__).resolve().parent.parent / "assets" / "video_demo"
MUSICIANS = [
    {"key": "lea", "pseudo": "Léa Martin", "instruments": ["Chant", "Guitare acoustique"], "styles": ["Pop", "Chanson française"], "level": "Confirmé",
     "bio": "Chanteuse pop-folk, reprises et compos en français."},
    {"key": "hugo", "pseudo": "Hugo Bernard", "instruments": ["Guitare électrique"], "styles": ["Rock", "Blues"], "level": "Expert",
     "bio": "Guitariste blues-rock, 15 ans de scène dans le Sud."},
    {"key": "sacha", "pseudo": "Sacha Roux", "instruments": ["Guitare", "Basse"], "styles": ["Funk", "Jazz"], "level": "Confirmé",
     "bio": "Bassiste funk et jazz, toujours partant pour un bœuf."},
]
BAND_NAME = "Les Nuits Blanches"
COLLECTIONS = ("jams", "karaoke", "spectacle", "concerts", "planning_slots", "applications", "reviews", "notifications")


def _upload(name: str, user_id: str, image_type: str, folder: str) -> str:
    from utils.storage import upload_image
    return upload_image((ASSETS / f"{name}.jpg").read_bytes(), user_id, image_type, folder)["url"]


def _day(now: datetime, days: int) -> str:
    return (now + timedelta(days=days)).date().isoformat()


async def purge_video_demo(db, email: str) -> dict:
    user = await db.users.find_one({"email": email.strip().lower(), "role": "venue"}, {"_id": 0, "id": 1})
    venue = await db.venues.find_one({"user_id": user["id"]}, {"_id": 0}) if user else None
    if not venue:
        return {"ok": False, "detail": "Aucun établissement avec cet email"}
    q = {"video_demo": True, "video_demo_venue": venue["id"]}
    deleted = {c: (await db[c].delete_many(q)).deleted_count for c in COLLECTIONS}
    urls = venue.get("video_demo_gallery") or []
    await db.venues.update_one({"id": venue["id"]}, {"$pull": {"gallery": {"$in": urls}, "gallery_tags": {"url": {"$in": urls}}},
                                                     "$unset": {"video_demo_gallery": ""}})
    fake = [u["id"] async for u in db.users.find(q, {"_id": 0, "id": 1})]
    mids = [m["id"] async for m in db.musicians.find({"user_id": {"$in": fake}}, {"_id": 0, "id": 1})]
    await db.bands.delete_many(q)
    await db.musicians.delete_many({"user_id": {"$in": fake}})
    await db.notifications.delete_many({"user_id": {"$in": fake}})
    await db.users.delete_many(q)
    return {"ok": True, "deleted": {**deleted, "photos": len(urls), "musiciens": len(mids)}}


async def seed_video_demo(db, email: str) -> dict:
    user = await db.users.find_one({"email": email.strip().lower(), "role": "venue"}, {"_id": 0, "id": 1})
    venue = await db.venues.find_one({"user_id": user["id"]}, {"_id": 0}) if user else None
    if not venue:
        return {"ok": False, "detail": "Aucun établissement avec cet email"}
    await purge_video_demo(db, email)
    venue = await db.venues.find_one({"id": venue["id"]}, {"_id": 0})
    now = datetime.now(timezone.utc)
    iso = now.isoformat()
    vid = {"video_demo": True, "video_demo_venue": venue["id"]}
    loc = {k: venue.get(k) for k in ("city", "postal_code", "department", "region", "latitude", "longitude")}
    base = {"venue_id": venue["id"], "venue_name": venue["name"], "created_at": iso, **vid}

    # musiciens fictifs (exclus des listes publiques comme les comptes de test)
    people = {}
    for p in MUSICIANS:
        uid, mid = str(uuid.uuid4()), str(uuid.uuid4())
        await db.users.insert_one({"id": uid, "email": f"{p['key']}.{uid[:6]}@demo-video.jamconnexion-test.fr", "name": p["pseudo"],
                                   "role": "musician", "password": hash_password(secrets.token_urlsafe(24)), "email_verified": True,
                                   "is_test_account": True, "weekend_digest_opt_out": True, "winback_opt_out": True,
                                   "created_at": iso, **vid})
        img = _upload(p["key"], uid, "profile", "profiles")
        await db.musicians.insert_one({"id": mid, "user_id": uid, "pseudo": p["pseudo"], "artist_type": "Musicien", "bio": p["bio"],
                                       "instruments": p["instruments"], "music_styles": p["styles"], "experience_level": p["level"],
                                       "profile_image": img, "subscription_tier": "free", "is_pro": False, "concerts": [], "bands": [],
                                       "created_at": iso, "is_test_account": True, **loc, **vid})
        people[p["key"]] = {"user_id": uid, "id": mid, "name": p["pseudo"], "image": img}

    # groupe fictif inscrit, administré par Hugo
    hugo = people["hugo"]
    bid = f"band_{uuid.uuid4().hex[:16]}"
    band_img = _upload("band", hugo["user_id"], "standard", "bands")
    band = {"id": bid, "name": BAND_NAME, "band_type": "Groupe de compositions", "members_count": 4, "music_styles": ["Rock", "Blues"],
            "description": "Rock-blues énergique, compos et reprises revisitées.", "photo": band_img, "profile_image": band_img,
            "city": venue.get("city"), "is_public": True, "looking_for_concerts": True}
    await db.bands.insert_one({**band, "leader_id": hugo["id"], "leader_name": hugo["name"], "admin_id": hugo["user_id"],
                               "invite_code": secrets.token_hex(3).upper(), "created_at": iso, "is_test_account": True,
                               "members": [{"id": hugo["id"], "user_id": hugo["user_id"], "name": hugo["name"], "role": "leader"}], **vid})
    await db.musicians.update_one({"id": hugo["id"]}, {"$push": {"bands": {**band, "band_id": bid, "admin_id": hugo["user_id"], "is_admin": True}}})

    # bœufs, karaoké, spectacle (organisés par l'établissement)
    jams = [
        {**base, "id": str(uuid.uuid4()), "title": "Bœuf blues du jeudi", "date": _day(now, 4), "start_time": "20:30", "end_time": "23:30",
         "music_styles": ["Blues", "Rock"], "expected_musicians": 8, "has_pa_system": True, "instruments_available": ["Batterie", "Ampli basse", "Ampli guitare"],
         "description": "Amenez votre instrument, la batterie et les amplis sont sur place !", "organizer_type": "venue"},
        {**base, "id": str(uuid.uuid4()), "title": "Jam session jazz & funk", "date": _day(now, 11), "start_time": "21:00", "end_time": "00:00",
         "music_styles": ["Jazz", "Funk"], "expected_musicians": 6, "has_pa_system": True, "instruments_available": ["Piano", "Batterie"],
         "description": "Standards et grooves, tous niveaux bienvenus.", "organizer_type": "venue"},
    ]
    await db.jams.insert_many([dict(j) for j in jams])
    await db.karaoke.insert_one({**base, "id": str(uuid.uuid4()), "title": "Karaoké des années 80", "date": _day(now, 8), "start_time": "21:00",
                                 "end_time": "01:00", "music_styles": ["Pop", "Variété"], "description": "Micro ouvert, tubes des années 80 et 90 !",
                                 "organizer_type": "venue"})
    await db.spectacle.insert_one({**base, "id": str(uuid.uuid4()), "title": "Soirée stand-up", "date": _day(now, 15), "start_time": "20:30",
                                   "type": "Stand-up", "artist_name": "Les Drôles du Sud", "price": "10 €",
                                   "description": "Trois humoristes, une heure trente de rires.", "organizer_type": "venue",
                                   "amount": 300.0, "payment_method": "facture", "payment_mode": "virement", "payment_status": "pending"})

    # concerts : un passé (payé) et un à venir rattaché au groupe inscrit, en attente de confirmation
    past = {**base, "id": str(uuid.uuid4()), "title": "Concert Duo Sunset", "date": _day(now, -9), "start_time": "21:00",
            "music_styles": ["Pop", "Folk"], "bands": [{"name": "Duo Sunset", "members_count": 2}], "status": "confirmed",
            "amount": 250.0, "payment": "250 €", "payment_method": "facture", "payment_mode": "virement", "payment_status": "Payé"}
    future = {**base, "id": str(uuid.uuid4()), "title": f"Concert {BAND_NAME}", "date": _day(now, 13), "start_time": "21:30",
              "music_styles": ["Rock", "Blues"], "band_id": bid, "band_ids": [bid], "band_name": BAND_NAME,
              "bands": [{"id": bid, "name": BAND_NAME, "musician_id": hugo["id"], "members_count": 4}], "status": "confirmed",
              "amount": 400.0, "payment": "400 €", "payment_method": "facture", "payment_mode": "virement", "payment_status": "pending",
              "band_confirmations": {bid: "pending"}, "band_confirmation_requested_at": {bid: iso}}
    await db.concerts.insert_many([dict(past), dict(future)])
    await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": hugo["user_id"], "type": "band_confirmation",
                                       "title": f"📅 Date à confirmer — {BAND_NAME}",
                                       "message": f"{venue['name']} a ajouté « {BAND_NAME} » le {future['date']} à 21:30.",
                                       "link": f"/musician?tab=profile&band={bid}", "read": False, "created_at": iso, **vid})

    # créneau ouvert + 3 candidatures en attente
    slot = {**base, "id": str(uuid.uuid4()), "date": _day(now, 20), "time": "21:00", "title": "Soirée Pop-Rock du samedi",
            "music_styles": ["Pop", "Rock"], "description": "Nous cherchons un groupe ou un artiste pour animer la soirée.",
            "payment": "300 €", "payment_method": "facture", "num_bands_needed": 1, "application_type": "bands", "is_open": True,
            "artist_categories": [], "spectacle_genres": []}
    await db.planning_slots.insert_one(dict(slot))
    apps = [
        (people["lea"], None, "Léa Martin", "Bonjour ! Je propose un set pop-folk de 2 h, je viens avec mon matériel."),
        (people["hugo"], bid, BAND_NAME, "Salut ! Notre groupe rock-blues serait ravi de jouer chez vous, vidéos sur notre profil."),
        (people["sacha"], None, "Sacha Roux", "Bonjour, trio funk dispo à cette date, ambiance garantie !"),
    ]
    await db.applications.insert_many([{
        "id": str(uuid.uuid4()), "planning_slot_id": slot["id"], "musician_id": m["id"], "musician_name": m["name"],
        "musician_image": m["image"], "band_id": b, "band_name": n, "message": msg, "contact_via_messages_only": True,
        "status": "pending", "created_at": (now - timedelta(hours=i * 5 + 2)).isoformat(), **vid} for i, (m, b, n, msg) in enumerate(apps)])

    # avis d'un musicien sur l'établissement
    lea = people["lea"]
    await db.reviews.insert_one({"id": str(uuid.uuid4()), "venue_id": venue["id"], "musician_id": lea["id"], "musician_name": lea["name"],
                                 "musician_image": lea["image"], "event_id": past["id"], "event_title": past["title"], "event_type": "concert",
                                 "overall_rating": 4.5, "ambiance_rating": 5, "quality_rating": 4, "professionalism_rating": 5,
                                 "comment": "Super accueil, son au top et un public à l'écoute. On revient quand vous voulez !",
                                 "venue_response": None, "venue_response_date": None, "is_reported": False,
                                 "created_at": (now - timedelta(days=7)).isoformat(), **vid})

    # 3 photos de galerie étiquetées (dans la limite de 5)
    room = max(0, 5 - len(venue.get("gallery") or []))
    photos = [("scene", "scene"), ("facade", "facade"), ("interieur", "interieur")][:room]
    urls = []
    for name, tag in photos:
        url = _upload(name, user["id"], "standard", "gallery")
        urls.append(url)
        await db.venues.update_one({"id": venue["id"]}, {"$push": {"gallery": url, "gallery_tags": {"url": url, "tag": tag}}})
    await db.venues.update_one({"id": venue["id"]}, {"$set": {"video_demo_gallery": urls}})
    return {"ok": True, "venue": venue["name"], "created": {"boeufs": 2, "karaoke": 1, "spectacle": 1, "concerts": 2, "candidatures": 3,
                                                            "photos": len(urls), "avis": 1, "groupe": BAND_NAME},
            "photos_skipped": 3 - len(urls)}
