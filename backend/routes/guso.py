"""Assistant GUSO — aide à la collecte des informations administratives pour les déclarations GUSO.

Jam Connexion ne déclare rien au GUSO : l'établissement reste responsable de ses déclarations et cotisations.
Les données sont chiffrées, transmises individuellement par chaque musicien, accessibles 3 mois après le concert
au seul établissement employeur, jamais incluses dans un email, une notification ou un log.
"""
import html
import logging
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from routes.performance_proposals import _venue_authorized, _fr
from utils import get_current_user
from utils.db import db
from utils.email import send_email
from utils import guso_vault as vault

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/guso", tags=["Assistant GUSO"])

ACCESS_DAYS = 92  # 3 mois
MAX_REMINDERS = 3
REMINDER_GAP = timedelta(hours=24)
ACTIVE = ["not_sent", "pending", "incomplete", "transmitted"]
STATUS_FR = {
    "not_sent": "Demande non envoyée", "pending": "En attente de transmission", "transmitted": "Informations transmises",
    "incomplete": "Informations à compléter", "external": "Gestion externe à Jam Connexion",
    "removed": "Retiré de la prestation", "cancelled": "Concert annulé",
}
GUSO_URL = "https://www.guso.fr/"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_pro(m: dict) -> bool:
    return m.get("subscription_tier") == "pro" and m.get("subscription_status") in ("trialing", "active")


def _is_guso_concert(c: dict) -> bool:
    return bool(c.get("is_guso")) or c.get("payment_method") == "guso"


async def _notify(user_id, kind, title, message, link, rid):
    from routes.planning import create_notification
    await create_notification(user_id, kind, title, message, link, data={"guso_request_id": rid})


# ---------- Établissement : concert ----------

async def _venue_concert(cid: str, user: dict) -> tuple[dict, dict]:
    if user.get("role") != "venue":
        raise HTTPException(status_code=403, detail="Réservé aux établissements")
    if not _venue_authorized(user):
        raise HTTPException(status_code=403, detail="Réservé aux établissements en essai ou abonnés")
    venue = await db.venues.find_one({"user_id": user["id"]}, {"_id": 0, "id": 1, "name": 1, "city": 1})
    concert = await db.concerts.find_one({"id": cid, "venue_id": (venue or {}).get("id")}, {"_id": 0}) if venue else None
    if not concert:
        raise HTTPException(status_code=404, detail="Concert introuvable")
    if concert.get("status") == "cancelled":
        raise HTTPException(status_code=409, detail="Ce concert est annulé")
    if not _is_guso_concert(concert):
        raise HTTPException(status_code=409, detail="Ce concert n'est pas déclaré en mode GUSO")
    if concert.get("status") not in (None, "confirmed") or not concert.get("bands"):
        raise HTTPException(status_code=409, detail="Le concert doit être confirmé avec un artiste ou un groupe")
    return venue, concert


async def _candidates(concert: dict) -> list[dict]:
    """Membres réels des groupes / projets programmés — jamais de donnée administrative ici."""
    from routes.bands import _resolve_band, _band_people
    seen, out = set(), []

    async def _member(m, band_ref, band_name, keys):
        if not m or m["id"] in seen:
            return None
        seen.add(m["id"])
        return {"musician_id": m["id"], "name": (m.get("pseudo") or "").strip(), "instruments": m.get("instruments") or [],
                "is_pro": _is_pro(m), "band_ref": band_ref, "band_name": band_name, "band_keys": keys}

    for b in concert.get("bands") or []:
        ref = b.get("id") or b.get("band_id")
        name = (b.get("name") or "").strip()
        members, keys, solo = [], [k for k in {ref} if k], False
        if ref:
            owner, band = await _resolve_band(ref)
            if owner and band:
                keys = list({k for k in (ref, band.get("id"), band.get("band_id")) if k})
                name = (band.get("name") or name).strip()
                solo = band.get("band_type") == "Solo"
                if solo:
                    members = [await _member(owner, ref, name, keys)]
                else:
                    uids = set()
                    for k in keys:
                        _, admins, mem = await _band_people(k)
                        uids |= admins | mem
                    uids.add(owner["user_id"])
                    async for m in db.musicians.find({"user_id": {"$in": list(uids)}}, {"_id": 0}):
                        members.append(await _member(m, ref, name, keys))
        elif b.get("musician_id"):
            m = await db.musicians.find_one({"id": b["musician_id"]}, {"_id": 0})
            members = [await _member(m, None, name, keys)]
        out.append({"band_ref": ref, "band_name": name, "is_solo": solo, "members": [x for x in members if x]})
    return out


def _req_out(r: dict, viewer: str) -> dict:
    keep = ["id", "concert_id", "musician_id", "display_name", "function", "band_name", "status", "external",
            "sent_at", "transmitted_at", "created_at", "incomplete_note"]
    out = {k: r.get(k) for k in keep}
    out["status_label"] = STATUS_FR.get(r["status"], r["status"])
    out["reminders_count"] = len(r.get("reminders") or [])
    if viewer == "venue":
        out["can_view_data"] = bool(r.get("snapshot_enc")) and r["status"] in ("transmitted", "incomplete")
        out["can_remind"] = r["status"] in ("pending", "incomplete") and _can_remind(r)[0]
    if viewer == "band":
        out = {k: out[k] for k in ("id", "display_name", "band_name", "status", "status_label", "external")}
    return out


def _can_remind(r: dict) -> tuple[bool, str]:
    rem = r.get("reminders") or []
    if len(rem) >= MAX_REMINDERS:
        return False, f"Nombre maximal de relances atteint ({MAX_REMINDERS})"
    last = rem[-1] if rem else r.get("sent_at")
    if last and datetime.fromisoformat(last) > datetime.now(timezone.utc) - REMINDER_GAP:
        return False, "Vous pourrez relancer ce musicien 24 h après le dernier envoi"
    return True, ""


def _progress(reqs: list[dict]) -> dict:
    tracked = [r for r in reqs if r["status"] in ("pending", "incomplete", "transmitted")]
    unsent = sum(1 for r in reqs if r["status"] == "not_sent")
    done = sum(1 for r in tracked if r["status"] == "transmitted")
    ext = sum(1 for r in reqs if r["status"] == "external")
    total = len(tracked)
    label = f"{done} musicien{'s' if done > 1 else ''} sur {total} {'ont' if done > 1 else 'a'} transmis {'leurs' if done > 1 else 'ses'} informations"
    return {"transmitted": done, "total": total, "external": ext, "not_sent": unsent, "label": label,
            "complete": total > 0 and done == total and not unsent}


def _access_until(concert_date) -> str:
    return (date.fromisoformat(str(concert_date)[:10]) + timedelta(days=ACCESS_DAYS)).isoformat() + "T23:59:59+00:00"


async def purge_expired() -> None:
    """Accès retiré 3 mois après le concert : la trace (statut, dates) reste, les données chiffrées sont supprimées."""
    # Calculé depuis la date du concert : un changement de durée s'applique aussi aux demandes existantes
    cutoff = (datetime.now(timezone.utc).date() - timedelta(days=ACCESS_DAYS)).isoformat()
    await db.guso_requests.update_many({"concert_date": {"$lt": cutoff}, "snapshot_enc": {"$exists": True}},
                                       {"$unset": {"snapshot_enc": ""}, "$set": {"expired": True}})


async def _dossier(concert: dict) -> dict:
    await purge_expired()
    reqs = await db.guso_requests.find({"concert_id": concert["id"], "status": {"$nin": ["removed", "cancelled"]}}, {"_id": 0}).sort("created_at", 1).to_list(200)
    return {"concert_id": concert["id"], "date": concert.get("date"), "requests": [_req_out(r, "venue") for r in reqs],
            "progress": _progress(reqs), "guso_url": GUSO_URL}


@router.get("/concerts/{cid}")
async def get_dossier(cid: str, user: dict = Depends(get_current_user)):
    _, concert = await _venue_concert(cid, user)
    return {**await _dossier(concert), "candidates": await _candidates(concert)}


class ExternalIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    function: Optional[str] = Field(default="", max_length=80)


class SelectionIn(BaseModel):
    musician_ids: List[str] = Field(default_factory=list, max_length=60)
    externals: List[ExternalIn] = Field(default_factory=list, max_length=30)


@router.put("/concerts/{cid}/selection")
async def save_selection(cid: str, body: SelectionIn, user: dict = Depends(get_current_user)):
    venue, concert = await _venue_concert(cid, user)
    await _apply_selection(venue, concert, body, user)
    return {**await _dossier(concert), "candidates": await _candidates(concert)}


async def _apply_selection(venue: dict, concert: dict, body: SelectionIn, user: dict) -> None:
    cid = concert["id"]
    cands = {m["musician_id"]: m for b in await _candidates(concert) for m in b["members"]}
    wanted = set(body.musician_ids)
    if wanted - set(cands):
        raise HTTPException(status_code=422, detail="Un musicien sélectionné ne fait pas partie de cette prestation")
    now = _now()
    access_until = _access_until(concert["date"])
    existing = {r["musician_id"]: r async for r in db.guso_requests.find({"concert_id": cid, "external": {"$ne": True}}, {"_id": 0})}
    for mid in wanted:
        c, r = cands[mid], existing.get(mid)
        base = {"display_name": c["name"], "function": ", ".join(c["instruments"]), "band_name": c["band_name"],
                "band_ref": c["band_ref"], "band_keys": c["band_keys"], "access_until": access_until}
        if not r:
            m = await db.musicians.find_one({"id": mid}, {"_id": 0, "user_id": 1})
            await db.guso_requests.insert_one({"id": str(uuid.uuid4()), "concert_id": cid, "venue_id": venue["id"], "venue_user_id": user["id"],
                                               "venue_name": venue.get("name"), "concert_date": concert.get("date"), "musician_id": mid,
                                               "user_id": m["user_id"], "status": "not_sent", "external": False, "reminders": [],
                                               "created_at": now, **base})
        elif r["status"] in ("removed", "cancelled"):
            await db.guso_requests.update_one({"id": r["id"]}, {"$set": {"status": "not_sent", "reminders": [], "sent_at": None, **base},
                                                                "$unset": {"removed_at": "", "transmitted_at": ""}})
    for mid, r in existing.items():
        if mid in wanted or r["status"] in ("removed", "cancelled"):
            continue
        if r["status"] == "not_sent":
            await db.guso_requests.delete_one({"id": r["id"]})
            continue
        # Musicien retiré : accès supprimé, données chiffrées effacées (plus aucune finalité pour ce concert)
        await db.guso_requests.update_one({"id": r["id"]}, {"$set": {"status": "removed", "removed_at": now}, "$unset": {"snapshot_enc": ""}})
        await vault.audit(db, user["id"], "removed", request_id=r["id"], concert_id=cid)
        await _notify(r["user_id"], "guso_request_removed", "Demande GUSO retirée",
                      f"{venue.get('name')} ne vous déclarera pas via Jam Connexion pour la prestation du {_fr(concert['date'])}.", "/musician?tab=profile", r["id"])
    # Artistes externes : identifiants conservés d'un enregistrement à l'autre
    keep = {(e.name.strip(), (e.function or "").strip()) for e in body.externals}
    current = {}
    async for x in db.guso_requests.find({"concert_id": cid, "external": True}, {"_id": 0, "id": 1, "display_name": 1, "function": 1}):
        k = (x["display_name"], x.get("function") or "")
        if k in keep and k not in current:
            current[k] = x["id"]
        else:
            await db.guso_requests.delete_one({"id": x["id"], "external": True})
    for e in body.externals:
        if (e.name.strip(), (e.function or "").strip()) in current:
            continue
        current[(e.name.strip(), (e.function or "").strip())] = True
        await db.guso_requests.insert_one({"id": str(uuid.uuid4()), "concert_id": cid, "venue_id": venue["id"], "venue_user_id": user["id"],
                                           "concert_date": concert.get("date"), "musician_id": None, "user_id": None, "external": True,
                                           "display_name": e.name.strip(), "function": (e.function or "").strip(), "band_name": "",
                                           "status": "external", "created_at": now})
    await db.guso_dossiers.update_one({"concert_id": cid}, {"$set": {"all_done_notified": False}}, upsert=True)


def _email_html(first: str, venue_name: str, d: str, band: str, rid: str, reminder: bool) -> str:
    from utils.venue_welcome import _p, _button, _wrap, ASSETS_BASE, MUTED
    base = os.environ["APP_URL"].rstrip("/")
    body = (
        _p(f"Bonjour {html.escape(first)},")
        + (_p("<strong>Petit rappel :</strong> cette demande est toujours en attente.") if reminder else "")
        + _p(f"L'établissement <strong>{html.escape(venue_name)}</strong> prépare votre déclaration GUSO pour la prestation du "
             f"<strong>{_fr(d)}</strong>, avec <strong>{html.escape(band or 'votre projet')}</strong>.")
        + _p("Afin de faciliter ses démarches administratives, nous vous invitons à vérifier et transmettre vos informations GUSO "
             "depuis votre espace personnel Jam Connexion.")
        + _p("Vos informations restent confidentielles et seront uniquement accessibles à l'établissement employeur concerné.")
        + _button("Transmettre mes informations GUSO", f"{base}/guso/demandes/{rid}")
        + f'<p style="margin:20px 0 0;font-size:13px;color:{MUTED};">Jam Connexion facilite uniquement la collecte de vos informations : '
          "la déclaration reste effectuée par l'établissement sur le site officiel du GUSO.</p>"
    )
    subject = "Informations GUSO demandées pour votre prochain concert"
    return _wrap(html.escape(subject), "Votre établissement prépare votre déclaration GUSO", body, f"{ASSETS_BASE}/email/logo-jamconnexion.png")


async def _send_request(r: dict, reminder: bool = False) -> None:
    u = await db.users.find_one({"id": r["user_id"]}, {"_id": 0, "email": 1, "name": 1})
    m = await db.musicians.find_one({"id": r["musician_id"]}, {"_id": 0, "pseudo": 1})
    first = (((u or {}).get("name") or "").split(" ")[0]) or (m or {}).get("pseudo") or ""
    await _notify(r["user_id"], "guso_request", "📋 Informations GUSO demandées" if not reminder else "📋 Rappel : informations GUSO",
                  f"{r['venue_name']} prépare votre déclaration GUSO pour la prestation du {_fr(r['concert_date'])}.",
                  f"/guso/demandes/{r['id']}", r["id"])
    if u and u.get("email"):
        try:
            await send_email(u["email"], "Informations GUSO demandées pour votre prochain concert",
                             _email_html(first, r["venue_name"] or "", r["concert_date"], r.get("band_name"), r["id"], reminder))
        except Exception as e:  # noqa: BLE001
            logger.warning(f"[guso] email {r['id']}: {type(e).__name__}")


@router.post("/concerts/{cid}/send")
async def send_requests(cid: str, body: Optional[SelectionIn] = None, user: dict = Depends(get_current_user)):
    venue, concert = await _venue_concert(cid, user)
    if body is not None:  # sélection + envoi en un seul appel
        await _apply_selection(venue, concert, body, user)
    now, sent = _now(), 0
    async for r in db.guso_requests.find({"concert_id": cid, "status": "not_sent"}, {"_id": 0}):
        res = await db.guso_requests.update_one({"id": r["id"], "status": "not_sent"}, {"$set": {"status": "pending", "sent_at": now}})
        if res.modified_count:  # double clic : une seule demande
            sent += 1
            await vault.audit(db, user["id"], "request_sent", request_id=r["id"], concert_id=cid)
            await _send_request(r)
    if not sent:
        raise HTTPException(status_code=409, detail="Aucune nouvelle demande à envoyer")
    return {**await _dossier(concert), "sent": sent}


async def _venue_request(rid: str, user: dict) -> tuple[dict, dict]:
    r = await db.guso_requests.find_one({"id": rid, "venue_user_id": user["id"]}, {"_id": 0})
    if not r or r.get("external"):
        raise HTTPException(status_code=404, detail="Demande introuvable")
    _, concert = await _venue_concert(r["concert_id"], user)
    return r, concert


@router.post("/requests/{rid}/remind")
async def remind(rid: str, user: dict = Depends(get_current_user)):
    r, concert = await _venue_request(rid, user)
    if r["status"] not in ("pending", "incomplete"):
        raise HTTPException(status_code=409, detail="Seules les demandes en attente peuvent être relancées")
    ok, why = _can_remind(r)
    if not ok:
        raise HTTPException(status_code=429, detail=why)
    res = await db.guso_requests.update_one({"id": rid, "reminders": r.get("reminders") or []}, {"$push": {"reminders": _now()}})
    if not res.modified_count:
        raise HTTPException(status_code=409, detail="Relance déjà envoyée")
    await vault.audit(db, user["id"], "reminder", request_id=rid, concert_id=r["concert_id"])
    await _send_request(r, reminder=True)
    return await _dossier(concert)


class IncompleteIn(BaseModel):
    note: str = Field(min_length=5, max_length=300)


@router.post("/requests/{rid}/incomplete")
async def mark_incomplete(rid: str, body: IncompleteIn, user: dict = Depends(get_current_user)):
    r, concert = await _venue_request(rid, user)
    res = await db.guso_requests.update_one({"id": rid, "status": "transmitted"}, {"$set": {"status": "incomplete", "incomplete_note": body.note.strip()}})
    if not res.modified_count:
        raise HTTPException(status_code=409, detail="Seules les informations transmises peuvent être signalées à compléter")
    await db.guso_dossiers.update_one({"concert_id": r["concert_id"]}, {"$set": {"all_done_notified": False}}, upsert=True)
    await vault.audit(db, user["id"], "marked_incomplete", request_id=rid, concert_id=r["concert_id"])
    await _notify(r["user_id"], "guso_request", "📋 Informations GUSO à compléter",
                  f"{r['venue_name']} vous demande de compléter vos informations GUSO pour la prestation du {_fr(r['concert_date'])}.",
                  f"/guso/demandes/{rid}", rid)
    return await _dossier(concert)


def _k(k: str) -> str:
    """birth_date est retirée de toutes les réponses par le middleware de confidentialité : clé dédiée « dob » ici."""
    return "dob" if k == "birth_date" else k


def _fr_value(k, v):
    return _fr(v) if k == "birth_date" and v and len(str(v)) >= 10 else v


def _labeled(data: dict) -> list[dict]:
    return [{"key": _k(k), "label": vault.LABELS[k], "value": _fr_value(k, data.get(k))} for k in vault.FIELDS if data.get(k)]


def _in(raw: dict) -> dict:
    raw = dict(raw or {})
    if "dob" in raw:
        raw["birth_date"] = raw.pop("dob")
    return raw


@router.get("/requests/{rid}/data")
async def view_data(rid: str, user: dict = Depends(get_current_user)):
    r, _ = await _venue_request(rid, user)
    await purge_expired()
    r = await db.guso_requests.find_one({"id": rid}, {"_id": 0})
    if r["status"] not in ("transmitted", "incomplete") or not r.get("snapshot_enc"):
        raise HTTPException(status_code=403, detail="Informations non transmises ou plus accessibles")
    await vault.audit(db, user["id"], "data_viewed", request_id=rid, concert_id=r["concert_id"])
    return {"id": rid, "display_name": r["display_name"], "band_name": r.get("band_name"), "transmitted_at": r.get("transmitted_at"),
            "access_until": _access_until(r["concert_date"]), "fields": _labeled(vault.decrypt(r["snapshot_enc"]))}


@router.get("/concerts/{cid}/recap")
async def recap(cid: str, user: dict = Depends(get_current_user)):
    venue, concert = await _venue_concert(cid, user)
    await purge_expired()
    items = []
    async for r in db.guso_requests.find({"concert_id": cid, "status": {"$in": ["transmitted", "incomplete", "external"]}}, {"_id": 0}).sort("created_at", 1):
        row = {"display_name": r["display_name"], "band_name": r.get("band_name"), "status_label": STATUS_FR[r["status"]], "external": bool(r.get("external"))}
        if r.get("snapshot_enc"):
            row["fields"] = _labeled(vault.decrypt(r["snapshot_enc"]))
            row["transmitted_at"] = r.get("transmitted_at")
        items.append(row)
    await vault.audit(db, user["id"], "recap_viewed", concert_id=cid)
    return {"venue_name": venue.get("name"), "date": concert.get("date"), "title": concert.get("title"), "items": items,
            "disclaimer": "Récapitulatif privé préparé par Jam Connexion à partir des informations transmises par chaque artiste. "
                          "Ce n'est pas un document officiel du GUSO. L'établissement reste responsable de ses déclarations."}


# ---------- Musicien ----------

async def _musician(user: dict) -> dict:
    if user.get("role") != "musician":
        raise HTTPException(status_code=403, detail="Réservé aux musiciens")
    m = await db.musicians.find_one({"user_id": user["id"]}, {"_id": 0, "id": 1, "subscription_tier": 1, "subscription_status": 1})
    if not m:
        raise HTTPException(status_code=404, detail="Profil musicien introuvable")
    return m


def _profile_out(data: dict, m: dict) -> dict:
    return {"data": {_k(k): data.get(k) or "" for k in vault.FIELDS}, "prefilled": [_k(k) for k in data.get("_prefilled", [])],
            "missing": [_k(k) for k in vault.missing(data)], "labels": {_k(k): v for k, v in vault.LABELS.items()},
            "required": [_k(k) for k in vault.REQUIRED],
            "birth_date_locked": bool(data.get("birth_date")) and "birth_date" not in data.get("_prefilled", []), "is_pro": _is_pro(m)}


@router.get("/profile")
async def get_profile(user: dict = Depends(get_current_user)):
    m = await _musician(user)
    data = await vault.full_profile(db, user["id"])
    if not _is_pro(m):  # Build 327v — rubrique visible mais verrouillée hors PRO : aucune donnée renvoyée
        out = _profile_out({}, m)
        out["locked"], out["has_data"] = True, any(data.get(k) for k in vault.FIELDS)
        return out
    return {**_profile_out(data, m), "locked": False}


@router.put("/profile")
async def put_profile(body: dict, user: dict = Depends(get_current_user)):
    m = await _musician(user)
    if not _is_pro(m):
        raise HTTPException(status_code=403, detail="Les informations administratives GUSO sont réservées à l'offre Musicien PRO.")
    data = await vault.save_with_birth_date(db, user, m["id"], _in(body))
    await vault.audit(db, user["id"], "profile_updated", musician_id=m["id"])
    return _profile_out(data, m)


@router.delete("/profile")
async def delete_profile(user: dict = Depends(get_current_user)):
    """Droit à l'effacement : la rubrique est supprimée ; les transmissions passées restent jusqu'à la fin de leur durée d'accès."""
    m = await _musician(user)
    await db.guso_profiles.delete_one({"user_id": user["id"]})
    await db.musicians.update_one({"user_id": user["id"]}, {"$set": {"guso_number_set": False}, "$unset": {"guso_number": ""}})
    await vault.audit(db, user["id"], "profile_deleted", musician_id=m["id"])
    return {"deleted": True}


@router.get("/my-requests")
async def my_requests(user: dict = Depends(get_current_user)):
    await _musician(user)
    items = await db.guso_requests.find({"user_id": user["id"], "status": {"$in": ["pending", "incomplete", "transmitted"]}}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [{**_req_out(r, "musician"), "venue_name": r.get("venue_name"), "concert_date": r.get("concert_date")} for r in items]


async def _my_request(rid: str, user: dict) -> dict:
    r = await db.guso_requests.find_one({"id": rid, "user_id": user["id"]}, {"_id": 0})
    if not r or r["status"] == "not_sent":
        raise HTTPException(status_code=404, detail="Demande introuvable")
    return r


@router.get("/requests/{rid}")
async def get_request(rid: str, user: dict = Depends(get_current_user)):
    m = await _musician(user)
    r = await _my_request(rid, user)
    data = await vault.full_profile(db, user["id"])
    return {**_req_out(r, "musician"), "venue_name": r.get("venue_name"), "concert_date": r.get("concert_date"),
            "profile": _profile_out(data, m), "closed": r["status"] in ("removed", "cancelled")}


class TransmitIn(BaseModel):
    profile: dict = Field(default_factory=dict)
    function: Optional[str] = Field(default=None, max_length=80)
    confirm: bool


@router.post("/requests/{rid}/transmit")
async def transmit(rid: str, body: TransmitIn, user: dict = Depends(get_current_user)):
    m = await _musician(user)
    r = await _my_request(rid, user)
    if not body.confirm:
        raise HTTPException(status_code=422, detail="Merci de confirmer la transmission")
    if r["status"] == "transmitted":
        raise HTTPException(status_code=409, detail="Vos informations ont déjà été transmises pour cette prestation")
    if r["status"] not in ("pending", "incomplete"):
        raise HTTPException(status_code=409, detail="Cette demande n'est plus active")
    if not _is_pro(m):
        raise HTTPException(status_code=403, detail="La transmission via l'Assistant GUSO est réservée aux musiciens PRO")
    data = await vault.save_with_birth_date(db, user, m["id"], _in(body.profile)) if body.profile else await vault.full_profile(db, user["id"])
    miss = vault.missing(data)
    if miss:
        await db.guso_requests.update_one({"id": rid, "status": "pending"}, {"$set": {"status": "incomplete"}})
        raise HTTPException(status_code=422, detail="Informations manquantes : " + ", ".join(vault.LABELS[k] for k in miss))
    snap = {k: data.get(k) for k in vault.FIELDS if data.get(k)}
    if body.function:
        snap["function"] = body.function.strip()
    # Copie figée : une modification ultérieure du profil n'altère pas ce qui a été transmis pour ce concert
    res = await db.guso_requests.update_one({"id": rid, "status": {"$in": ["pending", "incomplete"]}},
                                            {"$set": {"status": "transmitted", "transmitted_at": _now(), "snapshot_enc": vault.encrypt(snap)},
                                             "$unset": {"incomplete_note": ""}})
    if not res.modified_count:
        raise HTTPException(status_code=409, detail="Vos informations ont déjà été transmises pour cette prestation")
    await vault.audit(db, user["id"], "transmitted", request_id=rid, concert_id=r["concert_id"], musician_id=m["id"])
    await _notify(r["venue_user_id"], "guso_transmitted", "📋 Informations GUSO reçues",
                  f"{r['display_name']} a transmis ses informations GUSO pour le concert du {_fr(r['concert_date'])}.",
                  "/venue?tab=concerts", rid)
    await _check_all_done(r)
    return {"status": "transmitted", "message": "Vos informations GUSO ont été transmises à l'établissement pour cette prestation."}


async def _check_all_done(r: dict) -> None:
    reqs = await db.guso_requests.find({"concert_id": r["concert_id"]}, {"_id": 0, "status": 1}).to_list(200)
    if not _progress(reqs)["complete"]:
        return
    res = await db.guso_dossiers.update_one({"concert_id": r["concert_id"], "all_done_notified": {"$ne": True}},
                                            {"$set": {"all_done_notified": True}})
    if res.modified_count:  # une seule notification « tout est transmis »
        await _notify(r["venue_user_id"], "guso_all_transmitted", "✅ Informations GUSO complètes",
                      f"Toutes les informations administratives demandées pour votre concert du {_fr(r['concert_date'])} ont été transmises. "
                      "Vous pouvez préparer vos déclarations GUSO.", "/venue?tab=concerts", r["id"])


# ---------- Administrateur du groupe / projet : statuts uniquement ----------

@router.get("/bands/{band_id}/progress")
async def band_progress(band_id: str, user: dict = Depends(get_current_user)):
    from routes.performance_proposals import _require_admin, _keys
    _, band = await _require_admin(band_id, user)
    keys = list(set(_keys(band)) | {band_id})
    reqs = await db.guso_requests.find({"band_keys": {"$in": keys}, "status": {"$in": ACTIVE}}, {"_id": 0}).sort("concert_date", 1).to_list(500)
    by = {}
    for r in reqs:
        by.setdefault(r["concert_id"], {"concert_id": r["concert_id"], "date": r.get("concert_date"), "venue_name": r.get("venue_name"), "requests": []})["requests"].append(r)
    return [{**c, "progress": _progress(c["requests"]), "requests": [_req_out(x, "band") for x in c["requests"]]} for c in by.values()]


# ---------- Annulation de concert ----------

async def on_concert_cancelled(concert_id: str) -> None:
    async for r in db.guso_requests.find({"concert_id": concert_id, "status": {"$in": ["pending", "incomplete", "transmitted"]}}, {"_id": 0}):
        await _notify(r["user_id"], "guso_request_removed", "Demande GUSO annulée",
                      f"Le concert du {_fr(r['concert_date'])} chez {r.get('venue_name')} est annulé : la demande d'informations GUSO est close.",
                      "/musician?tab=profile", r["id"])
    await db.guso_requests.update_many({"concert_id": concert_id, "status": {"$in": ACTIVE}},
                                       {"$set": {"status": "cancelled", "removed_at": _now()}, "$unset": {"snapshot_enc": ""}})


async def on_concert_changed(concert: dict) -> None:
    """Annulation ou changement des artistes programmés : les accès devenus injustifiés sont retirés."""
    if not await db.guso_requests.find_one({"concert_id": concert["id"], "status": {"$in": ACTIVE}}, {"_id": 1}):
        return
    if concert.get("status") == "cancelled":
        await on_concert_cancelled(concert["id"])
        return
    valid = {m["musician_id"] for b in await _candidates(concert) for m in b["members"]}
    async for r in db.guso_requests.find({"concert_id": concert["id"], "external": {"$ne": True}, "status": {"$in": ACTIVE}}, {"_id": 0}):
        if r["musician_id"] in valid:
            continue
        await db.guso_requests.update_one({"id": r["id"]}, {"$set": {"status": "removed", "removed_at": _now()}, "$unset": {"snapshot_enc": ""}})
        if r["status"] != "not_sent":
            await _notify(r["user_id"], "guso_request_removed", "Demande GUSO retirée",
                          f"Vous ne figurez plus sur la prestation du {_fr(r['concert_date'])} chez {r.get('venue_name')} : la demande GUSO est close.",
                          "/musician?tab=profile", r["id"])
