"""Build 302 — âge : date de naissance confidentielle, 15 ans minimum, abonnement réservé aux majeurs."""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException

MIN_AGE = 15
ADULT_AGE = 18
# Passera à True quand l'app mobile qui envoie birth_date sera publiée (les anciennes versions ne l'envoient pas).
BIRTH_DATE_STRICT = False


def _err(status: int, code: str, message: str):
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def parse_birth_date(raw) -> date:
    try:
        d = date.fromisoformat(str(raw or "").strip()[:10])
    except ValueError:
        raise _err(400, "BIRTH_DATE_REQUIRED", "Indiquez une date de naissance valide (AAAA-MM-JJ).")
    today = datetime.now(ZoneInfo("Europe/Paris")).date()
    if d > today or d.year < 1900:
        raise _err(400, "BIRTH_DATE_REQUIRED", "Indiquez une date de naissance valide (AAAA-MM-JJ).")
    return d


def age_of(d: date) -> int:
    today = datetime.now(ZoneInfo("Europe/Paris")).date()
    return today.year - d.year - ((today.month, today.day) < (d.month, d.day))


def check_new_account(raw, role: str):
    """Valide la date fournie à l'inscription. Renvoie la date ISO ou None."""
    if not raw:
        if BIRTH_DATE_STRICT:
            raise _err(400, "BIRTH_DATE_REQUIRED", "La date de naissance est obligatoire.")
        return None
    d = parse_birth_date(raw)
    age = age_of(d)
    if age < MIN_AGE:
        raise _err(400, "MINIMUM_AGE_REQUIRED", "Jam Connexion est accessible à partir de 15 ans.")
    if role == "venue" and age < ADULT_AGE:
        raise _err(400, "ADULT_REQUIRED", "Un établissement doit être inscrit par une personne majeure.")
    return d.isoformat()


def age_info_from_user(user: dict) -> dict:
    raw = (user or {}).get("birth_date")
    if not raw:
        return {"is_adult": None, "birth_date_missing": True}
    return {"is_adult": age_of(date.fromisoformat(raw)) >= ADULT_AGE, "birth_date_missing": False}


async def age_info(db, user_id: str) -> dict:
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "birth_date": 1})
    return age_info_from_user(user)


async def is_minor(db, user_id: str) -> bool:
    return (await age_info(db, user_id))["is_adult"] is False


async def require_adult(db, user_id: str):
    info = await age_info(db, user_id)
    if info["birth_date_missing"]:
        raise _err(403, "BIRTH_DATE_REQUIRED", "Indiquez votre date de naissance pour vous abonner.")
    if not info["is_adult"]:
        raise _err(403, "ADULT_REQUIRED", "L'abonnement est réservé aux personnes majeures.")


async def set_birth_date_once(db, user: dict, raw) -> None:
    """PATCH …/me : une seule saisie ; ensuite correction uniquement par le support."""
    existing = await db.users.find_one({"id": user["id"]}, {"_id": 0, "birth_date": 1})
    if (existing or {}).get("birth_date"):
        raise _err(400, "BIRTH_DATE_ALREADY_SET", "Votre date de naissance est déjà enregistrée. Contactez le support pour la corriger.")
    d = parse_birth_date(raw)
    age = age_of(d)
    flags = {}
    if age < MIN_AGE:
        flags["underage_review"] = True
    if user.get("role") == "venue" and age < ADULT_AGE:
        flags["adult_review"] = True
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"birth_date": d.isoformat(), "birth_date_set_at": datetime.now(timezone.utc).isoformat(), **flags}},
    )


async def apply_private_fields(db, user: dict, updates: dict) -> bool:
    """PATCH …/me : retire birth_date (stockée sur le compte) et contrôle phone_public. Renvoie True si traité."""
    touched = False
    if "birth_date" in updates:
        await set_birth_date_once(db, user, updates.pop("birth_date"))
        touched = True
    if "phone_public" in updates:
        updates["phone_public"] = bool(updates["phone_public"])
        if updates["phone_public"] and (await age_info(db, user["id"]))["is_adult"] is not True:
            raise _err(403, "ADULT_REQUIRED", "Seule une personne majeure peut rendre son téléphone public.")
    return touched
