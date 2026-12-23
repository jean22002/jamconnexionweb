"""Assistant GUSO — coffre chiffré des informations administratives (jamais dans le profil public, jamais dans les logs)."""
import base64
import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from functools import lru_cache

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from fastapi import HTTPException

logger = logging.getLogger(__name__)

TEXT_FIELDS = {
    "legal_last_name": 80, "birth_last_name": 80, "first_name": 80, "sex": 1,
    "birth_city": 80, "birth_department": 3, "birth_country": 60, "nationality": 60,
    "address_line": 160, "postal_code": 10, "city": 80, "country": 60, "function": 80,
}
FIELDS = ["legal_last_name", "birth_last_name", "first_name", "sex", "guso_number", "birth_date",
          "birth_city", "birth_department", "birth_country", "nationality",
          "address_line", "postal_code", "city", "country", "function"]
REQUIRED = ["legal_last_name", "first_name", "guso_number", "birth_date", "birth_city", "birth_country",
            "address_line", "postal_code", "city"]
LABELS = {
    "legal_last_name": "Nom", "birth_last_name": "Nom de naissance", "first_name": "Prénom", "sex": "Sexe",
    "guso_number": "Numéro GUSO salarié", "birth_date": "Date de naissance", "birth_city": "Commune de naissance",
    "birth_department": "Département de naissance", "birth_country": "Pays de naissance", "nationality": "Nationalité",
    "address_line": "Adresse", "postal_code": "Code postal", "city": "Ville", "country": "Pays", "function": "Emploi / fonction",
}


@lru_cache(maxsize=1)
def _fernet() -> Fernet:
    if os.environ.get("GUSO_DATA_KEY"):
        return Fernet(os.environ["GUSO_DATA_KEY"])
    base = os.environ["EXTERNAL_TOKEN_KEY"].encode()
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=b"jamconnexion", info=b"guso-vault-v1").derive(base)
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt(data: dict) -> str:
    return _fernet().encrypt(json.dumps(data, ensure_ascii=False).encode()).decode()


def decrypt(token: str) -> dict:
    return json.loads(_fernet().decrypt(token.encode()).decode()) if token else {}


def clean_guso_number(v) -> str:
    s = re.sub(r"[\s.\-]", "", str(v or ""))
    if s and not re.match(r"^\d{12}$", s):
        raise HTTPException(status_code=422, detail="Le numéro GUSO salarié doit contenir exactement 12 chiffres")
    return s


def clean_input(raw: dict) -> dict:
    out = {}
    for k, limit in TEXT_FIELDS.items():
        if k in raw:
            out[k] = re.sub(r"\s+", " ", str(raw.get(k) or "")).strip()[:limit]
    if "sex" in out and out["sex"] not in ("", "F", "M"):
        raise HTTPException(status_code=422, detail="Sexe invalide")
    if "guso_number" in raw:
        out["guso_number"] = clean_guso_number(raw.get("guso_number"))
    return out


def missing(data: dict) -> list[str]:
    return [k for k in REQUIRED if not data.get(k)]


async def load_profile(db, user_id: str) -> dict:
    doc = await db.guso_profiles.find_one({"user_id": user_id}, {"_id": 0, "enc": 1})
    return decrypt(doc["enc"]) if doc else {}


async def save_profile(db, user_id: str, musician_id: str, data: dict) -> None:
    now = datetime.now(timezone.utc).isoformat()
    data = {k: v for k, v in data.items() if k in FIELDS and k != "birth_date" and v}
    await db.guso_profiles.update_one({"user_id": user_id},
                                      {"$set": {"enc": encrypt(data), "musician_id": musician_id, "updated_at": now},
                                       "$setOnInsert": {"created_at": now}}, upsert=True)
    await db.musicians.update_one({"user_id": user_id}, {"$set": {"guso_number_set": bool(data.get("guso_number"))},
                                                         "$unset": {"guso_number": ""}})


async def full_profile(db, user_id: str) -> dict:
    """Profil privé + données déjà connues (date de naissance du compte, ville, instruments) — rien n'est redemandé."""
    data = await load_profile(db, user_id)
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "birth_date": 1, "name": 1}) or {}
    mus = await db.musicians.find_one({"user_id": user_id}, {"_id": 0, "city": 1, "postal_code": 1, "instruments": 1, "artist_type": 1}) or {}
    if user.get("birth_date"):
        data["birth_date"] = user["birth_date"]
    prefill = {
        "first_name": (user.get("name") or "").split(" ")[0] if " " in (user.get("name") or "") else "",
        "legal_last_name": " ".join((user.get("name") or "").split(" ")[1:]),
        "city": mus.get("city") or "", "postal_code": mus.get("postal_code") or "", "country": "France", "birth_country": "France",
        "function": ("Musicien " + ", ".join(mus.get("instruments") or [])).strip() if mus.get("instruments") else (mus.get("artist_type") or ""),
    }
    for k, v in prefill.items():
        if not data.get(k) and v:
            data.setdefault("_prefilled", []).append(k)
            data[k] = v
    return data


async def save_with_birth_date(db, user: dict, musician_id: str, raw: dict) -> dict:
    """Enregistre la rubrique ; la date de naissance reste celle du compte (une seule saisie, règle existante)."""
    from utils.age import set_birth_date_once
    cleaned = clean_input(raw)
    if raw.get("birth_date"):
        existing = await db.users.find_one({"id": user["id"]}, {"_id": 0, "birth_date": 1})
        if not (existing or {}).get("birth_date"):
            await set_birth_date_once(db, user, raw["birth_date"])
    current = await load_profile(db, user["id"])
    current.update(cleaned)
    await save_profile(db, user["id"], musician_id, current)
    return await full_profile(db, user["id"])


async def audit(db, actor_id: str, action: str, **refs) -> None:
    """Journal des consultations / transmissions : identifiants uniquement, jamais de donnée personnelle."""
    await db.guso_audit.insert_one({"id": str(uuid.uuid4()), "at": datetime.now(timezone.utc).isoformat(),
                                    "actor_user_id": actor_id, "action": action,
                                    **{k: v for k, v in refs.items() if k in ("request_id", "concert_id", "musician_id")}})


async def migrate_public_guso_numbers(db) -> int:
    """Déplace les anciens numéros GUSO du profil public vers le coffre chiffré (non destructif : copie puis retrait)."""
    n = 0
    async for m in db.musicians.find({"guso_number": {"$nin": [None, ""], "$exists": True}}, {"_id": 0, "id": 1, "user_id": 1, "guso_number": 1}):
        try:
            data = await load_profile(db, m["user_id"])
            data.setdefault("guso_number", re.sub(r"[\s.\-]", "", str(m["guso_number"])))
            await save_profile(db, m["user_id"], m["id"], data)
            n += 1
        except Exception as e:  # noqa: BLE001
            logger.warning(f"[guso] migration {m.get('id')}: {type(e).__name__}")
    if n:
        await db.musicians_history.update_many({"data.guso_number": {"$exists": True}}, {"$unset": {"data.guso_number": ""}})
    await db.guso_requests.create_index([("concert_id", 1), ("musician_id", 1)], unique=True,
                                        partialFilterExpression={"musician_id": {"$type": "string"}})
    return n


async def intercept_profile_write(db, musician: dict, user: dict, updates: dict) -> None:
    """Compat (ancien champ guso_number envoyé par le web / l'app) : stocké dans le coffre, jamais sur le profil."""
    updates.pop("is_guso_member", None)
    if "guso_number" not in updates:
        return
    num = updates.pop("guso_number")
    if not num:
        return
    data = await load_profile(db, user["id"])
    data["guso_number"] = clean_guso_number(num)
    await save_profile(db, user["id"], musician["id"], data)


async def own_guso_number(db, user_id: str):
    return (await load_profile(db, user_id)).get("guso_number") or None
