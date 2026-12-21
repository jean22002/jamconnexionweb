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


PAD = {"$regex": r"^\s|\s$"}


async def trim_band_names(db) -> int:
    n = 0
    async for m in db.musicians.find({"bands.name": PAD}, {"_id": 0, "id": 1, "bands": 1}):
        bands = [{**b, "name": b["name"].strip()} if isinstance(b, dict) and isinstance(b.get("name"), str) else b for b in m["bands"]]
        await db.musicians.update_one({"id": m["id"]}, {"$set": {"bands": bands}})
        n += 1
    for coll in ("bands", "applications"):
        field = "name" if coll == "bands" else "band_name"
        async for d in db[coll].find({field: PAD}, {"_id": 0, "id": 1, field: 1}):
            await db[coll].update_one({"id": d["id"]}, {"$set": {field: d[field].strip()}})
            n += 1
    # Build 323h — noms copiés dans les concerts déjà créés
    async for c in db.concerts.find({"$or": [{"bands.name": PAD}, {"artist_name": PAD}]}, {"_id": 0, "id": 1, "bands": 1, "artist_name": 1}):
        upd = {"bands": [{**b, "name": b["name"].strip()} if isinstance(b, dict) and isinstance(b.get("name"), str) else b for b in c.get("bands") or []]}
        if isinstance(c.get("artist_name"), str):
            upd["artist_name"] = c["artist_name"].strip()
        await db.concerts.update_one({"id": c["id"]}, {"$set": upd})
        n += 1
    for coll in ("jams", "karaoke", "spectacle"):
        async for d in db[coll].find({"$or": [{"jam_host_name": PAD}, {"artist_name": PAD}]}, {"_id": 0, "id": 1, "jam_host_name": 1, "artist_name": 1}):
            await db[coll].update_one({"id": d["id"]}, {"$set": {k: d[k].strip() for k in ("jam_host_name", "artist_name") if isinstance(d.get(k), str)}})
            n += 1
    return n
