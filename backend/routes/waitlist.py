"""Build 324b — liste d'attente : email prévenu automatiquement à l'ouverture des inscriptions de son type de compte."""
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, EmailStr

from middleware.rate_limit import limiter
from routes.reports import get_admin_user
from utils.db import db

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Waitlist"])
LABELS = {"venue": "établissement", "musician": "musicien / artiste", "melomane": "mélomane"}
REGISTER_PATH = {"venue": "/venue-register", "musician": "/musician-register", "melomane": "/auth?role=melomane"}


class WaitlistIn(BaseModel):
    email: EmailStr
    role: Literal["venue", "musician", "melomane"]


@router.post("/waitlist")
@limiter.limit("10/hour")
async def join_waitlist(request: Request, body: WaitlistIn):
    email = body.email.strip().lower()
    await db.waitlist.update_one(
        {"email": email, "role": body.role},
        {"$setOnInsert": {"id": str(uuid.uuid4()), "email": email, "role": body.role,
                          "created_at": datetime.now(timezone.utc).isoformat(), "notified_at": None}},
        upsert=True,
    )
    return {"ok": True}


@router.get("/admin/waitlist")
async def waitlist_stats(_: dict = Depends(get_admin_user)):
    out = {}
    for role in LABELS:
        out[role] = {"total": await db.waitlist.count_documents({"role": role}),
                     "pending": await db.waitlist.count_documents({"role": role, "notified_at": None})}
    return out


@router.get("/admin/waitlist/{role}")
async def waitlist_list(role: Literal["venue", "musician", "melomane"], _: dict = Depends(get_admin_user)):
    rows = await db.waitlist.find({"role": role}, {"_id": 0, "email": 1, "created_at": 1, "notified_at": 1}).sort("created_at", -1).to_list(5000)
    emails = [r["email"] for r in rows]
    registered = {u["email"] for u in await db.users.find({"email": {"$in": emails}}, {"_id": 0, "email": 1}).to_list(5000)}
    for r in rows:
        r["registered"] = r["email"] in registered
    return rows


def _html(role: str, url: str) -> str:
    """Build 324r — gabarit commun (logo, signature)."""
    from utils.venue_welcome import _p, _button, _wrap, ASSETS_BASE
    body = (_p("Bonjour,")
            + _p(f"C'est le grand jour : <strong>les inscriptions {LABELS[role]} sont ouvertes sur Jamconnexion !</strong> 🎶")
            + _p("Vous nous aviez laissé votre email pour être prévenu(e) : créez votre compte dès maintenant.")
            + _button("Créer mon compte", url)
            + _p("À très vite sur scène,<br><strong>L’équipe Jamconnexion</strong>"))
    return _wrap("Les inscriptions sont ouvertes sur Jamconnexion", "Créez votre compte dès maintenant.", body,
                 f"{ASSETS_BASE}/email/logo-jamconnexion.png")


async def notify_opened(role: str) -> int:
    from utils.email import send_email
    url = os.environ["APP_URL"].rstrip("/") + REGISTER_PATH[role]
    sent = 0
    async for w in db.waitlist.find({"role": role, "notified_at": None}, {"_id": 0}):
        res = await db.waitlist.update_one({"id": w["id"], "notified_at": None},
                                           {"$set": {"notified_at": datetime.now(timezone.utc).isoformat()}})
        if not res.modified_count:
            continue
        if w["email"].endswith("@jamconnexion-test.fr"):
            continue  # Build 324f — adresses de test : jamais d'envoi
        if await db.users.find_one({"email": w["email"]}, {"_id": 1}):
            continue  # déjà inscrit
        try:
            await send_email(w["email"], "🎉 Les inscriptions sont ouvertes sur Jam Connexion", _html(role, url))
            sent += 1
        except Exception as e:
            logger.warning(f"[waitlist] {w['email']}: {e}")
    logger.info(f"[waitlist] {role} : {sent} email(s) d'ouverture envoyés")
    return sent
