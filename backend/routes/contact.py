"""Build 265 — Formulaire de contact : envoie le message à l'adresse de contact Jam Connexion."""
import logging
from datetime import datetime, timezone
from html import escape
from typing import Optional

import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field

from middleware.rate_limit import limiter
from utils.email import send_email, SENDER_EMAIL
from utils.db import db
from utils.auth import get_current_user
from utils.visibility import NOT_TEST
from routes.reports import get_admin_user

logger = logging.getLogger(__name__)
router = APIRouter()

CONTACT_EMAIL = "contactjamconnexion@gmail.com"
SUBJECTS = {
    "technique": "Problème technique",
    "compte": "Mon compte / connexion",
    "abonnement": "Abonnement / paiement",
    "signalement": "Signalement d'un contenu ou d'un utilisateur",
    "partenariat": "Partenariat / presse",
    "autre": "Autre",
}


class ContactMessage(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    subject: str
    message: str = Field(min_length=10, max_length=5000)
    role: Optional[str] = Field(default=None, max_length=30)
    profile_name: Optional[str] = Field(default=None, max_length=120)
    profile_id: Optional[str] = Field(default=None, max_length=80)
    profile_type: Optional[str] = Field(default=None, max_length=20)


@router.get("/contact/subjects")
async def contact_subjects():
    return [{"value": k, "label": v} for k, v in SUBJECTS.items()]


PROFILE_SOURCES = (("venue", "venues", "name", "Établissement"), ("musician", "musicians", "pseudo", "Musicien"), ("melomane", "melomanes", "pseudo", "Mélomane"))
TYPE_LABELS = {t: label for t, _, _, label in PROFILE_SOURCES}


@router.get("/contact/profiles")
@limiter.limit("60/minute")
async def contact_profile_search(request: Request, q: str = ""):
    q = " ".join(q.split())[:60]
    if len(q) < 2:
        return []
    out = []
    for ptype, coll, field, label in PROFILE_SOURCES:
        query = {field: {"$regex": re.escape(q), "$options": "i"}, **NOT_TEST()}
        async for d in db[coll].find(query, {"_id": 0, "id": 1, field: 1, "city": 1}).limit(5):
            out.append({"id": d["id"], "name": d.get(field), "city": d.get("city"), "type": ptype, "type_label": label})
    return sorted(out, key=lambda x: (x["name"] or "").lower())[:10]


@router.get("/contact/my-profile")
async def contact_my_profile(user: dict = Depends(get_current_user)):
    for ptype, coll, field, label in PROFILE_SOURCES:
        if user.get("role") == ptype:
            d = await db[coll].find_one({"user_id": user["id"]}, {"_id": 0, "id": 1, field: 1})
            if d:
                return {"id": d["id"], "name": d.get(field), "type": ptype, "type_label": label}
    return {}


@router.post("/contact")
@limiter.limit("5/hour")
async def send_contact_message(request: Request, data: ContactMessage):
    if data.subject not in SUBJECTS:
        raise HTTPException(status_code=400, detail="Sujet invalide")
    label = SUBJECTS[data.subject]
    sent_at = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    body = escape(data.message).replace("\n", "<br>")
    html = f"""<div style="font-family:Arial,sans-serif;font-size:15px;color:#111;">
<h2 style="color:#d946ef;margin:0 0 12px;">Nouveau message — {escape(label)}</h2>
<p><strong>Nom :</strong> {escape(data.name)}<br>
<strong>Email :</strong> {escape(data.email)}<br>
<strong>Profil :</strong> {escape(data.role or 'non précisé')}<br>
<strong>Profil Jam Connexion :</strong> {escape(data.profile_name or 'non précisé')}{' (' + escape(TYPE_LABELS.get(data.profile_type, 'inscrit')) + ' inscrit, id ' + escape(data.profile_id) + ')' if data.profile_id else ''}<br>
<strong>Envoyé le :</strong> {sent_at}</p>
<hr style="border:none;border-top:1px solid #ddd;">
<p>{body}</p>
<hr style="border:none;border-top:1px solid #ddd;">
<p style="color:#666;font-size:13px;">Répondez directement à cet email pour écrire à {escape(data.name)}.</p>
</div>"""
    msg_id = str(uuid.uuid4())
    await db.contact_messages.insert_one({
        "id": msg_id, "name": data.name, "email": data.email, "subject": data.subject, "subject_label": label,
        "message": data.message, "role": data.role, "profile_name": data.profile_name, "profile_id": data.profile_id,
        "profile_type": data.profile_type if data.profile_id else None,
        "status": "pending", "created_at": datetime.now(timezone.utc).isoformat(), "treated_at": None,
    })
    ok = await send_email(
        to_email=CONTACT_EMAIL,
        subject=f"[Contact] {label} — {(data.profile_name or data.name)[:60]}",
        html_content=html,
        from_email=f"Jam Connexion <{SENDER_EMAIL}>",
        reply_to=data.email,
    )
    if not ok:
        logger.warning("Contact email to admin failed; message %s kept in admin list", msg_id)
    # Accusé de réception (sans recopier le message : évite tout relais de spam vers une adresse tierce)
    ack_html = f"""<div style="font-family:Arial,sans-serif;font-size:15px;color:#111;line-height:1.6;">
<img src="https://jamconnexion.com/email/logo-jamconnexion.png" width="80" height="80" alt="Jam Connexion" style="display:block;margin:0 0 12px;border-radius:50%;border:0;">
<h2 style="color:#d946ef;margin:0 0 12px;">Jam Connexion</h2>
<p>Bonjour {escape(data.name)},</p>
<p>Nous avons bien reçu votre message « <strong>{escape(label)}</strong> » le {sent_at}.</p>
<p>Notre équipe vous répondra dès que possible à cette adresse email.</p>
<p style="color:#666;font-size:13px;">Vous n'êtes pas à l'origine de ce message ? Ignorez simplement cet email.</p>
<p>À bientôt sur Jam Connexion 🎸</p>
</div>"""
    if not await send_email(
        to_email=data.email,
        subject="✅ Nous avons bien reçu votre message - Jam Connexion",
        html_content=ack_html,
        from_email=f"Jam Connexion <{SENDER_EMAIL}>",
        reply_to=CONTACT_EMAIL,
    ):
        logger.warning("Contact acknowledgement email failed")
    return {"message": "Votre message a bien été envoyé. Nous vous répondrons par email."}


class ContactStatus(BaseModel):
    status: str


@router.get("/admin/contact-messages")
async def admin_contact_messages(status: str = "all", admin: dict = Depends(get_admin_user)):
    query = {} if status == "all" else {"status": status}
    items = await db.contact_messages.find(query, {"_id": 0}).sort("created_at", -1).to_list(500)
    counts = {s: await db.contact_messages.count_documents({"status": s}) for s in ("pending", "treated")}
    return {"items": items, "counts": counts}


@router.get("/admin/contact-messages/count")
async def admin_contact_pending_count(admin: dict = Depends(get_admin_user)):
    return {"pending": await db.contact_messages.count_documents({"status": "pending"})}


@router.patch("/admin/contact-messages/{msg_id}")
async def admin_update_contact_message(msg_id: str, data: ContactStatus, admin: dict = Depends(get_admin_user)):
    if data.status not in ("pending", "treated"):
        raise HTTPException(status_code=400, detail="Statut invalide")
    treated_at = datetime.now(timezone.utc).isoformat() if data.status == "treated" else None
    res = await db.contact_messages.update_one({"id": msg_id}, {"$set": {"status": data.status, "treated_at": treated_at}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="Message introuvable")
    return {"id": msg_id, "status": data.status, "treated_at": treated_at}
