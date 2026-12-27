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
MELOMANES = ["Camille D.", "Julien P.", "Inès B.", "Thomas L.", "Manon R.", "Lucas G.", "Chloé V.", "Nathan M."]
COLLECTIONS = ("jams", "karaoke", "spectacle", "concerts", "planning_slots", "applications", "reviews", "notifications",
               "event_participations", "musician_accounting", "conversations", "messages")


async def _conversation(db, a: dict, b: dict, lines: list, vid: dict, now: datetime) -> None:
    """Conversation à deux : lines = [(0|1 expéditeur, texte, minutes avant maintenant)], le dernier message reste non lu."""
    cid = f"conv_{uuid.uuid4().hex[:12]}"
    people = [a, b]
    msgs = []
    for i, (who, text, ago) in enumerate(lines):
        at = now - timedelta(minutes=ago)
        last = i == len(lines) - 1
        msgs.append({"id": f"msg_{uuid.uuid4().hex[:12]}", "conversation_id": cid, "sender_id": people[who]["user_id"],
                     "sender_name": people[who]["name"], "sender_avatar": people[who].get("avatar"), "sender_image": people[who].get("avatar"),
                     "recipient_id": people[1 - who]["user_id"], "recipient_name": people[1 - who]["name"], "content": text, "type": "text",
                     "attachment": None, "is_read": not last, "read_by": [people[who]["user_id"]] + ([] if last else [people[1 - who]["user_id"]]),
                     "created_at": at, "updated_at": at, **vid})
    await db.messages.insert_many(msgs)
    end = msgs[-1]
    reader = people[1 - lines[-1][0]]["user_id"]
    await db.conversations.insert_one({
        "id": cid, "type": "direct",
        "participants": [{**{k: p.get(k) for k in ("user_id", "role", "name", "avatar")}, "last_read_at": end["created_at"] if p["user_id"] != reader else None} for p in people],
        "last_message": {"content": end["content"], "sender_id": end["sender_id"], "created_at": end["created_at"]},
        "unread_count": {p["user_id"]: (1 if p["user_id"] == reader else 0) for p in people},
        "created_at": msgs[0]["created_at"], "updated_at": end["created_at"], **vid})


async def _fake_melomanes(db, vid: dict, loc: dict, iso: str) -> list:
    ids = []
    for name in MELOMANES:
        uid = str(uuid.uuid4())
        await db.users.insert_one({"id": uid, "email": f"melo.{uid[:8]}@demo-video.jamconnexion-test.fr", "name": name, "role": "melomane",
                                   "password": hash_password(secrets.token_urlsafe(24)), "email_verified": True, "is_test_account": True,
                                   "weekend_digest_opt_out": True, "winback_opt_out": True, "created_at": iso, **vid})
        await db.melomanes.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "pseudo": name, "favorite_styles": ["Rock", "Jazz"],
                                       "created_at": iso, "is_test_account": True, **loc, **vid})
        ids.append(uid)
    return ids


async def _participations(db, users: list, events: list, vid: dict, iso: str) -> int:
    docs = [{"id": str(uuid.uuid4()), "event_id": eid, "event_type": kind, "user_id": uid, "user_role": "melomane",
             "participant_id": uid, "participant_type": "melomane", "active": True, "created_at": iso, **vid}
            for eid, kind, n in events for uid in users[:n]]
    if docs:
        await db.event_participations.insert_many(docs)
    return len(docs)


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
    # événements créés en acceptant une candidature fictive
    slot_ids = [x["id"] async for x in db.planning_slots.find(q, {"_id": 0, "id": 1})]
    for c in ("concerts", "karaoke", "spectacle"):
        await db[c].delete_many({"venue_id": venue["id"], "planning_slot_id": {"$in": slot_ids}})
    deleted = {c: (await db[c].delete_many(q)).deleted_count for c in COLLECTIONS}
    urls = venue.get("video_demo_gallery") or []
    await db.venues.update_one({"id": venue["id"]}, {"$pull": {"gallery": {"$in": urls}, "gallery_tags": {"url": {"$in": urls}}},
                                                     "$unset": {"video_demo_gallery": ""}})
    fake = [u["id"] async for u in db.users.find(q, {"_id": 0, "id": 1})]
    mids = [m["id"] async for m in db.musicians.find({"user_id": {"$in": fake}}, {"_id": 0, "id": 1})]
    await db.bands.delete_many(q)
    await db.musicians.delete_many({"user_id": {"$in": fake}})
    await db.melomanes.delete_many({"user_id": {"$in": fake}})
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
    kid, sid = str(uuid.uuid4()), str(uuid.uuid4())
    await db.karaoke.insert_one({**base, "id": kid, "title": "Karaoké des années 80", "date": _day(now, 8), "start_time": "21:00",
                                 "end_time": "01:00", "music_styles": ["Pop", "Variété"], "description": "Micro ouvert, tubes des années 80 et 90 !",
                                 "organizer_type": "venue"})
    await db.spectacle.insert_one({**base, "id": sid, "title": "Soirée stand-up", "date": _day(now, 15), "start_time": "20:30",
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

    # avis de musiciens sur l'établissement (un avec réponse de l'établissement)
    reviews = [
        ("lea", 4.5, 5, 4, 5, "Super accueil, son au top et un public à l'écoute. On revient quand vous voulez !", None, 7),
        ("hugo", 5, 5, 5, 5, "Une des meilleures scènes de Montpellier : backline nickel, équipe aux petits soins et cachet réglé le soir même.",
         "Merci Hugo, ce fut un plaisir de vous recevoir ! À très vite pour une nouvelle date 🎸", 6),
        ("sacha", 4, 4, 4, 4, "Bœuf très convivial, beaux échanges entre musiciens. Petit bémol sur l'ampli basse un peu fatigué, mais l'ambiance compense largement.", None, 3),
    ]
    await db.reviews.insert_many([{
        "id": str(uuid.uuid4()), "venue_id": venue["id"], "musician_id": people[k]["id"], "musician_name": people[k]["name"],
        "musician_image": people[k]["image"], "event_id": past["id"], "event_title": past["title"], "event_type": "concert",
        "overall_rating": o, "ambiance_rating": a, "quality_rating": q_, "professionalism_rating": pro, "comment": c,
        "venue_response": r, "venue_response_date": (now - timedelta(days=d - 1)).isoformat() if r else None, "is_reported": False,
        "created_at": (now - timedelta(days=d)).isoformat(), **vid} for k, o, a, q_, pro, c, r, d in reviews])

    # conversations fictives établissement ↔ musiciens
    me = {"user_id": user["id"], "role": "venue", "name": venue["name"], "avatar": venue.get("profile_image")}
    mus = {k: {"user_id": v["user_id"], "role": "musician", "name": v["name"], "avatar": v["image"]} for k, v in people.items()}
    await _conversation(db, me, mus["hugo"], [
        (0, f"Bonjour Hugo ! On a ajouté « {BAND_NAME} » le {future['date'][8:10]}/{future['date'][5:7]} à 21 h 30, vous pouvez confirmer depuis le planning du groupe ?", 2900),
        (1, "Bonjour ! Super nouvelle, on est dispo. Je confirme ce soir avec le reste du groupe 👍", 2850),
        (0, "Parfait. Vous jouez 2 sets de 45 min, la batterie et les amplis sont sur place.", 2840),
        (1, "Top, on vient juste avec guitares et pédaliers. On peut faire la balance vers 19 h ?", 1500),
        (0, "Oui, 19 h c'est parfait. Repas offert pour les 4 musiciens 🍔", 1480),
        (1, "Génial, merci ! On partage l'événement sur nos réseaux dès demain.", 90)], vid, now)
    await _conversation(db, me, mus["lea"], [
        (1, "Bonjour, j'ai postulé pour la soirée Pop-Rock du samedi. Vous avez pu écouter mes vidéos ?", 1300),
        (0, "Bonjour Léa ! Oui, on adore ton répertoire. Tu es seule ou accompagnée ?", 1200),
        (1, "En solo guitare-voix, ou en duo avec un pianiste si vous préférez une formule plus festive.", 1180),
        (0, "Le duo serait top ! On revient vers toi d'ici vendredi pour te confirmer.", 45)], vid, now)
    await _conversation(db, me, mus["sacha"], [
        (1, "Merci pour le bœuf de jeudi dernier, ambiance géniale ! Vous en refaites un bientôt ?", 4300),
        (0, "Merci à toi Sacha ! Prochain bœuf jazz & funk le " + f"{jams[1]['date'][8:10]}/{jams[1]['date'][5:7]}" + ", on compte sur ta basse 😉", 4200),
        (1, "Je serai là ! Je ramène un ami batteur ?", 25)], vid, now)

    # mélomanes fictifs inscrits aux événements (compteur de participants)
    melos = await _fake_melomanes(db, vid, loc, iso)
    nb_part = await _participations(db, melos, [(jams[0]["id"], "jam", 7), (jams[1]["id"], "jam", 4), (kid, "karaoke", 8),
                                                (sid, "spectacle", 5), (past["id"], "concert", 6), (future["id"], "concert", 3)], vid, iso)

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
                                                            "photos": len(urls), "avis": len(reviews), "groupe": BAND_NAME,
                                                            "participants": nb_part, "conversations": 3},
            "photos_skipped": 3 - len(urls)}


# ---------- Démo musicien : candidatures, planning, comptabilité ----------
VENUES = [
    {"name": "Le Rockstore Café", "address": "20 rue de Verdun", "styles": ["Rock", "Blues"]},
    {"name": "Jazz'In Comédie", "address": "5 place de la Comédie", "styles": ["Jazz", "Funk"]},
    {"name": "La Guinguette du Lez", "address": "Berges du Lez", "styles": ["Pop", "Chanson française"]},
]
MLOC = {"city": "Montpellier", "postal_code": "34000", "department": "34", "region": "Occitanie", "latitude": 43.6108, "longitude": 3.8767}


async def _fake_venues(db, vid: dict, iso: str) -> list:
    venues = []
    for i, (v, img) in enumerate(zip(VENUES, ("interieur", "scene", "facade"))):
        uid, vid_ = str(uuid.uuid4()), str(uuid.uuid4())
        await db.users.insert_one({"id": uid, "email": f"venue.{uid[:8]}@demo-video.jamconnexion-test.fr", "name": v["name"], "role": "venue",
                                   "password": hash_password(secrets.token_urlsafe(24)), "email_verified": True, "is_test_account": True,
                                   "created_at": iso, **vid})
        await db.venues.insert_one({"id": vid_, "user_id": uid, "name": v["name"], "address": v["address"], "music_styles": v["styles"],
                                    "description": "Bar musical à Montpellier.", "has_stage": True, "has_pa_system": True,
                                    "profile_image": _upload(img, uid, "profile", "profiles"),
                                    "subscription_status": "active", "created_at": iso, "is_test_account": True,
                                    **MLOC, "latitude": MLOC["latitude"] + i * 0.004, "longitude": MLOC["longitude"] - i * 0.005, **vid})
        venues.append({"id": vid_, "user_id": uid, "name": v["name"], "styles": v["styles"]})
    return venues


async def purge_musician_demo(db, email: str) -> dict:
    user = await db.users.find_one({"email": email.strip().lower(), "role": {"$in": ["musician", "melomane"]}}, {"_id": 0, "id": 1})
    if not user:
        return {"ok": False, "detail": "Aucun musicien ou mélomane avec cet email"}
    q = {"video_demo": True, "video_demo_owner": user["id"]}
    slot_ids = [x["id"] async for x in db.planning_slots.find(q, {"_id": 0, "id": 1})]
    for c in ("concerts", "karaoke", "spectacle"):
        await db[c].delete_many({"planning_slot_id": {"$in": slot_ids}})
    deleted = {c: (await db[c].delete_many(q)).deleted_count for c in COLLECTIONS + ("venue_subscriptions",)}
    await db.musicians.update_one({"user_id": user["id"]}, {"$pull": {"concerts": {"video_demo": True}}})
    fake = [u["id"] async for u in db.users.find(q, {"_id": 0, "id": 1})]
    await db.venues.delete_many(q)
    await db.melomanes.delete_many({"user_id": {"$in": fake}})
    await db.users.delete_many(q)
    return {"ok": True, "deleted": deleted}


async def seed_musician_demo(db, email: str) -> dict:
    user = await db.users.find_one({"email": email.strip().lower(), "role": "musician"}, {"_id": 0, "id": 1})
    musician = await db.musicians.find_one({"user_id": user["id"]}, {"_id": 0}) if user else None
    if not musician:
        return {"ok": False, "detail": "Aucun musicien avec cet email"}
    await purge_musician_demo(db, email)
    now = datetime.now(timezone.utc)
    iso = now.isoformat()
    vid = {"video_demo": True, "video_demo_owner": user["id"]}
    solo = next((b for b in musician.get("bands") or [] if b.get("band_type") == "Solo"), None)
    act = (solo or {}).get("name") or musician.get("pseudo") or "Mon projet"
    act_id = (solo or {}).get("id")

    venues = await _fake_venues(db, vid, iso)

    # 3 candidatures : en attente, acceptée, refusée
    slots, apps = [], []
    for (v, days, title, status) in [(venues[0], 18, "Soirée Rock du vendredi", "pending"),
                                     (venues[1], 9, "Jeudi Jazz & Groove", "accepted"),
                                     (venues[2], 25, "Apéro-concert en terrasse", "rejected")]:
        sl = {"id": str(uuid.uuid4()), "venue_id": v["id"], "venue_name": v["name"], "date": _day(now, days), "time": "21:00", "title": title,
              "music_styles": v["styles"], "payment": "250 €", "payment_method": "facture", "num_bands_needed": 1, "application_type": "bands",
              "is_open": status == "pending", "artist_categories": [], "spectacle_genres": [], "created_at": iso, **vid}
        slots.append(sl)
        apps.append({"id": str(uuid.uuid4()), "planning_slot_id": sl["id"], "musician_id": musician["id"], "musician_name": musician.get("pseudo"),
                     "musician_image": musician.get("profile_image"), "band_id": act_id, "band_name": act,
                     "message": "Bonjour, je serais ravi de jouer chez vous, set de 2 h avec mon matériel.", "contact_via_messages_only": True,
                     "status": status, "created_at": (now - timedelta(days=3 - len(apps))).isoformat(), **vid})
    await db.planning_slots.insert_many([dict(x) for x in slots])
    await db.applications.insert_many([dict(x) for x in apps])

    # planning : concerts à venir (dont celui de la candidature acceptée) + 2 passés
    gigs = [(venues[1], 9, "Concert " + act, 250.0, "pending", "Jeudi Jazz & Groove", apps[1]["id"], slots[1]["id"]),
            (venues[0], 30, "Concert " + act, 300.0, "pending", None, None, None),
            (venues[2], -12, "Apéro-concert " + act, 200.0, "paid", None, None, None),
            (venues[0], -26, "Concert " + act, 280.0, "paid", None, None, None)]
    concerts, entries = [], []
    for v, days, title, amount, pay, slot_title, app_id, slot_id in gigs:
        cid = str(uuid.uuid4())
        doc = {"id": cid, "venue_id": v["id"], "venue_name": v["name"], "date": _day(now, days), "start_time": "21:00", "title": title,
               "music_styles": v["styles"], "musician_id": musician["id"], "band_id": act_id, "band_name": act,
               "bands": [{"id": act_id, "name": act, "musician_id": musician["id"], "members_count": 1}], "status": "confirmed",
               "amount": amount, "payment": f"{int(amount)} €", "payment_method": "facture", "payment_mode": "virement",
               "payment_status": "Payé" if pay == "paid" else "pending", "created_at": iso, **vid}
        if app_id:
            doc.update(source="application_accepted", application_id=app_id, planning_slot_id=slot_id)
        concerts.append(doc)
        await db.musicians.update_one({"id": musician["id"]}, {"$push": {"concerts": {
            "id": cid, "event_kind": "concert", "title": title, "date": doc["date"], "start_time": "21:00", "time": "21:00",
            "venue_id": v["id"], "venue_name": v["name"], "city": MLOC["city"], "region": MLOC["region"], "department": MLOC["department"],
            "band_name": act, "band_id": act_id, "status": "confirmed", "amount": amount, "payment": doc["payment"],
            "payment_method": "facture", "payment_mode": "virement", "is_guso": False, "payment_status": doc["payment_status"],
            "source": "venue", "video_demo": True}}})
        entries.append({"musician_id": user["id"], "event_id": cid, "event_type": "concert", "amount": amount, "payment_method": "facture",
                        "payment_status": pay, "is_guso": False, "notes": f"{title} — {v['name']}", "created_at": now, "updated_at": now, **vid})
    await db.concerts.insert_many([dict(c) for c in concerts])
    await db.musician_accounting.insert_many(entries)

    me = {"user_id": user["id"], "role": "musician", "name": musician.get("pseudo"), "avatar": musician.get("profile_image")}
    vu = [{"user_id": u["id"], "role": "venue", "name": u["name"], "avatar": None}
          async for u in db.users.find({**vid, "role": "venue"}, {"_id": 0, "id": 1, "name": 1})]
    by = {u["name"]: u for u in vu}
    await _conversation(db, by[VENUES[1]["name"]], me, [
        (0, f"Bonjour {musician.get('pseudo')} ! Votre candidature pour le Jeudi Jazz & Groove est acceptée 🎉", 2000),
        (1, "Merci beaucoup ! Je suis ravi. À quelle heure puis-je arriver pour la balance ?", 1950),
        (0, "À partir de 19 h. Nous avons la sono, il vous faut juste votre instrument.", 1900),
        (1, "Parfait, je serai là à 19 h. Je vous envoie ma fiche technique ce soir.", 60)], vid, now)
    await _conversation(db, by[VENUES[0]["name"]], me, [
        (1, "Bonjour, j'ai postulé pour la Soirée Rock du vendredi. Vous avez pu écouter mon profil ?", 700),
        (0, "Bonjour ! Oui, très chouette. On boucle la programmation cette semaine, on vous tient au courant.", 30)], vid, now)
    melos = await _fake_melomanes(db, vid, MLOC, iso)
    nb_part = await _participations(db, melos, [(concerts[0]["id"], "concert", 6), (concerts[1]["id"], "concert", 4),
                                                (concerts[2]["id"], "concert", 8), (concerts[3]["id"], "concert", 5)], vid, iso)
    return {"ok": True, "musician": musician.get("pseudo"), "created": {"etablissements": 3, "candidatures": 3, "concerts": 4,
                                                                        "comptabilite": len(entries), "participants": nb_part,
                                                                        "conversations": 2}}


# ---------- Démo mélomane : sorties, participations, Jacks ----------
async def seed_melomane_demo(db, email: str) -> dict:
    user = await db.users.find_one({"email": email.strip().lower(), "role": "melomane"}, {"_id": 0, "id": 1})
    melo = await db.melomanes.find_one({"user_id": user["id"]}, {"_id": 0, "id": 1}) if user else None
    if not melo:
        return {"ok": False, "detail": "Aucun mélomane avec cet email"}
    await purge_musician_demo(db, email)
    now = datetime.now(timezone.utc)
    iso = now.isoformat()
    vid = {"video_demo": True, "video_demo_owner": user["id"]}
    venues = await _fake_venues(db, vid, iso)
    r, j, g = venues

    def ev(v, days, **kw):
        return {"id": str(uuid.uuid4()), "venue_id": v["id"], "venue_name": v["name"], "date": _day(now, days), "organizer_type": "venue",
                "created_at": iso, **kw, **vid}
    events = [
        ("concerts", "concert", ev(r, 3, title="Concert Les Nuits Blanches", start_time="21:30", music_styles=["Rock", "Blues"],
                                   bands=[{"name": "Les Nuits Blanches", "members_count": 4}], status="confirmed", entry_price="5 €"), True),
        ("jams", "jam", ev(j, 6, title="Jam session jazz & funk", start_time="21:00", end_time="00:00", music_styles=["Jazz", "Funk"]), True),
        ("karaoke", "karaoke", ev(g, 10, title="Karaoké des années 80", start_time="21:00", music_styles=["Pop", "Variété"]), True),
        ("spectacle", "spectacle", ev(r, 17, title="Soirée stand-up", start_time="20:30", type="Stand-up",
                                      artist_name="Les Drôles du Sud", price="10 €"), True),
        ("concerts", "concert", ev(g, 24, title="Apéro-concert Duo Sunset", start_time="19:00", music_styles=["Pop", "Folk"],
                                   bands=[{"name": "Duo Sunset", "members_count": 2}], status="confirmed"), False),
        ("jams", "jam", ev(r, -5, title="Bœuf blues du jeudi", start_time="20:30", end_time="23:30", music_styles=["Blues"]), True),
        ("concerts", "concert", ev(j, -13, title="Concert Trio Swing", start_time="21:00", music_styles=["Jazz"],
                                   bands=[{"name": "Trio Swing", "members_count": 3}], status="confirmed"), True),
    ]
    for coll, _k, doc, _p in events:
        await db[coll].insert_one(dict(doc))
    mine = [(d["id"], k) for _c, k, d, joined in events if joined]
    await db.event_participations.insert_many([{
        "id": str(uuid.uuid4()), "event_id": eid, "event_type": kind, "user_id": user["id"], "user_role": "melomane",
        "participant_id": user["id"], "participant_type": "melomane", "active": True, "created_at": iso, **vid} for eid, kind in mine])
    others = await _fake_melomanes(db, vid, MLOC, iso)
    nb = await _participations(db, others, [(d["id"], k, n) for (_c, k, d, _p), n in zip(events, (8, 5, 7, 4, 3, 6, 5))], vid, iso)
    await db.venue_subscriptions.insert_many([{"id": str(uuid.uuid4()), "venue_id": v["id"], "subscriber_id": user["id"],
                                               "subscriber_role": "melomane", "created_at": (now - timedelta(days=20 - i * 6)).isoformat(), **vid}
                                              for i, v in enumerate(venues)])
    return {"ok": True, "melomane": email, "created": {"etablissements": 3, "sorties": len(events), "participations": len(mine),
                                                         "jacks": 3, "participants": nb}}
