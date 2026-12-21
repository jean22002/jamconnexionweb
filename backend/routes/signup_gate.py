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
