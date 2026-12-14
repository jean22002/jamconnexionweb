"""
Emergent-managed Push Notifications (SuprSend relay)

Backend does NOT store device tokens — SuprSend does.
Backend does NOT talk to Firebase directly — Emergent relays.

Env var: EMERGENT_PUSH_KEY (placeholder in dev, real key auto-injected at prod deploy).
"""
import os
import re
import hashlib
import logging
from datetime import datetime, timezone
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from utils import get_current_user, get_db

logger = logging.getLogger(__name__)

PUSH_BASE_URL = "https://integrations.emergentagent.com"
PUSH_KEY = os.environ.get("EMERGENT_PUSH_KEY", "placeholder")

# Shared async client (module-level singleton)
_push_client = httpx.AsyncClient(
    base_url=PUSH_BASE_URL,
    headers={"X-Push-Key": PUSH_KEY},
    timeout=10.0,
)

router = APIRouter(tags=["push"])


class RegisterPushBody(BaseModel):
    user_id: str
    platform: str = Field(..., description='"android" | "ios"')
    device_token: str


@router.post("/register-push", status_code=201)
async def register_push(body: RegisterPushBody, current_user: dict = Depends(get_current_user)):
    """
    Build 247 — Bearer obligatoire ; user_id doit être celui du jeton (403 sinon).
    Called by the mobile app after login/app-open to register its native
    device token (FCM / APNs) with Emergent Push Service.
    """
    if body.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="user_id ne correspond pas au compte connecté")
    try:
        resp = await _push_client.post(
            "/api/v1/push/users/register",
            json=body.model_dump(),
        )
    except httpx.RequestError as e:
        logger.warning(f"[push] register network error: {e}")
        raise HTTPException(status_code=502, detail="Push provider unavailable")

    if resp.status_code == 401:
        raise HTTPException(status_code=500, detail="EMERGENT_PUSH_KEY missing or invalid")
    if resp.status_code >= 500:
        raise HTTPException(status_code=502, detail="Push provider unavailable")

    resp.raise_for_status()
    # Build 272 — suivi local des appareils (le relais n'expose ni statut ni désinscription)
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()
    await db.push_devices.update_one(
        {"user_id": current_user["id"], "token_hash": _hash(body.device_token)},
        {"$set": {"platform": body.platform, "token_prefix": body.device_token[:8], "active": True, "updated_at": now},
         "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    await db.users.update_one({"id": current_user["id"]}, {"$set": {"push_disabled": False}})
    return {"status": "registered"}


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class UnregisterPushBody(BaseModel):
    device_token: str


@router.get("/register-push/status")
async def push_status(current_user: dict = Depends(get_current_user)):
    """Build 272 — état réel pour le switch de l'app."""
    db = get_db()
    devices = await db.push_devices.find(
        {"user_id": current_user["id"], "active": True},
        {"_id": 0, "platform": 1, "created_at": 1, "updated_at": 1}).to_list(20)
    user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "push_disabled": 1})
    enabled = bool(devices) and not (user or {}).get("push_disabled")
    return {"registered": enabled, "devices": devices}


@router.delete("/register-push")
async def unregister_push(body: UnregisterPushBody, current_user: dict = Depends(get_current_user)):
    """Build 272 — désactivation : plus aucun push vers ce compte s'il ne reste aucun appareil actif."""
    db = get_db()
    await db.push_devices.update_one(
        {"user_id": current_user["id"], "token_hash": _hash(body.device_token)},
        {"$set": {"active": False, "updated_at": datetime.now(timezone.utc).isoformat()}})
    remaining = await db.push_devices.count_documents({"user_id": current_user["id"], "active": True})
    if remaining == 0:
        await db.users.update_one({"id": current_user["id"]}, {"$set": {"push_disabled": True}})
    return {"status": "unregistered", "remaining_devices": remaining}


_SAFE_LINK = re.compile(r"^(/(?!/)|jamconnexion:///|https://(www\.)?jamconnexion\.com(/|$))")


def is_safe_link(url) -> bool:
    """Build 247 — liens de notification : chemins internes, schéma app ou jamconnexion.com uniquement."""
    return isinstance(url, str) and bool(_SAFE_LINK.match(url))


async def send_push(
    recipients: list[str],
    data: dict,
    idempotency_key: Optional[str] = None,
) -> None:
    """
    Send a push notification to a list of user IDs (NOT device tokens).

    ⚠️ Callers MUST wrap this in try/except — a push failure must NEVER
    block the main business operation.

    Args:
        recipients: list of user_ids (max 100 per call).
        data: dict with at minimum {title, message}; optional {action_url, type, ...}.
        idempotency_key: recommended to avoid duplicates on retry.
    """
    if not recipients:
        return
    if len(recipients) > 100:
        raise ValueError("max 100 recipients per call; chunk before sending")
    if "title" not in data or "message" not in data:
        raise ValueError("data must include title and message")

    # Build 272 — respecte la désactivation du push par l'utilisateur
    disabled = await get_db().users.find({"id": {"$in": recipients}, "push_disabled": True}, {"_id": 0, "id": 1}).to_list(100)
    if disabled:
        off = {u["id"] for u in disabled}
        recipients = [r for r in recipients if r not in off]
        if not recipients:
            return

    data = {**data}
    data.setdefault("sound", "default")
    for k in ("deeplink", "action_url", "link"):
        if data.get(k) and not is_safe_link(data[k]):
            logger.warning(f"[push] dropped unsafe {k}: {data[k]}")
            data.pop(k)
    payload: dict = {"recipients": recipients, "data": data}
    if idempotency_key:
        payload["$idempotency_key"] = idempotency_key

    # Build 152.18 — trace observabilité : deeplink envoyé à SuprSend
    logger.info(f"[push] send type={data.get('type')} deeplink={data.get('deeplink')} action_url={data.get('action_url')} idem={idempotency_key}")

    try:
        resp = await _push_client.post("/api/v1/push/trigger", json=payload)
    except httpx.RequestError as e:
        logger.warning(f"[push] send network error: {e}")
        raise HTTPException(status_code=502, detail="Push provider unavailable")

    if resp.status_code == 401:
        raise HTTPException(status_code=500, detail="EMERGENT_PUSH_KEY missing or invalid")
    if resp.status_code >= 500:
        raise HTTPException(status_code=502, detail="Push provider unavailable")

    if resp.status_code >= 400:
        logger.warning(f"[push] trigger rejected {resp.status_code}: {resp.text[:300]}")
    resp.raise_for_status()
    logger.info(f"[push] trigger accepted {resp.status_code} recipients={len(recipients)} body={resp.text[:200]}")


class TestPushBody(BaseModel):
    email: str


@router.post("/admin/push/test")
async def admin_test_push(body: TestPushBody, current_user: dict = Depends(get_current_user)):
    """Build 272 — envoi test réel (admin) : renvoie la réponse brute du relais."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Réservé à l'administrateur")
    db = get_db()
    target = await db.users.find_one({"email": body.email.strip().lower()}, {"_id": 0, "id": 1, "push_disabled": 1})
    if not target:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    payload = {"recipients": [target["id"]], "data": {
        "title": "🔔 Test Jam Connexion", "message": "Si vous voyez cette bannière, les notifications push fonctionnent.",
        "type": "push_test", "sound": "default"}}
    resp = await _push_client.post("/api/v1/push/trigger", json=payload)
    devices = await db.push_devices.count_documents({"user_id": target["id"], "active": True})
    return {"relay_status": resp.status_code, "relay_body": resp.text[:1000],
            "push_disabled": bool(target.get("push_disabled")), "devices_known_locally": devices}
