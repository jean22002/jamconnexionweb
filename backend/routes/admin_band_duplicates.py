"""Build 320 — doublons de groupes : analyse (lecture seule) puis archivage ciblé sur accord explicite de l'admin."""
import json
from collections import defaultdict
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from routes.reports import get_admin_user
from utils.band_names import name_key
from utils.db import db

router = APIRouter(prefix="/admin/bands", tags=["Admin"])
SKIP = {"bands", "musicians", "musicians_history", "band_invite_codes", "archived_bands"}


async def _references(band_id: str, codes: list) -> dict:
    """Toutes les mentions du groupe hors de sa fiche, du profil et de l'historique."""
    keys = [band_id] + codes
    found = {}
    for n in await db.list_collection_names():
        if n in SKIP:
            continue
        hits = 0
        async for d in db[n].find({}):
            s = json.dumps(d, default=str)
            hits += any(k in s for k in keys)
        if hits:
            found[n] = hits
    return found


async def _analyse() -> list:
    groups = defaultdict(list)
    async for b in db.bands.find({}, {"_id": 0}):
        groups[(b.get("leader_id"), name_key(b.get("name")))].append(b)
    out = []
    for (leader, key), docs in groups.items():
        if len(docs) < 2 or not key:
            continue
        musician = await db.musicians.find_one({"id": leader}, {"_id": 0, "bands": 1})
        in_profile = {x.get("id") or x.get("band_id") for x in (musician or {}).get("bands", [])}
        items = []
        for b in sorted(docs, key=lambda x: x.get("created_at") or ""):
            codes = [c.get("code") async for c in db.band_invite_codes.find({"band_id": b["id"]}, {"code": 1, "used_by": 1})]
            used = await db.band_invite_codes.count_documents({"band_id": b["id"], "used_by.0": {"$exists": True}})
            refs = await _references(b["id"], [c for c in codes + [b.get("invite_code")] if c])
            members = len(b.get("members") or [])
            current = b["id"] in in_profile
            items.append({
                "id": b["id"], "name": b.get("name"), "created_at": b.get("created_at"),
                "lie_au_profil": current, "membres": members, "codes_invitation": len(codes),
                "codes_utilises": used, "references": refs,
                "archivable": not current and not refs and not used and members <= 1,
            })
        if any(i["lie_au_profil"] for i in items):
            out.append({"leader_id": leader, "nom": key, "groupes": items})
    return out


@router.get("/duplicates")
async def duplicates(admin=Depends(get_admin_user)):
    return {"doublons": await _analyse()}


class ArchiveBody(BaseModel):
    band_ids: list[str]


@router.post("/duplicates/archive")
async def archive(body: ArchiveBody, admin=Depends(get_admin_user)):
    eligible = {g["id"] for d in await _analyse() for g in d["groupes"] if g["archivable"]}
    refused = [i for i in body.band_ids if i not in eligible]
    if refused or not body.band_ids:
        raise HTTPException(status_code=400, detail=f"Non archivable (lié au profil, référencé ou utilisé) : {refused}")
    now = datetime.now(timezone.utc).isoformat()
    for bid in body.band_ids:
        band = await db.bands.find_one({"id": bid}, {"_id": 0})
        codes = [c async for c in db.band_invite_codes.find({"band_id": bid}, {"_id": 0})]
        await db.archived_bands.insert_one({"band": band, "invite_codes": codes, "archived_at": now, "archived_by": admin.get("email"), "reason": "doublon_build_320"})
        await db.band_invite_codes.delete_many({"band_id": bid})
        await db.bands.delete_one({"id": bid})
    return {"archives": body.band_ids, "restaurable_depuis": "archived_bands"}
