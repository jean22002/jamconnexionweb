"""Build 324y — fiche technique des projets (groupe, Solo, DJ…) : envoyée à l'établissement uniquement sur sa demande, après accord du musicien."""
import base64
import html
import logging
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from urllib.parse import quote

from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

from routes.bands import _resolve_band
from utils import get_current_user
from utils.band_admin import is_band_admin
from utils.db import db
from utils.email import send_email
from utils.storage import get_object, upload_document

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Tech sheets"])
MAX_SIZE = 5 * 1024 * 1024
ALLOWED = {
    "application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png",
    "application/msword": "doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}
COLLECTIONS = {"concert": "concerts", "jams": "jams", "karaoke": "karaoke", "spectacle": "spectacle"}
KIND_LABEL = {"concert": "concert", "jams": "bœuf", "karaoke": "karaoké", "spectacle": "spectacle"}


def _keys(band: dict) -> list[str]:
    return [k for k in {band.get("id"), band.get("band_id")} if k]


def _meta(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {k: doc.get(k) for k in ("filename", "size", "content_type", "updated_at")}


async def _admin_band(band_id: str, user: dict):
    musician, band = await _resolve_band(band_id)
    if not musician or not band:
        raise HTTPException(status_code=404, detail="Projet introuvable — enregistrez d'abord le projet")
    if musician.get("user_id") != user["id"] or not await is_band_admin(db, musician, band, user["id"]):
        raise HTTPException(status_code=403, detail="Seul l'administrateur du projet peut gérer sa fiche technique")
    return musician, band


async def _sheet_for(musician_id: str, band: dict | None) -> dict | None:
    if band:
        doc = await db.tech_sheets.find_one({"band_keys": {"$in": _keys(band)}}, {"_id": 0})
        if doc:
            return doc
        return await db.tech_sheets.find_one({"leader_musician_id": musician_id, "band_name": (band.get("name") or "").strip()}, {"_id": 0})
    return None


@router.get("/tech-sheets/band/{band_id}")
async def get_sheet(band_id: str, user: dict = Depends(get_current_user)):
    musician, band = await _admin_band(band_id, user)
    return {"tech_sheet": _meta(await _sheet_for(musician["id"], band))}


@router.post("/tech-sheets/band/{band_id}")
async def upload_sheet(band_id: str, file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    musician, band = await _admin_band(band_id, user)
    ctype = (file.content_type or "").lower()
    if ctype not in ALLOWED:
        raise HTTPException(status_code=422, detail="Format accepté : PDF, Word, JPG ou PNG")
    data = await file.read()
    if len(data) > MAX_SIZE:
        raise HTTPException(status_code=413, detail="Fichier trop lourd : 5 Mo maximum")
    if not data:
        raise HTTPException(status_code=422, detail="Fichier vide")
    stored = upload_document(data, musician["id"], file.filename or f"fiche-technique.{ALLOWED[ctype]}", ctype, folder="tech-sheets")
    doc = {
        "band_keys": _keys(band), "leader_musician_id": musician["id"], "band_name": (band.get("name") or "").strip(),
        "band_type": band.get("band_type"), "path": stored["path"], "filename": file.filename or "fiche-technique",
        "content_type": ctype, "size": len(data), "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    existing = await _sheet_for(musician["id"], band)
    if existing:
        await db.tech_sheets.update_one({"id": existing["id"]}, {"$set": doc})
    else:
        await db.tech_sheets.insert_one({"id": str(uuid.uuid4()), **doc})
    return {"tech_sheet": _meta(doc)}


@router.delete("/tech-sheets/band/{band_id}")
async def delete_sheet(band_id: str, user: dict = Depends(get_current_user)):
    musician, band = await _admin_band(band_id, user)
    existing = await _sheet_for(musician["id"], band)
    if existing:
        await db.tech_sheets.delete_one({"id": existing["id"]})
    return {"ok": True}


@router.get("/tech-sheets/band/{band_id}/file")
async def download_own(band_id: str, user: dict = Depends(get_current_user)):
    musician, band = await _admin_band(band_id, user)
    doc = await _sheet_for(musician["id"], band)
    if not doc:
        raise HTTPException(status_code=404, detail="Aucune fiche technique")
    data, _ = get_object(doc["path"])
    return Response(content=data, media_type=doc["content_type"],
                    headers={"Content-Disposition": _disposition(doc["filename"])})


def _disposition(name: str) -> str:
    ascii_name = name.encode("ascii", "ignore").decode().replace('"', "") or "fiche-technique"
    return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}"


class RequestIn(BaseModel):
    kind: str
    event_id: str
    performer_ref: str


async def _performer(kind: str, event: dict, ref: str):
    """Retourne (musicien administrateur, projet, nom affiché) du projet intégré à l'événement."""
    if kind == "concert":
        entry = next((b for b in event.get("bands") or [] if ref in (b.get("id"), b.get("band_id"))), None)
        if not entry:
            raise HTTPException(status_code=404, detail="Ce projet ne fait pas partie de l'événement")
        musician, band = await _resolve_band(entry.get("id") or entry.get("band_id"))
        if not musician and entry.get("musician_id"):
            musician = await db.musicians.find_one({"id": entry["musician_id"]}, {"_id": 0})
            band = next((b for b in (musician or {}).get("bands", []) if (b.get("name") or "").strip() == (entry.get("name") or "").strip()), None)
        if not musician:
            raise HTTPException(status_code=422, detail="Ce groupe n'est pas inscrit sur Jam Connexion")
        return musician, band, (entry.get("name") or "").strip()
    if event.get("organizer_type") != "host" or event.get("jam_host_musician_id") != ref or event.get("jam_host_status") != "accepted":
        raise HTTPException(status_code=422, detail="L'artiste doit d'abord avoir accepté l'événement")
    musician = await db.musicians.find_one({"id": ref}, {"_id": 0})
    if not musician:
        raise HTTPException(status_code=404, detail="Artiste introuvable")
    bands = musician.get("bands") or []
    band = next((b for b in bands if b.get("band_type") == "Solo"), None) or (bands[0] if bands else None)
    return musician, band, event.get("jam_host_name") or musician.get("pseudo") or musician.get("name") or "Artiste"


def _email(title: str, lines: list[str], button: tuple[str, str] | None = None) -> str:
    from utils.venue_welcome import _p, _button, _wrap, ASSETS_BASE
    body = "".join(_p(l) for l in lines) + (_button(*button) if button else "") + _p("À très bientôt,<br><strong>L’équipe Jamconnexion</strong>")
    return _wrap(title, title, body, f"{ASSETS_BASE}/email/logo-jamconnexion.png")


@router.post("/tech-sheet-requests")
async def request_sheet(body: RequestIn, user: dict = Depends(get_current_user)):
    coll = COLLECTIONS.get(body.kind)
    if not coll:
        raise HTTPException(status_code=422, detail="Type d'événement inconnu")
    venue = await db.venues.find_one({"user_id": user["id"]}, {"_id": 0, "id": 1, "name": 1})
    event = await db[coll].find_one({"id": body.event_id}, {"_id": 0})
    if not venue or not event or event.get("venue_id") != venue["id"]:
        raise HTTPException(status_code=403, detail="Seul l'établissement de l'événement peut demander la fiche technique")
    musician, band, name = await _performer(body.kind, event, body.performer_ref)
    q = {"event_id": body.event_id, "performer_ref": body.performer_ref}
    recent = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    existing = await db.tech_sheet_requests.find_one(q, {"_id": 0}, sort=[("created_at", -1)])
    if existing and ((existing.get("sent_at") or existing["created_at"]) > recent):
        return _req_out(existing)
    target = await db.users.find_one({"id": musician.get("user_id")}, {"_id": 0, "email": 1})
    if not target or not target.get("email"):
        raise HTTPException(status_code=422, detail="Impossible de joindre l'administrateur du projet")
    req = {
        "id": str(uuid.uuid4()), "token": secrets.token_urlsafe(24), "kind": body.kind, "event_id": body.event_id,
        "performer_ref": body.performer_ref, "performer_name": name, "venue_id": venue["id"], "venue_user_id": user["id"],
        "venue_name": venue.get("name") or "L'établissement", "musician_id": musician["id"],
        "band_keys": _keys(band) if band else [], "band_name": (band or {}).get("name", name).strip(),
        "event_date": event.get("date"), "status": "pending", "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.tech_sheet_requests.insert_one(dict(req))
    url = f"{os.environ['APP_URL'].rstrip('/')}/api/tech-sheet-requests/{req['id']}/approve?t={req['token']}"
    date = _fr_date(event.get("date"))
    has_sheet = bool(await _sheet_for(musician["id"], band))
    lines = [
        "Bonjour,",
        f"<strong>{html.escape(req['venue_name'])}</strong> demande la fiche technique de <strong>{html.escape(name)}</strong> pour le {KIND_LABEL[body.kind]} du <strong>{date}</strong>.",
        "En cliquant sur le bouton ci-dessous, votre fiche technique sera envoyée automatiquement par email à l'établissement." if has_sheet
        else "⚠️ Aucune fiche technique n'est encore enregistrée pour ce projet : ajoutez-la dans votre projet (Mon profil › Groupes / Projet Solo), puis cliquez sur le bouton ci-dessous.",
    ]
    await send_email(target["email"], f"📄 {req['venue_name']} demande votre fiche technique",
                     _email("Demande de fiche technique", lines, ("Envoyer ma fiche technique", url)))
    return _req_out(req)


def _fr_date(d: str | None) -> str:
    try:
        return datetime.strptime(d[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:  # noqa: BLE001
        return d or ""


def _req_out(r: dict) -> dict:
    return {k: r.get(k) for k in ("id", "kind", "event_id", "performer_ref", "performer_name", "status", "created_at", "sent_at")}


@router.get("/venues/me/tech-sheet-requests")
async def venue_requests(user: dict = Depends(get_current_user)):
    rows = await db.tech_sheet_requests.find({"venue_user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return [_req_out(r) for r in rows]


def _page(msg: str) -> HTMLResponse:
    return HTMLResponse(
        "<div style='font-family:Arial,sans-serif;max-width:520px;margin:60px auto;padding:24px;text-align:center'>"
        f"<h2 style='color:#a21caf'>🎶 Jam Connexion</h2><p style='font-size:16px;line-height:1.6'>{msg}</p></div>")


@router.get("/tech-sheet-requests/{request_id}/approve")
async def approve_page(request_id: str, t: str = ""):
    """Page de confirmation : rien n'est envoyé tant que le musicien n'a pas cliqué (évite les pré-ouvertures des antivirus)."""
    req = await db.tech_sheet_requests.find_one({"id": request_id}, {"_id": 0})
    if not req or not t or not secrets.compare_digest(req["token"], t):
        return _page("Ce lien n'est pas valide.")
    if req["status"] == "sent":
        return _page("✅ Votre fiche technique a déjà été envoyée à l'établissement.")
    return _page(
        f"<strong>{html.escape(req['venue_name'])}</strong> demande la fiche technique de <strong>{html.escape(req['performer_name'])}</strong>."
        f"<form method='post' action='' style='margin-top:24px'><input type='hidden' name='t' value='{html.escape(t)}'/>"
        "<button type='submit' style='background:#a21caf;color:#fff;border:none;border-radius:999px;padding:14px 28px;font-size:16px;cursor:pointer'>"
        "Envoyer ma fiche technique à l'établissement</button></form>")


@router.post("/tech-sheet-requests/{request_id}/approve")
async def approve(request_id: str, request: Request):
    t = (await request.form()).get("t") or ""
    req = await db.tech_sheet_requests.find_one({"id": request_id}, {"_id": 0})
    if not req or not t or not secrets.compare_digest(req["token"], str(t)):
        return _page("Ce lien n'est pas valide.")
    if req["status"] == "sent":
        return _page("✅ Votre fiche technique a déjà été envoyée à l'établissement.")
    band = {"id": req["band_keys"][0] if req["band_keys"] else None, "band_id": req["band_keys"][-1] if req["band_keys"] else None, "name": req["band_name"]}
    sheet = await _sheet_for(req["musician_id"], band)
    if not sheet:
        return _page("⚠️ Aucune fiche technique n'est enregistrée pour ce projet.<br>Ajoutez-la dans votre projet sur Jam Connexion (5 Mo maximum), puis cliquez à nouveau sur le bouton de l'email.")
    venue_user = await db.users.find_one({"id": req["venue_user_id"]}, {"_id": 0, "email": 1})
    if not venue_user or not venue_user.get("email"):
        return _page("L'établissement n'a pas d'adresse email valide. Contactez contactjamconnexion@gmail.com.")
    data, _ = get_object(sheet["path"])
    ok = await send_email(
        venue_user["email"], f"📄 Fiche technique de {req['performer_name']}",
        _email("Fiche technique reçue", [
            "Bonjour,",
            f"Vous trouverez en pièce jointe la fiche technique de <strong>{html.escape(req['performer_name'])}</strong> pour votre {KIND_LABEL.get(req['kind'], 'événement')} du <strong>{_fr_date(req.get('event_date'))}</strong>.",
        ]),
        attachments=[{"filename": sheet["filename"], "content": base64.b64encode(data).decode()}],
    )
    if not ok:
        return _page("L'envoi a échoué, merci de réessayer dans quelques minutes.")
    await db.tech_sheet_requests.update_one({"id": request_id}, {"$set": {"status": "sent", "sent_at": datetime.now(timezone.utc).isoformat()}})
    return _page(f"✅ Merci ! Votre fiche technique a été envoyée à <strong>{html.escape(req['venue_name'])}</strong>.")
