"""Build 324q — envoi groupé depuis l'admin (établissements / musiciens / mélomanes) avec désinscription."""
import asyncio
import hashlib
import hmac
import html
import logging
import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from routes.reports import get_admin_user
from utils.db import db
from utils.email import send_email

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Broadcast"])
ROLES = ("venue", "musician", "melomane", "waitlist")
TEST_EMAIL = "jamconnexion11@gmail.com"


class Broadcast(BaseModel):
    subject: str = Field(min_length=3, max_length=150)
    body: str = Field(min_length=10, max_length=20000)
    roles: list[str] = Field(min_length=1)


def _token(user_id: str) -> str:
    return hmac.new(os.environ["JWT_SECRET"].encode(), f"broadcast:{user_id}".encode(), hashlib.sha256).hexdigest()[:32]


def _html(subject: str, body: str, unsub_url: str | None) -> str:
    """Build 324r — même gabarit que les autres emails (logo, signature, pied de page)."""
    from utils.venue_welcome import _p, _wrap, ASSETS_BASE, MUTED
    paras = "".join(_p(html.escape(p.strip()).replace(chr(10), "<br>")) for p in body.strip().split("\n\n") if p.strip())
    unsub = (f'<a href="{unsub_url}" style="color:{MUTED};">Ne plus recevoir ces messages</a>' if unsub_url
             else "[Lien « Ne plus recevoir ces messages » — présent dans les vrais envois]")
    content = (paras + _p("À très bientôt,<br><strong>L’équipe Jamconnexion</strong>")
               + f'<p style="margin:24px 0 0;font-size:12px;line-height:1.6;color:{MUTED};">Vous recevez ce message car vous êtes inscrit(e) sur Jamconnexion ou sur sa liste d’attente. {unsub}</p>')
    return _wrap(html.escape(subject), html.escape(subject), content, f"{ASSETS_BASE}/email/logo-jamconnexion.png")


async def _recipients(roles: list[str]) -> list[dict]:
    from utils.venue_offer import counter_settings
    excluded = set((await counter_settings(db)).get("excluded_emails") or [])
    seen, out = set(), []

    def add(doc_id, email, kind):
        email = (email or "").strip().lower()
        if email and email not in excluded and email not in seen and not email.endswith("@jamconnexion-test.fr"):
            seen.add(email)
            out.append({"id": doc_id, "email": email, "k": kind})

    user_roles = [r for r in roles if r != "waitlist"]
    if user_roles:
        async for u in db.users.find({"role": {"$in": user_roles}, "is_test_account": {"$ne": True}, "broadcast_opt_out": {"$ne": True}},
                                     {"_id": 0, "id": 1, "email": 1}):
            add(u["id"], u.get("email"), "u")
    if "waitlist" in roles:
        registered = {e async for e in (d["email"] async for d in db.users.find({}, {"_id": 0, "email": 1}) if d.get("email"))}
        optout = {e async for e in (d["email"] async for d in db.users.find({"broadcast_opt_out": True}, {"_id": 0, "email": 1}))}
        async for w in db.waitlist.find({"broadcast_opt_out": {"$ne": True}}, {"_id": 0, "id": 1, "email": 1}):
            if w["email"] not in registered and w["email"] not in optout:
                add(w["id"], w["email"], "w")
    return out


def _check_roles(roles: list[str]) -> list[str]:
    roles = [r for r in roles if r in ROLES]
    if not roles:
        raise HTTPException(status_code=422, detail="Choisissez au moins un type de compte")
    return roles


@router.post("/admin/broadcast/preview")
async def preview(body: Broadcast, _: dict = Depends(get_admin_user)):
    return {"recipients": len(await _recipients(_check_roles(body.roles)))}


@router.post("/admin/broadcast/test")
async def send_test(body: Broadcast, _: dict = Depends(get_admin_user)):
    ok = await send_email(TEST_EMAIL, f"[TEST] {body.subject}", _html(body.subject, body.body, None))
    return {"ok": bool(ok), "to": TEST_EMAIL}


async def _run(bid: str, subject: str, body: str, recipients: list[dict]):
    api = os.environ["APP_URL"].rstrip("/")
    sent = failed = 0
    for r in recipients:
        url = f"{api}/api/email/broadcast-optout?u={r['id']}&k={r['k']}&t={_token(r['id'])}"
        try:
            ok = await send_email(r["email"], subject, _html(subject, body, url))
            sent, failed = (sent + 1, failed) if ok else (sent, failed + 1)
        except Exception as e:  # noqa: BLE001
            failed += 1
            logger.warning(f"[broadcast] {r['email']}: {e}")
        if (sent + failed) % 20 == 0:
            await db.broadcasts.update_one({"id": bid}, {"$set": {"sent": sent, "failed": failed}})
        await asyncio.sleep(0.6)
    await db.broadcasts.update_one({"id": bid}, {"$set": {"sent": sent, "failed": failed, "status": "done",
                                                          "finished_at": datetime.now(timezone.utc).isoformat()}})
    logger.info(f"[broadcast] {bid} terminé : {sent} envoyés, {failed} échecs")


@router.post("/admin/broadcast")
async def send_broadcast(body: Broadcast, admin: dict = Depends(get_admin_user)):
    roles = _check_roles(body.roles)
    from datetime import timedelta
    recent = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    if await db.broadcasts.find_one({"status": "sending", "created_at": {"$gt": recent}}, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Un envoi est déjà en cours, attendez la fin")
    recipients = await _recipients(roles)
    if not recipients:
        raise HTTPException(status_code=422, detail="Aucun destinataire pour ces types de compte")
    bid = str(uuid.uuid4())
    await db.broadcasts.insert_one({
        "id": bid, "subject": body.subject, "roles": roles, "total": len(recipients), "sent": 0, "failed": 0,
        "status": "sending", "created_at": datetime.now(timezone.utc).isoformat(), "by": admin.get("email"),
    })
    asyncio.create_task(_run(bid, body.subject, body.body, recipients))
    return {"id": bid, "total": len(recipients)}


@router.get("/admin/broadcasts")
async def history(_: dict = Depends(get_admin_user)):
    items = await db.broadcasts.find({}, {"_id": 0}).sort("created_at", -1).limit(20).to_list(20)
    optouts = await db.users.count_documents({"broadcast_opt_out": True}) + await db.waitlist.count_documents({"broadcast_opt_out": True})
    return {"items": items, "opt_outs": optouts}


@router.get("/email/broadcast-optout")
async def broadcast_optout(u: str, t: str, k: str = "u"):
    if not hmac.compare_digest(t, _token(u)):
        raise HTTPException(status_code=400, detail="Lien invalide")
    coll = db.waitlist if k == "w" else db.users
    await coll.update_one({"id": u}, {"$set": {"broadcast_opt_out": True}})
    return HTMLResponse("<p style='font-family:sans-serif;padding:40px'>C'est noté : vous ne recevrez plus les messages d'information de Jam Connexion.</p>")
