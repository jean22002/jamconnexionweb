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
ROLES = ("venue", "musician", "melomane")
TEST_EMAIL = "jamconnexion11@gmail.com"


class Broadcast(BaseModel):
    subject: str = Field(min_length=3, max_length=150)
    body: str = Field(min_length=10, max_length=20000)
    roles: list[str] = Field(min_length=1)


def _token(user_id: str) -> str:
    return hmac.new(os.environ["JWT_SECRET"].encode(), f"broadcast:{user_id}".encode(), hashlib.sha256).hexdigest()[:32]


def _html(body: str, unsub_url: str | None) -> str:
    paras = "".join(
        f"<p style='margin:0 0 14px;line-height:1.6'>{html.escape(p).replace(chr(10), '<br/>')}</p>"
        for p in body.strip().split("\n\n") if p.strip()
    )
    foot = (f"<a href='{unsub_url}' style='color:#888'>Ne plus recevoir ces messages</a>" if unsub_url
            else "<span style='color:#888'>[Lien de désinscription — affiché dans les vrais envois]</span>")
    return (
        "<div style='font-family:Arial,sans-serif;max-width:600px;margin:0 auto;color:#222'>"
        "<h2 style='color:#a21caf;margin:0 0 18px'>🎶 Jam Connexion</h2>"
        f"{paras}"
        "<hr style='border:none;border-top:1px solid #eee;margin:24px 0'/>"
        f"<p style='font-size:12px'>Vous recevez ce message car vous êtes inscrit(e) sur Jam Connexion. {foot}</p></div>"
    )


async def _recipients(roles: list[str]) -> list[dict]:
    from utils.venue_offer import counter_settings
    excluded = set((await counter_settings(db)).get("excluded_emails") or [])
    seen, out = set(), []
    cursor = db.users.find(
        {"role": {"$in": roles}, "is_test_account": {"$ne": True}, "broadcast_opt_out": {"$ne": True}},
        {"_id": 0, "id": 1, "email": 1},
    )
    async for u in cursor:
        email = (u.get("email") or "").strip().lower()
        if email and email not in excluded and email not in seen and not email.endswith("@jamconnexion-test.fr"):
            seen.add(email)
            out.append({"id": u["id"], "email": email})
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
    ok = await send_email(TEST_EMAIL, f"[TEST] {body.subject}", _html(body.body, None))
    return {"ok": bool(ok), "to": TEST_EMAIL}


async def _run(bid: str, subject: str, body: str, recipients: list[dict]):
    api = os.environ["APP_URL"].rstrip("/")
    sent = failed = 0
    for r in recipients:
        url = f"{api}/api/email/broadcast-optout?u={r['id']}&t={_token(r['id'])}"
        try:
            ok = await send_email(r["email"], subject, _html(body, url))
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
    optouts = await db.users.count_documents({"broadcast_opt_out": True})
    return {"items": items, "opt_outs": optouts}


@router.get("/email/broadcast-optout")
async def broadcast_optout(u: str, t: str):
    if not hmac.compare_digest(t, _token(u)):
        raise HTTPException(status_code=400, detail="Lien invalide")
    await db.users.update_one({"id": u}, {"$set": {"broadcast_opt_out": True}})
    return HTMLResponse("<p style='font-family:sans-serif;padding:40px'>C'est noté : vous ne recevrez plus les messages d'information de Jam Connexion.</p>")
