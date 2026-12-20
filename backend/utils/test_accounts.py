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
            "id": f"band_test_{band['id'][:8]}", "band_id": band["id"], "name": f"{acc['name']} (Solo)", "band_type": "Solo",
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
