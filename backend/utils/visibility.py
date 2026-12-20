"""Build 320b — profils des comptes administrateurs masqués des annuaires, recherches et cartes (données conservées)."""


import os


def NOT_TEST() -> dict:
    """Build 322 — filtre « pas un compte de test » ; inactif en preview, où tous les comptes sont des comptes de test."""
    return {} if os.environ.get("JC_TEST_DATABASE") else {"is_test_account": {"$ne": True}}


async def public_musicians_filter(db) -> dict:
    # Build 322 — + comptes de test (hors preview)
    q = [{"role": "admin"}] + ([] if os.environ.get("JC_TEST_DATABASE") else [{"is_test_account": True}])
    hidden = [u["id"] async for u in db.users.find({"$or": q}, {"_id": 0, "id": 1})]
    return {"user_id": {"$nin": hidden}} if hidden else {}


async def test_venue_ids(db) -> list:
    """Build 322 — établissements des comptes de test (masqués des listes publiques)."""
    if os.environ.get("JC_TEST_DATABASE"):
        return []
    return [v["id"] async for v in db.venues.find({"is_test_account": True}, {"_id": 0, "id": 1})]


async def hide_test_venues(db, query: dict, field: str = "venue_id") -> dict:
    ids = await test_venue_ids(db)
    if ids and field not in query:
        query[field] = {"$nin": ids}
    return query
