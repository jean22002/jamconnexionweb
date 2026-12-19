"""Build 320 — nom + clé anti-doublon d'un groupe (collection bands) alignés sur le profil."""
import logging

from pymongo.errors import DuplicateKeyError

logger = logging.getLogger(__name__)


def name_key(name) -> str:
    return " ".join((name or "").split()).lower()


async def sync_band_name(db, band_id, name) -> None:
    key = name_key(name)
    if not band_id or not key:
        return
    try:
        await db.bands.update_one({"id": band_id, "name_key": {"$ne": key}}, {"$set": {"name": name, "name_key": key}})
    except DuplicateKeyError:
        logger.warning(f"Band rename sync skipped (same name already used by this musician): {band_id}")
