"""Avant lancement : supprime tous les profils réels (hors admin et comptes de test). Liste d'attente, paiements et journaux conservés."""
from utils.test_accounts import DOMAIN

PROFILES = {"venue": "venues", "musician": "musicians", "melomane": "melomanes"}
# Collections jamais touchées (liste d'attente, messages de contact, paiements, historique d'essai, journaux, emails envoyés)
# Champs à cibler par collection : (champ, ensemble d'ids)
LINKS = {
    "jams": [("venue_id", "venue")], "concerts": [("venue_id", "venue")], "karaoke": [("venue_id", "venue")],
    "spectacle": [("venue_id", "venue")], "planning_slots": [("venue_id", "venue")], "organizer_events": [("venue_id", "venue")],
    "applications": [("musician_id", "musician"), ("band_id", "band"), ("venue_id", "venue")],
    "reviews": [("venue_id", "venue"), ("musician_id", "musician"), ("user_id", "user")],
    "venue_subscriptions": [("venue_id", "venue"), ("subscriber_id", "user"), ("subscriber_id", "profile")],
    "event_participations": [("user_id", "user"), ("participant_id", "user"), ("participant_id", "profile"), ("venue_id", "venue")],
    "notifications": [("user_id", "user"), ("recipient_id", "user"), ("sender_id", "user")],
    "messages": [("sender_id", "user"), ("recipient_id", "user")],
    "conversations": [("participants", "user")],
    "friends": [("from_user_id", "user"), ("to_user_id", "user")],
    "friend_requests": [("from_user_id", "user"), ("to_user_id", "user")],
    "bands": [("admin_id", "user"), ("leader_id", "musician")],
    "band_invite_codes": [("band_id", "band")], "band_availability": [("admin_musician_id", "musician"), ("band_id", "band")],
    "band_events": [("band_id", "band")], "archived_bands": [("admin_id", "user")],
    "plateaus": [("admin_user_id", "user")],
    "musician_accounting": [("musician_id", "user"), ("musician_id", "musician")],
    "guso_profiles": [("user_id", "user")], "guso_requests": [("user_id", "user")], "guso_dossiers": [("user_id", "user")],
    "tech_sheets": [("user_id", "user")], "tech_sheet_requests": [("venue_id", "venue")],
    "user_badges": [("user_id", "user")], "password_reset_tokens": [("user_id", "user")],
    "concert_email_reminders": [("user_id", "user")], "performance_proposals": [("venue_id", "venue"), ("musician_id", "musician")],
    "venue_broadcasts": [("sender_id", "user")],
}


def _is_kept(u: dict) -> bool:
    return u.get("role") == "admin" or u.get("is_test_account") is True or (u.get("email") or "").lower().endswith("@" + DOMAIN)


async def _targets(db) -> dict:
    users = [u async for u in db.users.find({}, {"_id": 0, "id": 1, "email": 1, "name": 1, "role": 1, "created_at": 1,
                                                  "is_test_account": 1, "subscription_status": 1, "has_active_subscription": 1})]
    gone = [u for u in users if not _is_kept(u)]
    uid = {u["id"] for u in gone}
    kept_uid = {u["id"] for u in users if _is_kept(u)}
    ids = {"user": uid, "venue": set(), "musician": set(), "melomane": set()}
    orphans = 0
    for role, coll in PROFILES.items():
        async for p in db[coll].find({}, {"_id": 0, "id": 1, "user_id": 1, "is_test_account": 1}):
            if p.get("user_id") in uid or (p.get("user_id") not in kept_uid and not p.get("is_test_account")):
                ids[role].add(p["id"])
                orphans += p.get("user_id") not in uid
    ids["profile"] = ids["venue"] | ids["musician"] | ids["melomane"]
    ids["band"] = {b["id"] async for b in db.bands.find(
        {"$or": [{"admin_id": {"$in": list(uid)}}, {"leader_id": {"$in": list(ids["musician"])}}]}, {"_id": 0, "id": 1}) if b.get("id")}
    return {"users": gone, "ids": ids, "orphans": orphans}


async def preview(db) -> dict:
    t = await _targets(db)
    counts = {r: sum(1 for u in t["users"] if u.get("role") == r) for r in ("venue", "musician", "melomane")}
    paying = [u for u in t["users"] if u.get("has_active_subscription") or u.get("subscription_status") == "active"]
    return {"total": len(t["users"]), "counts": counts, "orphan_profiles": t["orphans"], "bands": len(t["ids"]["band"]),
            "paying": len(paying),
            "users": [{k: u.get(k) for k in ("email", "name", "role", "created_at")} for u in sorted(t["users"], key=lambda x: x.get("created_at") or "")]}


async def purge(db) -> dict:
    t = await _targets(db)
    ids = {k: list(v) for k, v in t["ids"].items()}
    deleted = {}
    for coll, links in LINKS.items():
        q = [{f: {"$in": ids[kind]}} for f, kind in links if ids[kind]]
        if q:
            r = await db[coll].delete_many({"$or": q})
            if r.deleted_count:
                deleted[coll] = r.deleted_count
    for role, coll in PROFILES.items():
        if ids[role]:
            deleted[coll] = (await db[coll].delete_many({"id": {"$in": ids[role]}})).deleted_count
    if ids["band"]:
        await db.musicians.update_many({}, {"$pull": {"bands": {"$or": [{"id": {"$in": ids["band"]}}, {"band_id": {"$in": ids["band"]}}]}}})
    deleted["users"] = (await db.users.delete_many({"id": {"$in": ids["user"]}})).deleted_count if ids["user"] else 0
    return {"deleted": deleted}
