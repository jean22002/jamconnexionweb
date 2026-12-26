"""Droits sur les groupes : seul l'administrateur (créateur) modifie un groupe et voit son code."""


def _bid(band):
    return band.get("id") or band.get("band_id")


async def is_band_admin(db, musician, band, user_id) -> bool:
    if band.get("band_type") == "Solo":
        return True
    if band.get("admin_id"):
        return str(band["admin_id"]) == str(user_id)
    if _bid(band):
        doc = await db.bands.find_one({"id": _bid(band)}, {"_id": 0, "leader_id": 1})
        if doc and doc.get("leader_id"):
            return doc["leader_id"] == musician.get("id")
    return True


async def protect_member_bands(db, musician, user_id, incoming):
    """Les groupes rejoints par code restent tels qu'enregistrés : un membre ne peut pas les modifier."""
    stored = {_bid(b): b for b in musician.get("bands", []) if isinstance(b, dict) and _bid(b)}
    result, member_ids = [], set()
    for band in incoming or []:
        if not isinstance(band, dict):
            continue
        band.pop("is_admin", None)
        bid = _bid(band)
        if bid in stored:
            if not await is_band_admin(db, musician, stored[bid], user_id):
                kept = {k: v for k, v in stored[bid].items() if k != "invite_code"}
                result.append(kept)
                member_ids.add(bid)
                continue
        elif bid:
            doc = await db.bands.find_one({"id": bid}, {"_id": 0, "leader_id": 1})
            if doc and doc.get("leader_id") and doc["leader_id"] != musician.get("id"):
                continue
        result.append(band)
    return result, member_ids


async def _ensure_invite_code(db, musician, bid):
    """Groupe administré sans code : réutilise celui de la fiche groupe ou en crée un, puis l'enregistre."""
    import secrets, string
    doc = await db.bands.find_one({"id": bid}, {"_id": 0, "id": 1, "invite_code": 1})
    code = (doc or {}).get("invite_code")
    while not code:
        cand = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
        if not await db.bands.find_one({"invite_code": cand}, {"_id": 1}):
            code = cand
    if doc:
        await db.bands.update_one({"id": bid}, {"$set": {"invite_code": code}})
    await db.musicians.update_one(
        {"id": musician.get("id")}, {"$set": {"bands.$[b].invite_code": code}},
        array_filters=[{"$or": [{"b.id": bid}, {"b.band_id": bid}]}],
    )
    return code


async def annotate_bands(db, musician, user_id):
    bands = []
    for band in musician.get("bands", []) or []:
        if not isinstance(band, dict):
            continue
        admin = await is_band_admin(db, musician, band, user_id)
        entry = {**band, "is_admin": admin}
        if admin and not entry.get("invite_code") and band.get("band_type") != "Solo" and _bid(band):
            entry["invite_code"] = await _ensure_invite_code(db, musician, _bid(band))
        if not admin:
            entry.pop("invite_code", None)
        bands.append(entry)
    musician["bands"] = bands
    return musician


SHARED_BAND_FIELDS = (
    "name", "photo", "description", "members_count", "music_styles", "facebook", "instagram", "youtube",
    "website", "bandcamp", "looking_for_concerts", "looking_for_members", "looking_for_profiles", "is_public",
    "band_type", "repertoire_type", "show_duration", "has_sound_engineer", "is_association", "association_name",
    "has_label", "label_name", "label_city", "city", "postal_code", "department", "department_name", "region",
    "payment_methods",
)


async def sync_band_to_members(db, admin_musician, band) -> int:
    """Recopie la fiche du groupe de l'administrateur chez tous les membres qui l'ont rejoint."""
    bid = _bid(band) if isinstance(band, dict) else None
    if not bid or band.get("band_type") == "Solo":
        return 0
    fields = {f"bands.$[b].{k}": band.get(k) for k in SHARED_BAND_FIELDS if k in band}
    if not fields:
        return 0
    res = await db.musicians.update_many(
        {"id": {"$ne": admin_musician.get("id")}, "bands.id": bid},
        {"$set": fields},
        array_filters=[{"b.id": bid}],
    )
    return res.modified_count


async def sync_admin_bands(db, admin_musician, bands, member_band_ids, user_id) -> None:
    for band in bands or []:
        if isinstance(band, dict) and _bid(band) not in member_band_ids and await is_band_admin(db, admin_musician, band, user_id):
            await sync_band_to_members(db, admin_musician, band)


NOT_ADMIN_APPLY = "Seul l'administrateur (créateur) du groupe peut postuler avec ce groupe"


async def find_own_band(db, musician, user_id, band_id=None, band_name=None):
    """Groupe du profil choisi pour une candidature ; 403 si le musicien n'en est que membre."""
    from fastapi import HTTPException
    bands = [b for b in musician.get("bands") or [] if isinstance(b, dict)]
    band = None
    if band_id:
        band = next((b for b in bands if band_id in (_bid(b), f"{musician.get('id')}-{b.get('name', '')}")), None)
    if band is None and band_name:
        band = next((b for b in bands if (b.get("name") or "").strip().lower() == band_name.strip().lower()), None)
    if band is not None and not await is_band_admin(db, musician, band, user_id):
        raise HTTPException(status_code=403, detail=NOT_ADMIN_APPLY)
    return band
