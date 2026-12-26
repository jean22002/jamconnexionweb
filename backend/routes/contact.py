"""Build 265 — Formulaire de contact : envoie le message à l'adresse de contact Jam Connexion."""
import logging
from datetime import datetime, timezone
from html import escape
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field

from middleware.rate_limit import limiter
from utils.email import send_email, SENDER_EMAIL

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
    venue_name: Optional[str] = Field(default=None, max_length=120)
    venue_id: Optional[str] = Field(default=None, max_length=80)


@router.get("/contact/subjects")
async def contact_subjects():
    return [{"value": k, "label": v} for k, v in SUBJECTS.items()]


@router.get("/contact/venues")
@limiter.limit("60/minute")
async def contact_venue_search(request: Request, q: str = ""):
    import re
    from routes.venues import db
    from utils.visibility import NOT_TEST
    q = " ".join(q.split())[:60]
    if len(q) < 2:
        return []
    query = {"name": {"$regex": re.escape(q), "$options": "i"}, **NOT_TEST()}
    docs = await db.venues.find(query, {"_id": 0, "id": 1, "name": 1, "city": 1}).sort("name", 1).to_list(8)
    return docs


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
<strong>Établissement :</strong> {escape(data.venue_name or 'non précisé')}{' (inscrit sur Jam Connexion, id ' + escape(data.venue_id) + ')' if data.venue_id else ''}<br>
<strong>Envoyé le :</strong> {sent_at}</p>
<hr style="border:none;border-top:1px solid #ddd;">
<p>{body}</p>
<hr style="border:none;border-top:1px solid #ddd;">
<p style="color:#666;font-size:13px;">Répondez directement à cet email pour écrire à {escape(data.name)}.</p>
</div>"""
    ok = await send_email(
        to_email=CONTACT_EMAIL,
        subject=f"[Contact] {label} — {(data.venue_name or data.name)[:60]}",
        html_content=html,
        from_email=f"Jam Connexion <{SENDER_EMAIL}>",
        reply_to=data.email,
    )
    if not ok:
        raise HTTPException(status_code=502, detail="L'envoi a échoué. Réessayez ou écrivez-nous à " + CONTACT_EMAIL)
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
