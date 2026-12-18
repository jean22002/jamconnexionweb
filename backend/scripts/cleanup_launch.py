"""Nettoyage avant lancement (Build 318). Par défaut : simulation, rien n'est supprimé.
Usage : python scripts/cleanup_launch.py --keep-email a@b.c --keep-email ... [--execute --confirm SUPPRIMER]
"""
import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone

from dotenv import dotenv_values
from pymongo import MongoClient

ENV = {**dotenv_values(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")), **os.environ}
KEEP_ALL = {"blog_articles", "badges", "moderation_settings", "payment_transactions", "audit_logs", "cron_runs",
            "apple_notifications", "apple_line_items", "apple_reports", "apple_runs", "settings", "checkout_locks"}
EVENT_COLLS = ["concerts", "jams", "karaoke", "karaokes", "spectacle", "spectacles", "planning_slots", "broadcast_notifications"]


def connect():
    url = "".join((ENV.get("MONGO_URL_OVERRIDE") or ENV["MONGO_URL"]).split()).rstrip(".")
    return MongoClient(url)[ENV["DB_NAME"]]


def plan(db, keep_emails):
    users = list(db.users.find({}, {"_id": 0, "id": 1, "email": 1, "role": 1}))
    keep_u = {u["id"] for u in users if u.get("role") == "admin" or (u.get("email") or "").lower() in keep_emails}
    found = {(u.get("email") or "").lower() for u in users if u["id"] in keep_u}
    mus = {m["id"] for m in db.musicians.find({"user_id": {"$in": list(keep_u)}}, {"id": 1})}
    ven = {v["id"] for v in db.venues.find({"user_id": {"$in": list(keep_u)}}, {"id": 1})}
    bands = {b["id"] for b in db.bands.find({"$or": [{"leader_id": {"$in": list(mus)}}, {"admin_id": {"$in": list(mus | keep_u)}}]}, {"id": 1})}
    events = set()
    for c in EVENT_COLLS:
        events |= {e["id"] for e in db[c].find({"venue_id": {"$in": list(ven)}}, {"id": 1}) if e.get("id")}
    plateaus = {p["id"] for p in db.plateaus.find({"admin_user_id": {"$in": list(keep_u)}}, {"id": 1})}
    convs = set()
    for cv in db.conversations.find({}, {"id": 1, "participants": 1}):
        ids = {p.get("user_id") for p in cv.get("participants") or []}
        if ids and ids <= keep_u:
            convs.add(cv["id"])
    K, M, V, B, E = list(keep_u), list(mus), list(ven), list(bands), list(events)
    q = {
        "users": {"id": {"$nin": K}},
        "musicians": {"user_id": {"$nin": K}},
        "venues": {"user_id": {"$nin": K}},
        "melomanes": {"user_id": {"$nin": K}},
        "bands": {"id": {"$nin": B}},
        "band_invite_codes": {"band_id": {"$nin": B}},
        "band_join_requests": {"$or": [{"musician_user_id": {"$nin": K}}, {"band_id": {"$nin": B}}]},
        "applications": {"$or": [{"musician_id": {"$nin": M}}, {"planning_slot_id": {"$nin": E}}]},
        "event_participations": {"$or": [{"musician_user_id": {"$nin": K + [None]}}, {"musician_id": {"$exists": False}, "user_id": {"$nin": K}}, {"event_id": {"$nin": E}}]},
        "venue_subscriptions": {"$or": [{"venue_id": {"$nin": V}}, {"subscriber_id": {"$nin": K}}]},
        "friends": {"$or": [{"user1_id": {"$nin": K}}, {"user2_id": {"$nin": K}}]},
        "blocked_users": {"$or": [{"blocker_id": {"$nin": K}}, {"blocked_id": {"$nin": K}}]},
        "conversations": {"id": {"$nin": list(convs)}},
        "messages": {"conversation_id": {"$nin": list(convs)}},
        "plateaus": {"id": {"$nin": list(plateaus)}},
        "gear_ads": {"author.user_id": {"$nin": K}},
        "reports": {"$or": [{"reporter_user_id": {"$nin": K}}, {"reported_user_id": {"$nin": K}}]},
        "musicians_history": {"document_id": {"$nin": M}},
        "user_badges": {"user_id": {"$nin": K}},
        "stage_alert_sent": {"$or": [{"user_id": {"$nin": K}}, {"planning_slot_id": {"$nin": E}}]},
    }
    for c in EVENT_COLLS:
        q[c] = {"venue_id": {"$nin": V}}
    for c in ("notifications", "push_subscriptions", "push_devices", "firebase_devices", "password_reset_tokens",
              "trial_history", "external_store_tokens"):
        q[c] = {"user_id": {"$nin": K}}
    # Validé le 18/12 : groupes, plateaux, annonces, notifications, badges obtenus et historiques supprimés en totalité
    for c in ("bands", "band_invite_codes", "band_join_requests", "plateaus", "gear_ads", "notifications", "user_badges", "musicians_history"):
        q[c] = {}
    return {"keep_users": keep_u, "found_emails": found, "musicians": mus, "venues": ven, "bands": bands, "events": events,
            "queries": q}


def embedded_cleanup(db, p, execute):
    """Sur les profils conservés : concerts, membres et compteurs liés aux comptes supprimés."""
    out = []
    for m in db.musicians.find({"id": {"$in": list(p["musicians"])}}, {"_id": 0, "id": 1, "concerts": 1, "upcoming_concerts": 1, "bands": 1, "band": 1}):
        out.append(("musicians.concerts/groupes vidés", m["id"], len(m.get("concerts") or []) + len(m.get("bands") or []) + len(m.get("upcoming_concerts") or [])))
        if execute:
            db.musicians.update_one({"id": m["id"]}, {"$set": {"concerts": [], "upcoming_concerts": [], "bands": [], "band": None, "has_band": False}})
    return out
    for b in db.bands.find({"id": {"$in": list(p["bands"])}}, {"_id": 0, "id": 1, "members": 1}):
        mem = b.get("members") or []
        keep = [x for x in mem if x.get("id") in p["musicians"]]
        out.append(("bands.members", b["id"], len(mem) - len(keep)))
        if execute and len(keep) != len(mem):
            db.bands.update_one({"id": b["id"]}, {"$set": {"members": keep, "members_count": len(keep)}})
    for pl in db.plateaus.find({"admin_user_id": {"$in": list(p["keep_users"])}}, {"_id": 0, "id": 1, "members": 1}):
        mem = pl.get("members") or []
        keep = [x for x in mem if x.get("user_id") in p["keep_users"]]
        out.append(("plateaus.members", pl["id"], len(mem) - len(keep)))
        if execute and len(keep) != len(mem):
            db.plateaus.update_one({"id": pl["id"]}, {"$set": {"members": keep}})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep-email", action="append", default=[])
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--confirm", default="")
    a = ap.parse_args()
    execute = a.execute and a.confirm == "SUPPRIMER"
    db = connect()
    p = plan(db, {e.lower() for e in a.keep_email})
    report = {"mode": "SUPPRESSION" if execute else "SIMULATION", "at": datetime.now(timezone.utc).isoformat(),
              "keep_users": len(p["keep_users"]), "emails_introuvables": sorted({e.lower() for e in a.keep_email} - p["found_emails"]),
              "collections": {}}
    for c in sorted(db.list_collection_names()):
        total = db[c].count_documents({})
        if c in KEEP_ALL or c not in p["queries"]:
            report["collections"][c] = {"total": total, "supprimer": 0, "garder": total, "regle": "conservée" if c in KEEP_ALL else "non liée (à vérifier)"}
            continue
        n = db[c].count_documents(p["queries"][c])
        report["collections"][c] = {"total": total, "supprimer": n, "garder": total - n}
        if execute and n:
            db[c].delete_many(p["queries"][c])
    report["profils_conserves"] = embedded_cleanup(db, p, execute)
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    sys.exit(main())
