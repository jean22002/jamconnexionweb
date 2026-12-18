"""Build 302 — tokens Apple / Google des paiements Stripe dans l'app (stockés chiffrés)."""
import base64
import hashlib
import json
import os
import uuid
from datetime import datetime, timezone

from cryptography.fernet import Fernet
from fastapi import HTTPException

BUNDLE_ID = "com.jamconnexion.mobile"
PLATFORMS = ("ios", "android", "web")
IOS_TOKEN_TYPES = ("acquisition", "services")


def _err(code: str, message: str, status: int = 400):
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _fernet() -> Fernet:
    key = hashlib.sha256(("external-token:" + os.environ["JWT_SECRET"]).encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def _decode_ios(token: str) -> dict:
    try:
        data = json.loads(base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode())
    except Exception:
        raise _err("INVALID_EXTERNAL_TOKEN", "Jeton Apple illisible.")
    if data.get("bundleId") != BUNDLE_ID or not data.get("externalPurchaseId"):
        raise _err("INVALID_EXTERNAL_TOKEN", "Jeton Apple invalide pour Jam Connexion.")
    return data


async def register_token(db, user_id: str, platform: str, token: str, token_type: str = None) -> dict:
    """Valide et enregistre un token. Renvoie l'enregistrement (sans le token brut)."""
    if platform not in ("ios", "android"):
        raise _err("INVALID_EXTERNAL_TOKEN", "Plateforme inconnue.")
    token = (token or "").strip()
    if not token:
        raise _err("EXTERNAL_TOKEN_REQUIRED", "Jeton de paiement Apple ou Google manquant.")
    if len(token) > 8000:
        raise _err("INVALID_EXTERNAL_TOKEN", "Jeton trop long.")
    record = {"platform": platform, "user_id": user_id}
    if platform == "ios":
        if token_type not in IOS_TOKEN_TYPES:
            raise _err("INVALID_EXTERNAL_TOKEN", "external_token_type doit valoir acquisition ou services.")
        decoded = _decode_ios(token)
        record.update({
            "external_purchase_id": decoded["externalPurchaseId"],
            "token_type": token_type,
            "token_created_ms": decoded.get("tokenCreationDate"),
            "token_expires_ms": decoded.get("tokenExpirationDate"),
            "sandbox": str(decoded["externalPurchaseId"]).upper().startswith("SANDBOX"),
        })
        key = {"platform": "ios", "external_purchase_id": decoded["externalPurchaseId"]}
    else:
        record["sandbox"] = None  # connu à la déclaration (testPurchase renvoyé par Google)
        key = {"platform": "android", "token_hash": hashlib.sha256(token.encode()).hexdigest()}
        record["token_hash"] = key["token_hash"]

    existing = await db.external_store_tokens.find_one(key, {"_id": 0})
    if existing:
        if existing["user_id"] != user_id:
            raise _err("INVALID_EXTERNAL_TOKEN", "Ce jeton appartient à un autre compte.")
        return existing
    now = datetime.now(timezone.utc).isoformat()
    record.update({
        "ref": str(uuid.uuid4()),
        "token_encrypted": _fernet().encrypt(token.encode()).decode(),
        "status": "unused",
        "created_at": now,
    })
    await db.external_store_tokens.insert_one({**record})
    record.pop("token_encrypted")
    return record


def decrypt_token(record: dict) -> str:
    return _fernet().decrypt(record["token_encrypted"].encode()).decode()


async def checkout_store_context(db, user_id: str, body: dict) -> dict:
    """Lit store_platform / external_purchase_token / external_token_type d'une demande de paiement.
    Renvoie les métadonnées Stripe à ajouter (vide pour le site)."""
    platform = (body or {}).get("store_platform") or "web"
    if platform not in PLATFORMS:
        raise _err("INVALID_EXTERNAL_TOKEN", "store_platform doit valoir ios, android ou web.")
    if platform == "web":
        return {"store_platform": "web"}
    token = (body or {}).get("external_purchase_token")
    if not token:
        raise _err("EXTERNAL_TOKEN_REQUIRED", "Jeton de paiement Apple ou Google manquant.")
    record = await register_token(db, user_id, platform, token, (body or {}).get("external_token_type"))
    await db.external_store_tokens.update_one({"ref": record["ref"]}, {"$set": {"status": "checkout_started"}})
    return {"store_platform": platform, "external_txn_ref": record["ref"], "user_id": user_id}
