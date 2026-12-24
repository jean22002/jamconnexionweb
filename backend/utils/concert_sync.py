"""Build 320d — les copies de concerts du musicien suivent les modifications et annulations de l'établissement."""
import logging

logger = logging.getLogger(__name__)

FIELDS = ("date", "start_time", "end_time", "title", "status",
          # Build 327e — paiement saisi par l'établissement → planning et comptabilité de l'artiste
          "payment_status", "payment_method", "payment_mode", "amount", "is_guso")


def accountable(concerts: list) -> list:
    """Comptabilité / GUSO : sans concerts manuels ; un concert annulé reste compté s'il a été payé ou déclaré au GUSO."""
    return [
        c for c in concerts or []
        if isinstance(c, dict) and c.get("source") != "manual"
        and (c.get("status") != "cancelled" or c.get("payment_status") == "paid" or c.get("guso_declared"))
    ]


async def sync_concert_copies(db, event_id: str, src: dict) -> None:
    fields = {k: src[k] for k in FIELDS if src.get(k) not in (None, "")}
    if "payment_status" in fields:
        ps = str(fields["payment_status"]).lower()
        fields["payment_status"] = "paid" if ps in ("payé", "paye", "paid") else "cancelled" if ps in ("annulé", "annule", "cancelled") else "pending"
    if not event_id or not fields:
        return
    if "amount" in fields:  # cachet recalculé seulement si le montant de l'établissement a changé
        cachet = 0 if src.get("payment_method") == "promotion" else (_num(fields["amount"]) or 0)
        await db.musicians.update_many(
            {"concerts.id": event_id},
            {"$set": {"concerts.$[e].cachet": cachet}},
            array_filters=[{"e.id": event_id, "e.amount": {"$ne": fields["amount"]}}],
        )
    for arr in ("concerts", "upcoming_concerts"):
        await db.musicians.update_many(
            {f"{arr}.id": event_id},
            {"$set": {f"{arr}.$[e].{k}": v for k, v in fields.items()}},
            array_filters=[{"e.id": event_id}],
        )


async def sync_slot_events(db, slot: dict) -> None:
    """Créneau modifié après acceptation : événements générés + copies chez les musiciens."""
    fields = {"date": slot.get("date"), "start_time": slot.get("time") or slot.get("start_time"), "end_time": slot.get("end_time")}
    fields = {k: v for k, v in fields.items() if v}
    if not slot.get("id") or not fields:
        return
    for coll in ("concerts", "karaoke", "spectacle"):
        async for ev in db[coll].find({"planning_slot_id": slot["id"]}, {"_id": 0, "id": 1}):
            await db[coll].update_one({"id": ev["id"]}, {"$set": fields})
            await sync_concert_copies(db, ev["id"], fields)
    for arr in ("concerts", "upcoming_concerts"):
        await db.musicians.update_many(
            {f"{arr}.planning_slot_id": slot["id"]},
            {"$set": {f"{arr}.$[e].{k}": v for k, v in fields.items()}},
            array_filters=[{"e.planning_slot_id": slot["id"]}],
        )


# Build 323 — DJ, animateurs et artistes de spectacle comptés comme un concert PRO
HOST_KINDS = {"jams", "karaoke"}


def _num(v):
    import re as _re
    if isinstance(v, (int, float)):
        return float(v)
    m = _re.search(r"\d+(?:[.,]\d+)?", str(v or ""))
    return float(m.group().replace(",", ".")) if m else None


def _dj_bands(musician: dict) -> set:
    return {b.get("name") for b in musician.get("bands") or [] if isinstance(b, dict) and b.get("artist_type") == "DJ"}


def enrich(c: dict, musician: dict, dj_bands: set | None = None) -> dict:
    """Ajoute event_kind (concert|jams|karaoke|spectacle|dj), role (host|artist), cachet et invoice_url à une copie de concert."""
    c = dict(c)
    dj_bands = _dj_bands(musician) if dj_bands is None else dj_bands
    kind = c.get("event_kind") or "concert"
    if kind == "concert" and (c.get("band_name") in dj_bands or (musician.get("artist_type") == "DJ" and not c.get("band_name"))):
        kind = "dj"
    c["event_kind"] = kind
    c["role"] = "host" if kind in HOST_KINDS else "artist"
    if not c.get("cachet"):
        amount = _num(c.get("amount")) or (_num(c.get("payment")) if kind in ("jams", "karaoke", "spectacle") else None)
        if amount and c.get("payment_method") != "promotion":
            c["cachet"] = amount
    if not c.get("invoice_url") and c.get("invoice_file"):
        c["invoice_url"] = c["invoice_file"]
    return c


def enrich_all(concerts: list, musician: dict) -> list:
    dj = _dj_bands(musician)
    return [enrich(c, musician, dj) for c in concerts or [] if isinstance(c, dict)]
