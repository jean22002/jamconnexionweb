"""Build 327w — un groupe rejoint par code est copié dans le profil de chaque membre : ne lister que la copie de l'admin."""


def band_key(band: dict):
    return band.get("band_id") or band.get("id")


async def joined_members(db) -> dict:
    """{band_id: {user_id des membres entrés par code}}"""
    out = {}
    async for c in db.band_invite_codes.find({"used_by.0": {"$exists": True}}, {"_id": 0, "band_id": 1, "used_by": 1}):
        out.setdefault(c.get("band_id"), set()).update(c.get("used_by") or [])
    return out


def is_member_copy(band: dict, musician: dict, joined: dict) -> bool:
    uid = musician.get("user_id")
    admin = band.get("admin_id")
    if admin and admin != uid:
        return True
    return not admin and uid in joined.get(band_key(band), ())
