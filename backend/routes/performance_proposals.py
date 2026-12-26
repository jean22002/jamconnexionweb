"""Build 325 — disponibilités des groupes / projets et propositions de prestations des établissements.

Confidentialité : l'établissement ne reçoit QUE des dates + statuts (available / unavailable / past / unknown).
Une proposition n'est jamais une réservation : aucune création de concert, aucun blocage de date, aucun paiement.
"""
import html
import logging
import os
import re
import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from middleware.rate_limit import limiter
from routes.bands import _resolve_band
from utils import get_current_user
from utils.band_admin import is_band_admin
from utils.db import db
from utils.email import send_email

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Performance proposals"])
HORIZON_DAYS = 365
MIN_MESSAGE = 50
DAILY_LIMIT = 15
STATUS_FR = {"pending": "En attente de réponse", "interested": "Intéressé", "declined": "Déclinée", "cancelled": "Annulée"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _keys(band: dict) -> list[str]:
    return [k for k in {band.get("id"), band.get("band_id")} if k]


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _fr(d: str) -> str:
    return f"{d[8:10]}/{d[5:7]}/{d[0:4]}"


def _clean_message(msg: str) -> str:
    return re.sub(r"[ \t]+", " ", (msg or "").strip())


async def _band_admin(band_id: str):
    """(musicien administrateur, groupe) — l'administrateur unique, jamais un simple membre."""
    musician, band = await _resolve_band(band_id)
    if not musician or not band:
        raise HTTPException(status_code=404, detail="Groupe ou projet introuvable")
    if await is_band_admin(db, musician, band, musician.get("user_id")):
        return musician, band
    keys = _keys(band)
    async for m in db.musicians.find({"$or": [{"bands.id": {"$in": keys}}, {"bands.band_id": {"$in": keys}}]}, {"_id": 0}):
        b = next((x for x in m.get("bands") or [] if set(_keys(x)) & set(keys)), None)
        if b and await is_band_admin(db, m, b, m.get("user_id")):
            return m, b
    raise HTTPException(status_code=404, detail="Administrateur du projet introuvable")


async def _require_admin(band_id: str, user: dict):
    musician, band = await _band_admin(band_id)
    if musician.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Seul l'administrateur du groupe ou projet peut faire cette action")
    return musician, band


async def _settings(keys: list[str]) -> dict:
    return await db.band_availability.find_one({"band_keys": {"$in": keys}}, {"_id": 0}) or {"share": False, "blocked_dates": []}


def _venue_authorized(user: dict) -> bool:
    if user.get("role") != "venue" or user.get("is_suspended") or user.get("suspended"):
        return False
    status = user.get("subscription_status")
    if status == "active":
        return True
    if status in ("trial", "trialing"):
        end = user.get("trial_end")
        return not end or str(end) > datetime.now(timezone.utc).isoformat()
    return False


def _require_venue(user: dict):
    if user.get("role") != "venue":
        raise HTTPException(status_code=403, detail="Réservé aux établissements")
    if not _venue_authorized(user):
        raise HTTPException(status_code=403, detail="Réservé aux établissements en essai ou abonnés")


async def _busy_dates(musician: dict, band: dict, start: str, end: str) -> set[str]:
    """Dates occupées du SEUL projet consulté (concerts, candidatures acceptées, événements du groupe)."""
    keys, name = _keys(band), (band.get("name") or "").strip()
    rng = {"$gte": start, "$lte": end}
    import asyncio
    concerts, events, apps = await asyncio.gather(
        db.concerts.find({"$or": [{"band_id": {"$in": keys}}, {"band_ids": {"$in": keys}}, {"bands.id": {"$in": keys}}], "date": rng}, {"_id": 0, "date": 1}).to_list(1000),
        db.band_events.find({"band_id": {"$in": keys}, "date": rng}, {"_id": 0, "date": 1}).to_list(1000),
        db.applications.find(
            {"musician_id": musician["id"], "status": "accepted", "$or": [{"band_id": {"$in": keys}}, {"band_name": name}]},
            {"_id": 0, "planning_slot_id": 1}).to_list(500),
    )
    busy: set[str] = {str(x.get("date"))[:10] for x in concerts + events}
    for c in musician.get("concerts") or []:
        d = str(c.get("date") or "")[:10]
        if start <= d <= end and (c.get("band_id") in keys or (c.get("band_name") or "").strip() == name):
            busy.add(d)
    sids = [a["planning_slot_id"] for a in apps if a.get("planning_slot_id")]
    if sids:
        async for s in db.planning_slots.find({"id": {"$in": sids}, "date": rng}, {"_id": 0, "date": 1}):
            busy.add(str(s.get("date"))[:10])
    return busy


async def _status_map(musician: dict, band: dict, month: str) -> dict:
    if not re.match(r"^\d{4}-\d{2}$", month or ""):
        raise HTTPException(status_code=422, detail="Mois au format AAAA-MM")
    y, m = int(month[:4]), int(month[5:7])
    first = date(y, m, 1)
    last = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
    today, horizon = _today(), _today() + timedelta(days=HORIZON_DAYS)
    import asyncio
    settings, busy = await asyncio.gather(_settings(_keys(band)), _busy_dates(musician, band, first.isoformat(), last.isoformat()))
    blocked = set(settings.get("blocked_dates") or [])
    out, d = {}, first
    while d <= last:
        iso = d.isoformat()
        if d < today:
            out[iso] = "past"
        elif d > horizon:
            out[iso] = "unknown"
        elif iso in busy:
            out[iso] = "unavailable"
        elif iso in blocked:
            out[iso] = "blocked"
        else:
            out[iso] = "available"
        d += timedelta(days=1)
    return {"days": out, "busy": busy, "blocked": blocked}


async def _is_available(musician: dict, band: dict, iso: str) -> bool:
    return (await _status_map(musician, band, iso[:7]))["days"].get(iso) == "available"


# ---------- Paramètres (administrateur) ----------

class ShareIn(BaseModel):
    share: bool


class DateIn(BaseModel):
    date: str


@router.get("/bands/{band_id}/availability-settings")
async def get_settings(band_id: str, user: dict = Depends(get_current_user)):
    _, band = await _require_admin(band_id, user)
    s = await _settings(_keys(band))
    return {"share": bool(s.get("share")), "blocked_dates": sorted(s.get("blocked_dates") or []), "is_public": band.get("is_public", True) is not False}


@router.put("/bands/{band_id}/availability-settings")
async def put_settings(band_id: str, body: ShareIn, user: dict = Depends(get_current_user)):
    musician, band = await _require_admin(band_id, user)
    keys = _keys(band)
    await db.band_availability.update_one(
        {"band_keys": {"$in": keys}},
        {"$set": {"share": body.share, "band_keys": keys, "band_name": band.get("name"), "admin_musician_id": musician["id"],
                  "updated_at": datetime.now(timezone.utc).isoformat()}, "$setOnInsert": {"blocked_dates": []}},
        upsert=True)
    return {"share": body.share}


@router.post("/bands/{band_id}/availability/toggle")
async def toggle_date(band_id: str, body: DateIn, user: dict = Depends(get_current_user)):
    musician, band = await _require_admin(band_id, user)
    if not DATE_RE.match(body.date) or body.date < _today().isoformat():
        raise HTTPException(status_code=422, detail="Choisissez une date à venir")
    status = (await _status_map(musician, band, body.date[:7]))["days"].get(body.date)
    if status == "unavailable":
        raise HTTPException(status_code=409, detail="Cette date est déjà prise par un événement du planning")
    keys = _keys(band)
    op = "$pull" if status == "blocked" else "$addToSet"
    await db.band_availability.update_one(
        {"band_keys": {"$in": keys}},
        {op: {"blocked_dates": body.date},
         "$set": {"band_keys": keys, "band_name": band.get("name"), "admin_musician_id": musician["id"]},
         "$setOnInsert": {"share": False}} if op == "$addToSet" else {op: {"blocked_dates": body.date}},
        upsert=op == "$addToSet")
    return {"date": body.date, "status": "available" if status == "blocked" else "blocked"}


class BatchIn(BaseModel):
    block: list[str] = []
    unblock: list[str] = []


@router.post("/bands/{band_id}/availability/batch")
async def batch_dates(band_id: str, body: BatchIn, user: dict = Depends(get_current_user)):
    """Enregistre en une fois plusieurs dates marquées / libérées."""
    musician, band = await _require_admin(band_id, user)
    today = _today().isoformat()
    dates = set(body.block) | set(body.unblock)
    if len(dates) > 400 or any(not DATE_RE.match(d) or d < today for d in dates):
        raise HTTPException(status_code=422, detail="Choisissez des dates à venir")
    maps = {m: (await _status_map(musician, band, m))["days"] for m in {d[:7] for d in body.block}}
    block = sorted(d for d in set(body.block) if maps[d[:7]].get(d) == "available")
    unblock = sorted(set(body.unblock) - set(block))
    keys = _keys(band)
    if block:
        await db.band_availability.update_one(
            {"band_keys": {"$in": keys}},
            {"$addToSet": {"blocked_dates": {"$each": block}},
             "$set": {"band_keys": keys, "band_name": band.get("name"), "admin_musician_id": musician["id"]},
             "$setOnInsert": {"share": False}},
            upsert=True)
    if unblock:
        await db.band_availability.update_one({"band_keys": {"$in": keys}}, {"$pull": {"blocked_dates": {"$in": unblock}}})
    return {"blocked": block, "unblocked": unblock, "skipped": sorted(set(body.block) - set(block))}


# ---------- Calendrier anonymisé ----------

@router.get("/bands/{band_id}/availability")
async def availability(band_id: str, month: str, user: dict = Depends(get_current_user)):
    musician, band = await _band_admin(band_id)
    is_admin = musician.get("user_id") == user["id"]
    if not is_admin:
        _require_venue(user)
        if not (await _settings(_keys(band))).get("share"):
            raise HTTPException(status_code=403, detail="Ce groupe ou projet ne partage pas ses disponibilités")
    res = await _status_map(musician, band, month)
    days = res["days"]
    if not is_admin:  # l'établissement ne distingue pas un blocage manuel d'un événement
        days = {d: ("unavailable" if s == "blocked" else s) for d, s in days.items()}
    mine: dict = {}
    if not is_admin:  # uniquement les propositions de CET établissement
        venue = await db.venues.find_one({"user_id": user["id"]}, {"_id": 0, "id": 1})
        if venue:
            async for p in db.performance_proposals.find(
                    {"venue_id": venue["id"], "band_keys": {"$in": _keys(band)}, "date": {"$regex": f"^{month}-"},
                     "status": {"$in": ["pending", "interested", "declined"]}},
                    {"_id": 0, "date": 1, "status": 1, "created_at": 1}).sort("created_at", 1):
                mine[p["date"]] = p["status"]
    return {"month": month, "days": [{"date": d, "status": s, **({"proposal": mine[d]} if d in mine else {})}
                                     for d, s in sorted(days.items())]}


# ---------- Propositions ----------

class ProposalIn(BaseModel):
    date: str
    message: str = Field(max_length=3000)


class RespondIn(BaseModel):
    action: str


def _out(p: dict, viewer: str) -> dict:
    keep = ["id", "band_id", "band_name", "date", "message", "status", "created_at", "responded_at", "cancelled_at"]
    if viewer == "musician":
        keep += ["venue_id", "venue_name", "venue_city", "venue_user_id"]
    else:
        keep += ["admin_user_id"]
    return {**{k: p.get(k) for k in keep}, "status_label": STATUS_FR.get(p["status"], p["status"])}


async def _venue_of(user: dict) -> dict:
    v = await db.venues.find_one({"user_id": user["id"]}, {"_id": 0, "id": 1, "name": 1, "city": 1})
    if not v:
        raise HTTPException(status_code=404, detail="Profil établissement introuvable")
    return v


def _email_html(subject: str, first: str, venue: dict, d: str, band_name: str, message: str, pid: str) -> str:
    from utils.venue_welcome import _p, _button, _wrap, ASSETS_BASE, MUTED
    base = os.environ["APP_URL"].rstrip("/")
    msg = html.escape(message).replace("\n", "<br>")
    body = (
        _p(f"Bonjour {html.escape(first)},")
        + _p(f"Bonne nouvelle ! L'établissement <strong>{html.escape(venue['name'])}</strong>, situé à {html.escape(venue.get('city') or '—')}, "
             f"souhaite vous proposer une prestation le <strong>{_fr(d)}</strong> pour votre groupe ou projet <strong>{html.escape(band_name)}</strong>.")
        + _p("<strong>Message de l'établissement :</strong>")
        + f'<div style="margin:0 0 16px;padding:14px 16px;background:#f6f0fb;border-radius:10px;font-size:15px;line-height:1.6;">{msg}</div>'
        + _p("Cette proposition vous intéresse ? Informez l'établissement afin de pouvoir échanger directement avec lui et organiser votre future prestation.")
        + _button("Cette proposition m'intéresse", f"{base}/propositions/{pid}?action=interested")
        + _button("Décliner la proposition", f"{base}/propositions/{pid}?action=declined")
        + _p(f'<a href="{base}/venue/{venue["id"]}">Voir la fiche de l\'établissement</a>')
        + f'<p style="margin:20px 0 0;font-size:13px;color:{MUTED};">Une réponse positive ne constitue pas une confirmation de concert. '
          "Elle permet simplement d'engager une discussion avec l'établissement.</p>"
    )
    return _wrap(html.escape(subject), "Nouvelle proposition de prestation", body, f"{ASSETS_BASE}/email/logo-jamconnexion.png")


@router.post("/bands/{band_id}/proposals", status_code=201)
@limiter.limit("20/hour")
async def create_proposal(request: Request, band_id: str, body: ProposalIn, user: dict = Depends(get_current_user)):
    from routes.planning import create_notification
    _require_venue(user)
    message = _clean_message(body.message)
    if len(message) < MIN_MESSAGE:
        raise HTTPException(status_code=422, detail=f"Votre message doit contenir au moins {MIN_MESSAGE} caractères")
    if not DATE_RE.match(body.date):
        raise HTTPException(status_code=422, detail="Date invalide")
    musician, band = await _band_admin(band_id)
    keys = _keys(band)
    if not (await _settings(keys)).get("share"):
        raise HTTPException(status_code=403, detail="Ce groupe ou projet ne partage plus ses disponibilités")
    if not await _is_available(musician, band, body.date):
        raise HTTPException(status_code=409, detail="Cette date n'est plus disponible")
    venue = await _venue_of(user)
    if await db.performance_proposals.find_one({"venue_id": venue["id"], "band_keys": {"$in": keys}, "date": body.date,
                                                "status": {"$in": ["pending", "interested"]}}, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Vous avez déjà envoyé une proposition à ce groupe pour cette date")
    since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    if await db.performance_proposals.count_documents({"venue_id": venue["id"], "created_at": {"$gte": since}}) >= DAILY_LIMIT:
        raise HTTPException(status_code=429, detail="Limite de propositions atteinte pour aujourd'hui, réessayez demain")
    now = datetime.now(timezone.utc).isoformat()
    band_name = (band.get("name") or "").strip()
    p = {
        "id": str(uuid.uuid4()), "band_id": band_id, "band_keys": keys, "band_name": band_name,
        "admin_user_id": musician["user_id"], "admin_musician_id": musician["id"],
        "venue_id": venue["id"], "venue_user_id": user["id"], "venue_name": venue.get("name"), "venue_city": venue.get("city"),
        "date": body.date, "message": message, "status": "pending", "created_at": now, "seen_by_admin": False,
        "dedupe_key": f"{venue['id']}|{sorted(keys)[0]}|{body.date}",
    }
    from pymongo.errors import DuplicateKeyError
    await db.performance_proposals.create_index("dedupe_key", unique=True, sparse=True)
    try:
        await db.performance_proposals.insert_one(dict(p))
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Vous avez déjà envoyé une proposition à ce groupe pour cette date")
    await create_notification(musician["user_id"], "performance_proposal", f"🎤 Nouvelle proposition pour {band_name}",
                              f"{venue.get('name')} vous propose une prestation le {_fr(body.date)}.", f"/propositions/{p['id']}",
                              data={"proposal_id": p["id"], "band_id": band_id})
    admin_user = await db.users.find_one({"id": musician["user_id"]}, {"_id": 0, "email": 1, "name": 1, "is_test_account": 1})
    if admin_user and admin_user.get("email"):
        first = musician.get("first_name") or (admin_user.get("name") or "").split(" ")[0] or musician.get("pseudo") or ""
        subject = f"Nouvelle proposition de prestation pour {band_name}"
        try:
            await send_email(admin_user["email"], subject, _email_html(subject, first, venue, body.date, band_name, message, p["id"]))
        except Exception as e:  # noqa: BLE001
            logger.warning(f"[proposal] email {p['id']}: {e}")
    return _out(p, "venue")


@router.get("/venues/me/proposals")
async def venue_proposals(user: dict = Depends(get_current_user)):
    if user.get("role") != "venue":
        raise HTTPException(status_code=403, detail="Réservé aux établissements")
    items = await db.performance_proposals.find({"venue_user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return [_out(p, "venue") for p in items]


@router.get("/bands/{band_id}/proposals")
async def band_proposals(band_id: str, user: dict = Depends(get_current_user)):
    _, band = await _require_admin(band_id, user)
    items = await db.performance_proposals.find({"band_keys": {"$in": _keys(band)}}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return [_out(p, "musician") for p in items]


@router.get("/proposals/{pid}")
async def get_proposal(pid: str, user: dict = Depends(get_current_user)):
    p = await db.performance_proposals.find_one({"id": pid}, {"_id": 0})
    if not p or user["id"] not in (p["admin_user_id"], p["venue_user_id"]):
        raise HTTPException(status_code=404, detail="Proposition introuvable")
    viewer = "musician" if user["id"] == p["admin_user_id"] else "venue"
    out = _out(p, viewer)
    if viewer == "musician":
        await db.performance_proposals.update_one({"id": pid}, {"$set": {"seen_by_admin": True}})
        try:
            musician, band = await _band_admin(p["band_id"])
            out["date_still_available"] = p["date"] >= _today().isoformat() and await _is_available(musician, band, p["date"])
        except HTTPException:
            out["date_still_available"] = False
    return out


@router.post("/proposals/{pid}/respond")
async def respond(pid: str, body: RespondIn, user: dict = Depends(get_current_user)):
    from routes.planning import create_notification
    if body.action not in ("interested", "declined"):
        raise HTTPException(status_code=422, detail="Réponse invalide")
    p = await db.performance_proposals.find_one({"id": pid}, {"_id": 0})
    if not p or p["admin_user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Proposition introuvable")
    if body.action == "interested":
        musician, band = await _band_admin(p["band_id"])
        if not await _is_available(musician, band, p["date"]):
            raise HTTPException(status_code=409, detail="Cette date n'est plus disponible dans votre planning : vous pouvez seulement décliner")
    now = datetime.now(timezone.utc).isoformat()
    res = await db.performance_proposals.update_one({"id": pid, "status": "pending"},
                                                    {"$set": {"status": body.action, "responded_at": now, "seen_by_admin": True},
                                                     **({"$unset": {"dedupe_key": ""}} if body.action == "declined" else {})})
    if not res.modified_count:  # réponse déjà donnée ou proposition annulée : aucune notification en double
        cur = await db.performance_proposals.find_one({"id": pid}, {"_id": 0})
        raise HTTPException(status_code=409, detail=f"Cette proposition est déjà « {STATUS_FR.get(cur['status'], cur['status'])} »")
    d = _fr(p["date"])
    if body.action == "interested":
        await create_notification(p["venue_user_id"], "performance_proposal_interested", f"🎉 {p['band_name']} est intéressé",
                                  f"Bonne nouvelle ! {p['band_name']} est intéressé par votre proposition de prestation du {d}. "
                                  "Vous pouvez désormais échanger directement pour organiser votre événement.",
                                  "/venue?tab=bands&proposals=1", data={"proposal_id": pid})
    else:
        await create_notification(p["venue_user_id"], "performance_proposal_declined", f"{p['band_name']} a décliné",
                                  f"{p['band_name']} ne souhaite pas donner suite à votre proposition de prestation du {d}.",
                                  "/venue?tab=bands&proposals=1", data={"proposal_id": pid})
    return {"id": pid, "status": body.action, "status_label": STATUS_FR[body.action]}


@router.post("/proposals/{pid}/cancel")
async def cancel(pid: str, user: dict = Depends(get_current_user)):
    from routes.planning import create_notification
    p = await db.performance_proposals.find_one({"id": pid}, {"_id": 0})
    if not p or p["venue_user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Proposition introuvable")
    res = await db.performance_proposals.update_one({"id": pid, "status": {"$in": ["pending", "interested"]}},
                                                    {"$set": {"status": "cancelled", "cancelled_at": datetime.now(timezone.utc).isoformat()},
                                                     "$unset": {"dedupe_key": ""}})
    if not res.modified_count:
        raise HTTPException(status_code=409, detail="Cette proposition ne peut plus être annulée")
    await create_notification(p["admin_user_id"], "performance_proposal_cancelled", "Proposition annulée",
                              f"{p['venue_name']} a annulé sa proposition de prestation du {_fr(p['date'])} pour {p['band_name']}.",
                              f"/propositions/{pid}", data={"proposal_id": pid})
    return {"id": pid, "status": "cancelled", "status_label": STATUS_FR["cancelled"]}


async def shared_band_keys() -> set[str]:
    keys: set[str] = set()
    async for s in db.band_availability.find({"share": True}, {"_id": 0, "band_keys": 1}):
        keys.update(s.get("band_keys") or [])
    return keys
