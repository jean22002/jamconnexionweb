"""Build 324 — ouverture / fermeture des inscriptions par type de profil (interrupteurs admin)."""
from datetime import datetime, timezone

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from routes.reports import get_admin_user
from utils.db import db

router = APIRouter(tags=["Signup gate"])
ROLES = ("venue", "musician", "melomane")
CLOSED_MESSAGE = ("Jam Connexion ouvre ses portes dans quelques semaines ! Soyez patient, "
                  "suivez-nous sur les réseaux sociaux pour être au courant de la sortie officielle.")


async def signup_status() -> dict:
    doc = await db.app_settings.find_one({"id": "signup"}, {"_id": 0}) or {}
    return {r: doc.get(r, True) is not False for r in ROLES}


async def ensure_signup_open(role: str) -> None:
    if not (await signup_status()).get(role, True):
        raise HTTPException(status_code=403, detail={"code": "signup_closed", "message": CLOSED_MESSAGE})


class SignupSettings(BaseModel):
    venue: bool
    musician: bool
    melomane: bool


@router.get("/signup-status")
async def get_signup_status():
    return {"open": await signup_status(), "message": CLOSED_MESSAGE}


@router.get("/admin/signup-settings")
async def get_settings(_: dict = Depends(get_admin_user)):
    return {"open": await signup_status()}


@router.put("/admin/signup-settings")
async def put_settings(body: SignupSettings, admin: dict = Depends(get_admin_user)):
    before = await signup_status()
    await db.app_settings.update_one(
        {"id": "signup"},
        {"$set": {**body.model_dump(), "updated_at": datetime.now(timezone.utc).isoformat(), "updated_by": admin["id"]}},
        upsert=True,
    )
    from routes.waitlist import notify_opened  # Build 324b — prévenir la liste d'attente à l'ouverture
    for role, is_open in body.model_dump().items():
        if is_open and not before[role]:
            asyncio.create_task(notify_opened(role))
    return {"open": body.model_dump()}


class ExcludedEmails(BaseModel):
    emails: list[str]


@router.get("/admin/venue-counter")
async def venue_counter(_: dict = Depends(get_admin_user)):
    """Build 324c — compteur des 200 premiers établissements."""
    from utils.venue_offer import counter_settings, counted_venues_query
    q = await counted_venues_query(db)
    venues = await db.users.find(q, {"_id": 0, "email": 1, "name": 1, "created_at": 1}).sort("created_at", 1).to_list(250)
    return {**await counter_settings(db), "count": len(venues), "venues": venues}


@router.post("/admin/venue-counter/reset")
async def reset_venue_counter(admin: dict = Depends(get_admin_user)):
    now = datetime.now(timezone.utc).isoformat()
    await db.app_settings.update_one({"id": "venue_counter"}, {"$set": {"reset_at": now, "reset_by": admin["id"]}}, upsert=True)
    return await venue_counter(admin)


@router.put("/admin/venue-counter/excluded")
async def set_excluded(body: ExcludedEmails, admin: dict = Depends(get_admin_user)):
    emails = sorted({e.strip().lower() for e in body.emails if "@" in e})
    await db.app_settings.update_one({"id": "venue_counter"}, {"$set": {"excluded_emails": emails}}, upsert=True)
    return await venue_counter(admin)


class EarlyOffer(BaseModel):
    active: bool


@router.put("/admin/venue-counter/early-offer")
async def set_early_offer(body: EarlyOffer, admin: dict = Depends(get_admin_user)):
    """Build 324d — offre de lancement 6 mois (activée) ou 3 mois (coupée) pour les NOUVEAUX établissements."""
    await db.app_settings.update_one({"id": "venue_counter"}, {"$set": {"early_offer_active": body.active, "early_offer_updated_by": admin["id"],
                                                                       "early_offer_updated_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
    return await venue_counter(admin)


@router.get("/admin/emails")
async def export_emails(_: dict = Depends(get_admin_user)):
    """Build 324p — emails par type de compte (hors comptes de test et emails exclus)."""
    from utils.venue_offer import counter_settings
    excluded = set((await counter_settings(db)).get("excluded_emails") or [])
    out = {"venue": [], "musician": [], "melomane": []}
    cursor = db.users.find({"role": {"$in": list(out)}, "is_test_account": {"$ne": True}}, {"_id": 0, "email": 1, "role": 1})
    async for u in cursor:
        email = (u.get("email") or "").strip().lower()
        if email and email not in excluded and not email.endswith("@jamconnexion-test.fr"):
            out[u["role"]].append(email)
    return {k: sorted(set(v)) for k, v in out.items()}
