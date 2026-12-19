"""Build 320b — profils des comptes administrateurs masqués des annuaires, recherches et cartes (données conservées)."""


async def public_musicians_filter(db) -> dict:
    admin_ids = [u["id"] async for u in db.users.find({"role": "admin"}, {"_id": 0, "id": 1})]
    return {"user_id": {"$nin": admin_ids}} if admin_ids else {}
