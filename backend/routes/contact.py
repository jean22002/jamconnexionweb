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


@router.get("/contact/subjects")
async def contact_subjects():
    return [{"value": k, "label": v} for k, v in SUBJECTS.items()]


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
<strong>Envoyé le :</strong> {sent_at}</p>
<hr style="border:none;border-top:1px solid #ddd;">
<p>{body}</p>
<hr style="border:none;border-top:1px solid #ddd;">
<p style="color:#666;font-size:13px;">Répondez directement à cet email pour écrire à {escape(data.name)}.</p>
</div>"""
    ok = await send_email(
        to_email=CONTACT_EMAIL,
        subject=f"[Contact] {label} — {data.name[:60]}",
        html_content=html,
        from_email=f"Jam Connexion <{SENDER_EMAIL}>",
        reply_to=data.email,
    )
    if not ok:
        raise HTTPException(status_code=502, detail="L'envoi a échoué. Réessayez ou écrivez-nous à " + CONTACT_EMAIL)
    return {"message": "Votre message a bien été envoyé. Nous vous répondrons par email."}
