"""Build 302 — tokens Apple / Google des paiements Stripe dans l'app (stockés chiffrés)."""
import base64
import hashlib
import json
import os
import uuid
from datetime import datetime, timezone, timedelta

from cryptography.fernet import Fernet, MultiFernet
from fastapi import HTTPException

BUNDLE_ID = "com.jamconnexion.mobile"
PLATFORMS = ("ios", "android", "web")
IOS_TOKEN_TYPES = ("acquisition", "services")


def _err(code: str, message: str, status: int = 400):
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _legacy_fernet() -> Fernet:
    key = hashlib.sha256(("external-token:" + os.environ["JWT_SECRET"]).encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def _fernet() -> MultiFernet:
    """Build 313 — clé dédiée EXTERNAL_TOKEN_KEY (chiffrement), ancienne clé gardée pour la lecture."""
    keys = [Fernet(os.environ["EXTERNAL_TOKEN_KEY"])] if os.environ.get("EXTERNAL_TOKEN_KEY") else []
    return MultiFernet(keys + [_legacy_fernet()])


def key_version() -> int:
    return 2 if os.environ.get("EXTERNAL_TOKEN_KEY") else 1


def _decode_ios(token: str) -> dict:
    try:
        data = json.loads(base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode())
    except Exception:
        raise _err("INVALID_EXTERNAL_TOKEN", "Jeton Apple illisible.")
    if data.get("bundleId") != BUNDLE_ID or not data.get("externalPurchaseId"):
        raise _err("INVALID_EXTERNAL_TOKEN", "Jeton Apple invalide pour Jam Connexion.")
    return data


async def register_token(db, user_id: str, platform: str, token: str, token_type: str = None, os_version: str = None) -> dict:
    """Valide et enregistre un token. Renvoie l'enregistrement (sans le token brut)."""
    if platform not in ("ios", "android"):
        raise _err("INVALID_EXTERNAL_TOKEN", "Plateforme inconnue.")
    token = (token or "").strip()
    if not token:
        raise _err("EXTERNAL_TOKEN_REQUIRED", "Jeton de paiement Apple ou Google manquant.")
    if len(token) > 8000:
        raise _err("INVALID_EXTERNAL_TOKEN", "Jeton trop long.")
    record = {"platform": platform, "user_id": user_id}
    if os_version:
        record["os_version"] = str(os_version)[:20]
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
        if os_version and not existing.get("os_version"):
            await db.external_store_tokens.update_one(key, {"$set": {"os_version": record["os_version"]}})
        existing.pop("token_encrypted", None)
        existing.pop("token_encrypted_legacy", None)
        return existing
    now = datetime.now(timezone.utc).isoformat()
    record.update({
        "ref": str(uuid.uuid4()),
        "token_encrypted": _fernet().encrypt(token.encode()).decode(),
        "key_version": key_version(),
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
    from utils.stripe_config import stripe_mode, TEST_ACCOUNT_DOMAIN
    if stripe_mode() == "test":
        u = await db.users.find_one({"id": user_id}, {"_id": 0, "email": 1, "is_test_account": 1}) or {}
        if not (u.get("is_test_account") or (u.get("email") or "").lower().endswith(TEST_ACCOUNT_DOMAIN)):
            raise _err("TEST_MODE_RESTRICTED", "Paiement de test réservé aux comptes de test.", 403)
    platform = (body or {}).get("store_platform") or "web"
    if platform not in PLATFORMS:
        raise _err("INVALID_EXTERNAL_TOKEN", "store_platform doit valoir ios, android ou web.")
    if platform == "web":
        return {"store_platform": "web"}
    token = (body or {}).get("external_purchase_token")
    if not token:
        raise _err("EXTERNAL_TOKEN_REQUIRED", "Jeton de paiement Apple ou Google manquant.")
    record = await register_token(db, user_id, platform, token, (body or {}).get("external_token_type"), (body or {}).get("os_version"))
    if platform == "ios":
        await _ios_checkout_lock(db, user_id)
    await db.external_store_tokens.update_one({"ref": record["ref"]}, {"$set": {"status": "checkout_started"}})
    return {"store_platform": platform, "external_txn_ref": record["ref"], "user_id": user_id}


async def _ios_checkout_lock(db, user_id: str) -> None:
    """Build 313 — bloque deux paiements iOS lancés en même temps (30 s)."""
    now = datetime.now(timezone.utc)
    res = await db.checkout_locks.find_one_and_update(
        {"_id": f"ios:{user_id}", "until": {"$lt": now.isoformat()}},
        {"$set": {"until": (now + timedelta(seconds=30)).isoformat()}}, upsert=False)
    if res:
        return
    try:
        await db.checkout_locks.insert_one({"_id": f"ios:{user_id}", "until": (now + timedelta(seconds=30)).isoformat()})
    except Exception:
        raise _err("CHECKOUT_IN_PROGRESS", "Un paiement est déjà en cours, réessayez dans quelques secondes.", 409)


async def migrate_encryption(db, dry_run: bool = True, scope: dict | None = None) -> dict:
    """Rechiffre les jetons avec EXTERNAL_TOKEN_KEY ; l'ancien chiffrement est conservé pour restauration."""
    if not os.environ.get("EXTERNAL_TOKEN_KEY"):
        raise _err("KEY_MISSING", "EXTERNAL_TOKEN_KEY absente.", 409)
    new, done, errors = Fernet(os.environ["EXTERNAL_TOKEN_KEY"]), 0, []
    async for t in db.external_store_tokens.find({**(scope or {}), "key_version": {"$ne": 2}}, {"_id": 0, "ref": 1, "token_encrypted": 1}):
        try:
            clear = _legacy_fernet().decrypt(t["token_encrypted"].encode())
            enc = new.encrypt(clear).decode()
            assert _fernet().decrypt(enc.encode()) == clear
        except Exception as e:
            errors.append({"ref": t["ref"], "error": type(e).__name__})
            continue
        if not dry_run:
            await db.external_store_tokens.update_one({"ref": t["ref"], "key_version": {"$ne": 2}}, {"$set": {
                "token_encrypted": enc, "token_encrypted_legacy": t["token_encrypted"], "key_version": 2}})
        done += 1
    return {"dry_run": dry_run, "migrated": done, "errors": errors}


async def restore_encryption(db, scope: dict | None = None) -> dict:
    n = 0
    async for t in db.external_store_tokens.find({**(scope or {}), "token_encrypted_legacy": {"$exists": True}}, {"_id": 0, "ref": 1, "token_encrypted_legacy": 1}):
        await db.external_store_tokens.update_one({"ref": t["ref"]}, {"$set": {"token_encrypted": t["token_encrypted_legacy"], "key_version": 1}, "$unset": {"token_encrypted_legacy": ""}})
        n += 1
    return {"restored": n}
