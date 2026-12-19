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


async def annotate_bands(db, musician, user_id):
    bands = []
    for band in musician.get("bands", []) or []:
        if not isinstance(band, dict):
            continue
        admin = await is_band_admin(db, musician, band, user_id)
        entry = {**band, "is_admin": admin}
        if not admin:
            entry.pop("invite_code", None)
        bands.append(entry)
    musician["bands"] = bands
    return musician
