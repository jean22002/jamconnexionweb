"""Build 217 — Routes pour les plateaux musicaux.

Flow MVP :
- POST   /plateaus                           — créer (invite les membres)
- GET    /plateaus/my                        — mes plateaux (admin ou membre)
- GET    /plateaus/open                      — plateaux avec places vacantes (filtres)
- GET    /plateaus/{id}                      — détails
- PATCH  /plateaus/{id}                      — admin modifie
- DELETE /plateaus/{id}                      — admin supprime (notif aux membres)
- POST   /plateaus/{id}/invite               — admin invite plus de membres
- POST   /plateaus/{id}/respond              — membre invité accepte/refuse
- POST   /plateaus/{id}/request-join         — un extérieur propose son projet
- POST   /plateaus/{id}/respond-join-request — admin accepte/refuse une demande

Notifications persistées dans db.notifications (collection existante).
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone
import uuid
import logging

from utils import get_current_user
from utils.db import db
import re
from utils.notification_preferences import should_send_notification
from routes.push import send_push
from models.plateau import (
    PlateauCreateInput, PlateauUpdateInput, PlateauInviteInput,
    PlateauRespondInput, PlateauJoinRequestInput,
    PlateauMemberInput, now_iso,
)

logger = logging.getLogger(__name__)
from utils.blocks import ensure_not_blocked
router = APIRouter(prefix="/plateaus", tags=["plateaus"])


# ─── Helpers ────────────────────────────────────────────────────────────
async def _resolve_project(member_input: PlateauMemberInput) -> dict:
    """Construit un PlateauMember-like dict depuis un musician_id (+ band_id optionnel).

    Retourne un dict avec project_name, music_styles, photo, user_id.
    """
    musician = await db.musicians.find_one(
        {"id": member_input.musician_id}, {"_id": 0}
    )
    if not musician:
        raise HTTPException(
            status_code=404,
            detail=f"Musicien {member_input.musician_id} introuvable",
        )

    user_id = musician.get("user_id")
    kind = member_input.project_kind
    band_id = member_input.band_id

    if kind == "band" and band_id:
        bands = musician.get("bands") or []
        band = next((b for b in bands if b.get("id") == band_id or b.get("band_id") == band_id), None)
        if not band:
            raise HTTPException(
                status_code=404,
                detail=f"Groupe {band_id} introuvable sur le musicien",
            )
        from utils.band_admin import is_band_admin, NOT_ADMIN_APPLY
        if not await is_band_admin(db, musician, band, user_id):
            raise HTTPException(status_code=403, detail=NOT_ADMIN_APPLY)
        project_name = band.get("name") or musician.get("pseudo") or "Groupe"
        music_styles = band.get("music_styles") or []
        photo = band.get("photo") or musician.get("profile_image")
    else:
        # Solo / projet principal du musicien
        project_name = musician.get("pseudo") or musician.get("stage_name") or "Musicien"
        music_styles = musician.get("music_styles") or []
        photo = musician.get("profile_image")

    return {
        "user_id": user_id,
        "musician_id": member_input.musician_id,
        "project_kind": kind,
        "band_id": band_id,
        "project_name": project_name,
        "music_styles": music_styles if isinstance(music_styles, list) else [],
        "photo": photo,
    }


async def _notify(user_id: str, notif_type: str, title: str, message: str, data: dict, link: Optional[str] = None):
    """Insère une notification dans db.notifications (collection existante)."""
    try:
        doc = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "type": notif_type,
            "title": title,
            "message": message,
            "data": data,
            # Build 218 — link cliquable (frontend route) pour "Clic notif → bon onglet"
            "link": link or data.get("link"),
            "read": False,
            "created_at": now_iso(),
        }
        await db.notifications.insert_one(doc)
    except Exception as e:
        logger.warning(f"Failed to persist notification: {e}")
        return
    await _push(user_id, notif_type, title, message, data, doc["id"])


async def _push(user_id: str, notif_type: str, title: str, message: str, data: dict, notif_id: str):
    """Build 227 — push SuprSend (respecte les préférences musicien)."""
    pref_key = "new_messages" if notif_type == "plateau_group_chat_created" else "plateaus"
    try:
        if not await should_send_notification(user_id, pref_key, "musician"):
            return
        push_data = {"title": title, "message": message, "type": notif_type}
        for k in ("plateau_id", "conversation_id", "join_request_id", "concert_id"):
            if data.get(k):
                push_data[k] = data[k]
        if notif_type == "plateau_group_chat_created" and data.get("conversation_id"):
            push_data["deeplink"] = f"jamconnexion:///messages/{data['conversation_id']}"
        elif data.get("plateau_id") and notif_type != "plateau_deleted":
            push_data["deeplink"] = f"jamconnexion:///plateaus/{data['plateau_id']}"
        if push_data.get("deeplink"):
            push_data["action_url"] = push_data["deeplink"].replace("jamconnexion://", "")
        await send_push(recipients=[user_id], data=push_data, idempotency_key=f"plateau-{notif_id}")
    except Exception as e:
        logger.warning(f"Push failed ({notif_type}): {e}")


def _plateau_link(plateau_id: str) -> str:
    """Deep link vers l'onglet Plateaux du dashboard musicien, plateau pré-ouvert."""
    return f"/musician?tab=plateaus&plateau_id={plateau_id}"


def plateau_conversation_id(plateau_id: str) -> str:
    return f"conv_plateau_{plateau_id[:12]}"


async def ensure_plateau_conversation(plateau: dict, notify: bool = True) -> Optional[str]:
    """Build 218/227 — Conversation de groupe (type="plateau_group") idempotente.

    Crée la conv si absente (+ notif), sinon ajoute les membres acceptés manquants.
    """
    members_accepted = [m for m in plateau.get("members", []) if m.get("status") == "accepted" and m.get("user_id")]
    if len(members_accepted) < 2:
        return None

    conv_id = plateau_conversation_id(plateau["id"])
    existing = await db.conversations.find_one(
        {"$or": [{"id": conv_id}, {"type": "plateau_group", "plateau_id": plateau["id"]}]}, {"_id": 0}
    )

    def _participant(m):
        return {
            "user_id": m["user_id"],
            "role": "musician",
            "name": m.get("project_name", "Musicien"),
            "avatar": m.get("photo"),
            "last_read_at": None,
        }

    if existing:
        known = {p.get("user_id") for p in existing.get("participants", [])}
        missing = [m for m in members_accepted if m["user_id"] not in known]
        if missing:
            await db.conversations.update_one(
                {"id": existing["id"]},
                {
                    "$push": {"participants": {"$each": [_participant(m) for m in missing]}},
                    "$set": {f"unread_count.{m['user_id']}": 0 for m in missing},
                },
            )
        return existing["id"]

    now = datetime.now(timezone.utc)
    seen = set()
    participants = []
    for m in members_accepted:
        if m["user_id"] in seen:
            continue
        seen.add(m["user_id"])
        participants.append(_participant(m))
    await db.conversations.insert_one({
        "id": conv_id,
        "type": "plateau_group",
        "plateau_id": plateau["id"],
        "name": plateau.get("title", "Plateau"),
        "participants": participants,
        "last_message": None,
        "unread_count": {p["user_id"]: 0 for p in participants},
        "created_at": now,
        "updated_at": now,
    })

    if notify:
        for p in participants:
            await _notify(
                user_id=p["user_id"],
                notif_type="plateau_group_chat_created",
                title="💬 Discussion de groupe du plateau",
                message=f'La discussion du plateau "{plateau.get("title", "Plateau")}" est ouverte',
                data={"plateau_id": plateau["id"], "conversation_id": conv_id},
                link=_plateau_link(plateau["id"]),
            )
    return conv_id


async def backfill_plateau_conversations() -> int:
    """Build 227 — Migration idempotente : chat de groupe pour les plateaux actifs qui n'en ont pas."""
    created = 0
    async for p in db.plateaus.find({"status": "active"}, {"_id": 0}):
        had = await db.conversations.find_one({"id": plateau_conversation_id(p["id"])}, {"_id": 0, "id": 1})
        if await ensure_plateau_conversation(p) and not had:
            created += 1
    return created


async def get_active_plateau_or_400(plateau_id: str) -> dict:
    plateau = await db.plateaus.find_one({"id": plateau_id}, {"_id": 0})
    if not plateau:
        raise HTTPException(status_code=404, detail="Plateau introuvable")
    if plateau.get("status") != "active":
        raise HTTPException(status_code=400, detail="Le plateau doit être complet (active) pour être programmé")
    return plateau


async def book_plateau_concert(concert: dict, venue: dict, plateau: dict, notify: bool = True):
    """Build 229 — concert rattaché à un plateau : plannings membres + notif/push + message chat groupe."""
    # Idempotent : 1 seule programmation (notifs / chat) par couple concert ↔ plateau
    res = await db.concerts.update_one(
        {"id": concert["id"], "plateau_booked_ids": {"$ne": plateau["id"]}},
        {"$addToSet": {"plateau_booked_ids": plateau["id"]}},
    )
    if res.modified_count == 0:
        return
    accepted = [m for m in plateau.get("members", []) if m.get("status") == "accepted"]
    band_ids = [m["band_id"] for m in accepted if m.get("project_kind") == "band" and m.get("band_id")]
    if band_ids:
        await db.concerts.update_one({"id": concert["id"]}, {"$addToSet": {"band_ids": {"$each": band_ids}}})

    title = concert.get("title") or f'Plateau "{plateau.get("title")}" chez {venue.get("name")}'
    for m in accepted:
        if m.get("project_kind") == "band" and m.get("band_id"):
            continue
        entry = {
            "id": concert["id"],
            "venue_name": venue.get("name"),
            "venue_id": venue.get("id"),
            "city": venue.get("city", ""),
            "date": concert.get("date"),
            "start_time": concert.get("start_time"),
            "end_time": concert.get("end_time"),
            "title": title,
            "band_name": m.get("project_name"),
            "plateau_id": plateau["id"],
            "plateau_title": plateau.get("title"),
            "is_guso": concert.get("is_guso", False),
            "payment_status": concert.get("payment_status", "pending"),
            "formation_type": "Solo",
            "source": "plateau_concert",
        }
        await db.musicians.update_one(
            {"id": m["musician_id"], "concerts.id": {"$ne": concert["id"]}},
            {"$push": {"concerts": entry}},
        )

    if not notify:
        return
    when = f'{concert.get("date")} {concert.get("start_time") or ""}'.strip()
    notified = set()
    for m in accepted:
        if m["user_id"] in notified:
            continue
        notified.add(m["user_id"])
        await _notify(
            user_id=m["user_id"],
            notif_type="plateau_concert_booked",
            title="📅 Concert programmé pour votre plateau !",
            message=f'{venue.get("name")} a programmé le plateau "{plateau.get("title")}" le {when}',
            data={"plateau_id": plateau["id"], "concert_id": concert["id"]},
            link=_plateau_link(plateau["id"]),
        )

    try:
        conv_id = await ensure_plateau_conversation(plateau)
        if conv_id:
            from routes.chat import send_message_internal
            from websocket import emit_to_conversation
            msg = await send_message_internal(
                db=db,
                conversation_id=conv_id,
                sender_id="system",
                sender_name="Jam Connexion",
                sender_avatar=None,
                content=f'📅 Concert confirmé : {venue.get("name")} — {when}',
                msg_type="system",
            )
            conv = await db.conversations.find_one({"id": conv_id}, {"_id": 0, "id": 1, "participants": 1})
            if conv:
                await emit_to_conversation(conv, "new_message", msg)
    except Exception as e:
        logger.warning(f"Plateau chat system message failed: {e}")


async def purge_concert_copies(concert_ids: List[str]) -> None:
    """Build 237 — retire les copies d'un concert supprimé des plannings musiciens."""
    ids = [c for c in concert_ids if c]
    if not ids:
        return
    await db.musicians.update_many({"concerts.id": {"$in": ids}}, {"$pull": {"concerts": {"id": {"$in": ids}}}})
    await db.musicians.update_many(
        {"upcoming_concerts.id": {"$in": ids}}, {"$pull": {"upcoming_concerts": {"id": {"$in": ids}}}}
    )


async def backfill_orphan_plateau_concert_copies() -> int:
    """Build 237 — Migration idempotente : copies plateau_concert dont le concert n'existe plus."""
    copy_ids = await db.musicians.distinct("concerts.id", {"concerts.source": "plateau_concert"})
    if not copy_ids:
        return 0
    existing = set(await db.concerts.distinct("id", {"id": {"$in": copy_ids}}))
    orphans = [i for i in copy_ids if i not in existing]
    if orphans:
        await db.musicians.update_many(
            {"concerts.id": {"$in": orphans}},
            {"$pull": {"concerts": {"id": {"$in": orphans}, "source": "plateau_concert"}}},
        )
    return len(orphans)


async def notify_plateau_application_response(app: dict, slot: dict, venue: dict, accepted: bool) -> None:
    """Build 237 — notif + push application_response à l'admin du plateau."""
    plateau = await db.plateaus.find_one({"id": app.get("plateau_id")}, {"_id": 0, "id": 1, "title": 1, "admin_user_id": 1})
    if not plateau:
        return
    status = "accepted" if accepted else "rejected"
    title = "🎉 Plateau accepté !" if accepted else "Candidature plateau non retenue"
    message = (
        f'{venue.get("name")} a accepté le plateau "{plateau.get("title")}" pour le {slot.get("date")}'
        if accepted else
        f'{venue.get("name")} n\'a pas retenu le plateau "{plateau.get("title")}" pour le {slot.get("date")}'
    )
    data = {
        "plateau_id": plateau["id"], "application_id": app["id"], "status": status,
        "planning_slot_id": slot.get("id"), "venue_id": venue.get("id"), "date": slot.get("date"),
    }
    doc_id = str(uuid.uuid4())
    await db.notifications.insert_one({
        "id": doc_id, "user_id": plateau["admin_user_id"], "type": "application_response",
        "title": title, "message": message, "link": _plateau_link(plateau["id"]), "data": data,
        "read": False, "created_at": now_iso(),
    })
    try:
        if not await should_send_notification(plateau["admin_user_id"], "application_response", "musician"):
            return
        await send_push(
            recipients=[plateau["admin_user_id"]],
            data={
                "title": title, "message": message, "type": "application_response",
                **data,
                "deeplink": f"jamconnexion:///plateaus/{plateau['id']}",
                "action_url": f"/plateaus/{plateau['id']}",
            },
            idempotency_key=f"plateau-app-{status}-{app['id']}",
        )
    except Exception as e:
        logger.warning(f"Push failed (plateau application_response): {e}")


def _recompute_status(plateau: dict) -> str:
    """Recalcule le statut global :
    - pending   : au moins un membre pending (pas encore répondu)
    - active    : tous les membres ont accepté ET pas de places vacantes
    - incomplete: tous les membres ont accepté MAIS place(s) libre(s) → visible dans /open
    """
    members = plateau.get("members", [])
    non_rejected = [m for m in members if m.get("status") != "rejected"]
    if any(m.get("status") == "pending" for m in non_rejected):
        return "pending"
    accepted = len([m for m in non_rejected if m.get("status") == "accepted"])
    if accepted >= plateau.get("max_members", 4):
        return "active"
    return "incomplete"


async def _get_plateau_or_404(plateau_id: str) -> dict:
    plateau = await db.plateaus.find_one({"id": plateau_id}, {"_id": 0})
    if not plateau:
        raise HTTPException(status_code=404, detail="Plateau introuvable")
    return plateau


def _require_admin(plateau: dict, user_id: str):
    if plateau.get("admin_user_id") != user_id:
        raise HTTPException(status_code=403, detail="Seul l'administrateur du plateau peut effectuer cette action")


# ─── Endpoints ──────────────────────────────────────────────────────────
@router.post("")
async def create_plateau(payload: PlateauCreateInput, current_user: dict = Depends(get_current_user)):
    """Créer un plateau. L'auteur devient admin. Les membres invités reçoivent une notification."""
    if current_user.get("role") != "musician":
        raise HTTPException(status_code=403, detail="Réservé aux musiciens")

    admin_musician = await db.musicians.find_one(
        {"user_id": current_user["id"]}, {"_id": 0}
    )
    if not admin_musician:
        raise HTTPException(status_code=404, detail="Profil musicien introuvable")

    if len(payload.invited_members) < 1:
        raise HTTPException(
            status_code=400,
            detail="Un plateau nécessite au moins 1 membre invité (vous êtes l'admin, et au moins 1 autre projet)",
        )
    if len(payload.invited_members) >= payload.max_members:
        raise HTTPException(
            status_code=400,
            detail="Le nombre d'invités doit être inférieur à max_members (vous comptez comme 1 membre)",
        )

    # L'admin est automatiquement accepté comme premier membre (Build 229 : solo OU un de ses groupes)
    ap = payload.admin_project
    if ap and ap.project_kind == "band":
        if not ap.band_id:
            raise HTTPException(status_code=400, detail="band_id requis pour un projet de type groupe")
        try:
            resolved_admin = await _resolve_project(PlateauMemberInput(
                musician_id=admin_musician["id"], project_kind="band", band_id=ap.band_id,
            ))
        except HTTPException:
            raise HTTPException(status_code=403, detail="Ce groupe ne vous appartient pas")
    else:
        resolved_admin = await _resolve_project(PlateauMemberInput(
            musician_id=admin_musician["id"], project_kind="solo", band_id=None,
        ))
    admin_member = {
        **resolved_admin,
        "user_id": current_user["id"],
        "status": "accepted",
        "invited_at": now_iso(),
        "responded_at": now_iso(),
    }

    # Résout chaque projet invité → doc PlateauMember
    now = now_iso()
    seen_keys = {(admin_musician["id"], admin_member.get("band_id"))}
    members = [admin_member]
    for mi in payload.invited_members:
        key = (mi.musician_id, mi.band_id)
        if key in seen_keys:
            raise HTTPException(status_code=400, detail="Doublon dans les projets invités")
        seen_keys.add(key)
        resolved = await _resolve_project(mi)
        await ensure_not_blocked(db, current_user["id"], resolved.get("user_id"))  # Build 303
        members.append({
            **resolved,
            "status": "pending",
            "invited_at": now,
            "responded_at": None,
        })

    plateau_doc = {
        "id": str(uuid.uuid4()),
        "admin_user_id": current_user["id"],
        "admin_musician_id": admin_musician["id"],
        "admin_name": (resolved_admin.get("project_name") if ap and ap.project_kind == "band" else None) or admin_musician.get("pseudo") or "Admin",
        "title": payload.title,
        "description": payload.description or "",
        "max_members": payload.max_members,
        "members": members,
        "status": "pending",
        "country": admin_musician.get("country"),
        "region": admin_musician.get("region"),
        "department": admin_musician.get("department"),
        "city": admin_musician.get("city"),
        "created_at": now,
        "updated_at": now,
    }
    plateau_doc["status"] = _recompute_status(plateau_doc)

    await db.plateaus.insert_one(plateau_doc)

    # Notifier chaque invité
    for m in members:
        if m["status"] == "pending":
            await _notify(
                user_id=m["user_id"],
                notif_type="plateau_invitation",
                title="🎸 Invitation à un plateau",
                message=f'{admin_member["project_name"]} vous invite au plateau "{payload.title}"',
                data={"plateau_id": plateau_doc["id"], "musician_id": m["musician_id"]},
                link=_plateau_link(plateau_doc["id"]),
            )

    plateau_doc.pop("_id", None)
    return plateau_doc


@router.get("/my")
async def my_plateaus(current_user: dict = Depends(get_current_user)):
    """Plateaux où je suis admin OU membre."""
    cursor = db.plateaus.find(
        {"$or": [
            {"admin_user_id": current_user["id"]},
            {"members.user_id": current_user["id"]},
        ]},
        {"_id": 0},
    ).sort("created_at", -1)
    return [p async for p in cursor]


@router.get("/open")
async def open_plateaus(
    country: Optional[str] = None,
    region: Optional[str] = None,
    department: Optional[str] = None,
    music_style: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    """Plateaux avec places vacantes (status=incomplete) + filtres optionnels."""
    query = {"status": "incomplete"}
    if country:
        query["country"] = country
    if region:
        query["region"] = region
    if department:
        query["department"] = department
    if music_style:
        query["members.music_styles"] = music_style

    cursor = db.plateaus.find(query, {"_id": 0}).sort("created_at", -1)
    results = []
    async for p in cursor:
        # Compte places vacantes pour l'UI
        accepted = len([m for m in p.get("members", []) if m.get("status") == "accepted"])
        p["vacant_slots"] = max(p.get("max_members", 4) - accepted, 0)
        results.append(p)
    return results


@router.get("/browse")
async def browse_plateaus(
    status: str = "active",
    q: Optional[str] = None,
    music_style: Optional[str] = None,
    region: Optional[str] = None,
    department: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    """Build 229 — Recherche de plateaux (venues + musiciens). 50 max, tri updated_at desc."""
    if current_user.get("role") not in ("venue", "musician"):
        raise HTTPException(status_code=403, detail="Réservé aux établissements et musiciens")
    query = {"status": status} if status and status != "all" else {}
    if q and q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"title": rx}, {"members.project_name": rx}]
    if music_style:
        query["members.music_styles"] = {"$regex": f"^{re.escape(music_style)}$", "$options": "i"}
    if region:
        query["region"] = region
    if department:
        query["department"] = department

    results = []
    async for p in db.plateaus.find(query, {"_id": 0}).sort("updated_at", -1).limit(50):
        accepted = len([m for m in p.get("members", []) if m.get("status") == "accepted"])
        p["vacant_slots"] = max(p.get("max_members", 4) - accepted, 0)
        p["conversation_id"] = plateau_conversation_id(p["id"]) if p.get("status") == "active" else None
        results.append(p)
    return results


@router.get("/{plateau_id}")
async def get_plateau(plateau_id: str, current_user: dict = Depends(get_current_user)):
    plateau = await _get_plateau_or_404(plateau_id)
    accepted = len([m for m in plateau.get("members", []) if m.get("status") == "accepted"])
    plateau["vacant_slots"] = max(plateau.get("max_members", 4) - accepted, 0)
    plateau["conversation_id"] = (
        await ensure_plateau_conversation(plateau) if plateau.get("status") == "active" else None
    )
    return plateau


@router.patch("/{plateau_id}")
async def update_plateau(plateau_id: str, payload: PlateauUpdateInput, current_user: dict = Depends(get_current_user)):
    plateau = await _get_plateau_or_404(plateau_id)
    _require_admin(plateau, current_user["id"])

    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="Aucun champ à modifier")
    updates["updated_at"] = now_iso()

    await db.plateaus.update_one({"id": plateau_id}, {"$set": updates})

    # Notifier membres accepted
    accepted_members = [m for m in plateau.get("members", []) if m.get("status") == "accepted" and m.get("user_id") != current_user["id"]]
    for m in accepted_members:
        await _notify(
            user_id=m["user_id"],
            notif_type="plateau_updated",
            title="🎸 Plateau mis à jour",
            message=f'Le plateau "{plateau["title"]}" a été modifié par l\'admin',
            data={"plateau_id": plateau_id},
            link=_plateau_link(plateau_id),
        )

    updated = await db.plateaus.find_one({"id": plateau_id}, {"_id": 0})
    return updated


@router.delete("/{plateau_id}")
async def delete_plateau(plateau_id: str, current_user: dict = Depends(get_current_user)):
    plateau = await _get_plateau_or_404(plateau_id)
    _require_admin(plateau, current_user["id"])

    await db.plateaus.delete_one({"id": plateau_id})

    # Notifier membres
    for m in plateau.get("members", []):
        if m.get("user_id") and m["user_id"] != current_user["id"]:
            await _notify(
                user_id=m["user_id"],
                notif_type="plateau_deleted",
                title="🎸 Plateau supprimé",
                message=f'Le plateau "{plateau["title"]}" a été supprimé',
                data={"plateau_id": plateau_id, "plateau_title": plateau["title"]},
            )
    return {"message": "Plateau supprimé"}


@router.post("/{plateau_id}/invite")
async def invite_members(plateau_id: str, payload: PlateauInviteInput, current_user: dict = Depends(get_current_user)):
    """Admin invite plus de projets (pour remplir les places vacantes)."""
    plateau = await _get_plateau_or_404(plateau_id)
    _require_admin(plateau, current_user["id"])

    members = plateau.get("members", [])
    accepted_count = len([m for m in members if m.get("status") == "accepted"])
    pending_count = len([m for m in members if m.get("status") == "pending"])
    free_slots = plateau.get("max_members", 4) - accepted_count - pending_count
    if free_slots <= 0:
        raise HTTPException(status_code=400, detail="Aucune place disponible")
    if len(payload.members) > free_slots:
        raise HTTPException(status_code=400, detail=f"Trop d'invités : {free_slots} place(s) libre(s)")

    now = now_iso()
    added = []
    existing_keys = {(m.get("musician_id"), m.get("band_id")) for m in members}
    for mi in payload.members:
        if (mi.musician_id, mi.band_id) in existing_keys:
            continue  # évite les doublons silencieusement
        resolved = await _resolve_project(mi)
        await ensure_not_blocked(db, current_user["id"], resolved.get("user_id"))  # Build 303
        new_member = {
            **resolved,
            "status": "pending",
            "invited_at": now,
            "responded_at": None,
        }
        members.append(new_member)
        added.append(new_member)

    if not added:
        raise HTTPException(status_code=400, detail="Tous les invités sont déjà dans le plateau")

    plateau["members"] = members
    plateau["status"] = _recompute_status(plateau)
    plateau["updated_at"] = now
    await db.plateaus.update_one(
        {"id": plateau_id},
        {"$set": {"members": members, "status": plateau["status"], "updated_at": now}},
    )

    for m in added:
        await _notify(
            user_id=m["user_id"],
            notif_type="plateau_invitation",
            title="🎸 Invitation à un plateau",
            message=f'{plateau["admin_name"]} vous invite au plateau "{plateau["title"]}"',
            data={"plateau_id": plateau_id, "musician_id": m["musician_id"]},
            link=_plateau_link(plateau_id),
        )
    return plateau


@router.delete("/{plateau_id}/members/{musician_id}")
async def remove_member(plateau_id: str, musician_id: str, band_id: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """Build 295 — l'admin retire un membre (ou annule une invitation)."""
    plateau = await _get_plateau_or_404(plateau_id)
    _require_admin(plateau, current_user["id"])
    members = plateau.get("members", [])
    target = next((m for m in members if m.get("musician_id") == musician_id and (m.get("band_id") or None) == (band_id or None)), None)
    if not target:
        raise HTTPException(status_code=404, detail="Membre introuvable dans ce plateau")
    if target.get("user_id") == current_user["id"]:
        raise HTTPException(status_code=400, detail="L'admin ne peut pas se retirer : supprimez le plateau")
    members = [m for m in members if m is not target]
    plateau["members"] = members
    now = now_iso()
    new_status = _recompute_status(plateau)
    await db.plateaus.update_one({"id": plateau_id}, {"$set": {"members": members, "status": new_status, "updated_at": now}})
    if target.get("user_id"):
        await _notify(
            user_id=target["user_id"],
            notif_type="plateau_member_removed",
            title="🎸 Invitation annulée" if target.get("status") == "pending" else "🎸 Retiré d'un plateau",
            message=(f'L\'invitation de {target.get("project_name", "votre projet")} au plateau "{plateau["title"]}" a été annulée'
                     if target.get("status") == "pending"
                     else f'{target.get("project_name", "Votre projet")} a été retiré du plateau "{plateau["title"]}"'),
            data={"plateau_id": plateau_id},
        )
    return await db.plateaus.find_one({"id": plateau_id}, {"_id": 0})


@router.post("/{plateau_id}/respond")
async def respond_invitation(plateau_id: str, payload: PlateauRespondInput, current_user: dict = Depends(get_current_user)):
    """Un membre invité accepte ou refuse."""
    plateau = await _get_plateau_or_404(plateau_id)

    members = plateau.get("members", [])
    # Trouve le membre pending correspondant à l'utilisateur courant
    target = None
    for m in members:
        if m.get("user_id") == current_user["id"] and m.get("status") == "pending":
            if payload.musician_id and m.get("musician_id") != payload.musician_id:
                continue
            target = m
            break
    if not target:
        raise HTTPException(status_code=404, detail="Aucune invitation en attente pour vous")

    target["status"] = "accepted" if payload.accept else "rejected"
    target["responded_at"] = now_iso()

    new_status = _recompute_status(plateau)
    plateau["status"] = new_status
    plateau["updated_at"] = now_iso()

    await db.plateaus.update_one(
        {"id": plateau_id},
        {"$set": {"members": members, "status": new_status, "updated_at": plateau["updated_at"]}},
    )

    # Build 218 — Auto-crée la discussion de groupe si plateau devient "active"
    if new_status == "active":
        await ensure_plateau_conversation(plateau)

    # Notifier l'admin
    await _notify(
        user_id=plateau["admin_user_id"],
        notif_type="plateau_response",
        title="🎸 Réponse à votre plateau",
        message=f'{target["project_name"]} a {"accepté" if payload.accept else "refusé"} le plateau "{plateau["title"]}"',
        data={"plateau_id": plateau_id, "member": target},
        link=_plateau_link(plateau_id),
    )

    return {"message": "Réponse enregistrée", "plateau_status": new_status}


@router.post("/{plateau_id}/request-join")
async def request_join(plateau_id: str, payload: PlateauJoinRequestInput, current_user: dict = Depends(get_current_user)):
    """Un musicien extérieur propose son projet pour une place vacante."""
    if current_user.get("role") != "musician":
        raise HTTPException(status_code=403, detail="Réservé aux musiciens")

    plateau = await _get_plateau_or_404(plateau_id)
    if plateau.get("status") != "incomplete":
        raise HTTPException(status_code=400, detail="Ce plateau n'a plus de places vacantes")

    members = plateau.get("members", [])
    # Vérifie que le user n'est pas déjà membre
    if any(m.get("user_id") == current_user["id"] for m in members):
        raise HTTPException(status_code=400, detail="Vous êtes déjà membre de ce plateau")

    # Résout le projet proposé
    mi = PlateauMemberInput(**payload.model_dump())
    resolved = await _resolve_project(mi)
    await ensure_not_blocked(db, current_user["id"], plateau.get("admin_user_id"))  # Build 303
    if resolved["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Ce projet ne vous appartient pas")

    now = now_iso()
    join_request_doc = {
        "id": str(uuid.uuid4()),
        "plateau_id": plateau_id,
        **resolved,
        "status": "pending",
        "created_at": now,
    }
    await db.plateau_join_requests.insert_one(join_request_doc)

    await _notify(
        user_id=plateau["admin_user_id"],
        notif_type="plateau_join_request",
        title="🎸 Demande d'intégration à votre plateau",
        message=f'{resolved["project_name"]} veut rejoindre le plateau "{plateau["title"]}"',
        data={
            "plateau_id": plateau_id,
            "join_request_id": join_request_doc["id"],
            "requester": resolved,
        },
        link=_plateau_link(plateau_id),
    )
    return {"message": "Demande envoyée à l'admin", "join_request_id": join_request_doc["id"]}


async def _require_accepted_member(plateau_id: str, user_id: str) -> dict:
    plateau = await _get_plateau_or_404(plateau_id)
    if not any(m.get("user_id") == user_id and m.get("status") == "accepted" for m in plateau.get("members", [])):
        raise HTTPException(status_code=403, detail="Réservé aux membres du plateau")
    return plateau


async def _venues_map(venue_ids) -> dict:
    ids = list({v for v in venue_ids if v})
    if not ids:
        return {}
    return {v["id"]: v async for v in db.venues.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1, "city": 1})}


@router.get("/{plateau_id}/applications")
async def get_plateau_applications(plateau_id: str, current_user: dict = Depends(get_current_user)):
    """Build 237 — Candidatures du plateau (membres acceptés, admin inclus)."""
    await _require_accepted_member(plateau_id, current_user["id"])
    apps = await db.applications.find({"plateau_id": plateau_id}, {"_id": 0}).sort("created_at", -1).to_list(200)
    slot_ids = list({a.get("planning_slot_id") for a in apps if a.get("planning_slot_id")})
    slots = {s["id"]: s async for s in db.planning_slots.find({"id": {"$in": slot_ids}}, {"_id": 0})} if slot_ids else {}
    venues = await _venues_map(s.get("venue_id") for s in slots.values())
    result = []
    for a in apps:
        s = slots.get(a.get("planning_slot_id"))
        slot = None
        if s:
            v = venues.get(s.get("venue_id"), {})
            slot = {
                "date": s.get("date"), "time": s.get("time"), "start_time": s.get("start_time"),
                "title": s.get("title"), "venue_id": s.get("venue_id"),
                "venue_name": s.get("venue_name") or v.get("name"), "venue_city": s.get("venue_city") or v.get("city"),
            }
        result.append({
            "id": a["id"], "status": a.get("status", "pending"), "created_at": a.get("created_at"),
            "planning_slot_id": a.get("planning_slot_id"), "slot": slot,
        })
    return result


@router.get("/{plateau_id}/concerts")
async def get_plateau_concerts(plateau_id: str, upcoming: bool = False, current_user: dict = Depends(get_current_user)):
    """Build 237 — Concerts rattachés au plateau (membres acceptés + établissement organisateur)."""
    query = {"plateau_id": plateau_id}
    if current_user.get("role") == "venue":
        await _get_plateau_or_404(plateau_id)
        venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0, "id": 1})
        if not venue or not await db.concerts.find_one({"plateau_id": plateau_id, "venue_id": venue["id"]}, {"_id": 1}):
            raise HTTPException(status_code=403, detail="Accès refusé")
        query["venue_id"] = venue["id"]
    else:
        await _require_accepted_member(plateau_id, current_user["id"])
    if upcoming:
        query["date"] = {"$gte": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
    concerts = await db.concerts.find(query, {"_id": 0}).sort("date", 1).to_list(200)
    venues = await _venues_map(c.get("venue_id") for c in concerts)
    return [{
        "id": c["id"], "date": c.get("date"), "start_time": c.get("start_time"), "end_time": c.get("end_time"),
        "title": c.get("title"), "venue_id": c.get("venue_id"),
        "venue_name": c.get("venue_name") or venues.get(c.get("venue_id"), {}).get("name"),
        "venue_city": venues.get(c.get("venue_id"), {}).get("city"),
        "status": c.get("status") or "confirmed",
    } for c in concerts]


@router.get("/{plateau_id}/join-requests")
async def list_join_requests(plateau_id: str, current_user: dict = Depends(get_current_user)):
    """Admin consulte les demandes d'intégration en attente."""
    plateau = await _get_plateau_or_404(plateau_id)
    _require_admin(plateau, current_user["id"])

    cursor = db.plateau_join_requests.find(
        {"plateau_id": plateau_id, "status": "pending"}, {"_id": 0}
    ).sort("created_at", 1)
    return [r async for r in cursor]


@router.post("/{plateau_id}/respond-join-request")
async def respond_join_request(plateau_id: str, join_request_id: str, payload: PlateauRespondInput, current_user: dict = Depends(get_current_user)):
    """Admin accepte ou refuse une demande d'intégration."""
    plateau = await _get_plateau_or_404(plateau_id)
    _require_admin(plateau, current_user["id"])

    req = await db.plateau_join_requests.find_one(
        {"id": join_request_id, "plateau_id": plateau_id}, {"_id": 0}
    )
    if not req:
        raise HTTPException(status_code=404, detail="Demande introuvable")
    if req.get("status") != "pending":
        raise HTTPException(status_code=400, detail="Demande déjà traitée")

    now = now_iso()
    new_req_status = "accepted" if payload.accept else "rejected"
    await db.plateau_join_requests.update_one(
        {"id": join_request_id},
        {"$set": {"status": new_req_status, "responded_at": now}},
    )

    if payload.accept:
        # Ajoute comme membre accepté
        members = plateau.get("members", [])
        accepted_count = len([m for m in members if m.get("status") == "accepted"])
        if accepted_count >= plateau.get("max_members", 4):
            raise HTTPException(status_code=400, detail="Plateau déjà complet")

        new_member = {
            "user_id": req["user_id"],
            "musician_id": req["musician_id"],
            "project_kind": req.get("project_kind", "band"),
            "band_id": req.get("band_id"),
            "project_name": req["project_name"],
            "music_styles": req.get("music_styles", []),
            "photo": req.get("photo"),
            "status": "accepted",
            "invited_at": req["created_at"],
            "responded_at": now,
        }
        members.append(new_member)
        new_status = _recompute_status({"members": members, "max_members": plateau.get("max_members", 4)})
        await db.plateaus.update_one(
            {"id": plateau_id},
            {"$set": {"members": members, "status": new_status, "updated_at": now}},
        )
        # Build 218 — Auto-crée la discussion de groupe si le plateau devient "active"
        if new_status == "active":
            fresh = await db.plateaus.find_one({"id": plateau_id}, {"_id": 0})
            if fresh:
                await ensure_plateau_conversation(fresh)

    # Notifier le demandeur
    await _notify(
        user_id=req["user_id"],
        notif_type="plateau_join_response",
        title="🎸 Réponse à votre demande d'intégration",
        message=f'Votre demande pour "{plateau["title"]}" a été {"acceptée" if payload.accept else "refusée"}',
        data={"plateau_id": plateau_id, "join_request_id": join_request_id, "accepted": payload.accept},
        link=_plateau_link(plateau_id) if payload.accept else None,
    )
    return {"message": "Réponse enregistrée"}
