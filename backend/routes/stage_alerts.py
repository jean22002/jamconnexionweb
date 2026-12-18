"""Build 244 — Alerte « nouvelle scène » (musicien PRO)."""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

import routes.planning as planning
from routes.planning import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()




class StageAlertFilters(BaseModel):
    country: Optional[str] = None
    region: Optional[str] = None
    department: Optional[str] = None
    style: Optional[str] = None
    artist_category: Optional[str] = None
    is_guso: Optional[bool] = None
    plateau_only: Optional[bool] = None
    spectacle_genre: Optional[str] = None


class StageAlertPayload(BaseModel):
    filters: StageAlertFilters = StageAlertFilters()


async def _require_pro(user: dict):
    from routes.planning import _is_musician_pro
    if not await _is_musician_pro(user):
        raise HTTPException(status_code=403, detail={
            "code": "PRO_REQUIRED",
            "message": "L'alerte « nouvelle scène » est réservée aux musiciens PRO",
        })


@router.get("/musicians/me/stage-alert")
async def get_stage_alert(current_user: dict = Depends(get_current_user)):
    alert = await planning.db.stage_alerts.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not alert:
        return {"active": False}
    return {"active": True, "filters": alert.get("filters", {}), "created_at": alert.get("created_at")}


@router.put("/musicians/me/stage-alert")
async def put_stage_alert(payload: StageAlertPayload, current_user: dict = Depends(get_current_user)):
    await _require_pro(current_user)
    filters = {k: v for k, v in payload.filters.model_dump().items() if v not in (None, "", False) or k == "is_guso" and v is False}
    if "department" in filters:
        from utils.france_departments import department_code
        filters["department"] = department_code(filters["department"]) or filters["department"]
    now = datetime.now(timezone.utc).isoformat()
    await planning.db.stage_alerts.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"filters": filters, "updated_at": now}, "$setOnInsert": {"user_id": current_user["id"], "created_at": now}},
        upsert=True,
    )
    alert = await planning.db.stage_alerts.find_one({"user_id": current_user["id"]}, {"_id": 0})
    return {"active": True, "filters": alert["filters"], "created_at": alert["created_at"]}


@router.delete("/musicians/me/stage-alert")
async def delete_stage_alert(current_user: dict = Depends(get_current_user)):
    await planning.db.stage_alerts.delete_one({"user_id": current_user["id"]})
    return {"active": False}


async def _run_stage_alerts(slot_id: str) -> int:
    from routes.planning import _apply_venue_location, _match_slot_filters, _is_musician_pro, create_notification
    from routes.push import send_push

    slot = await planning.db.planning_slots.find_one({"id": slot_id}, {"_id": 0})
    if not slot or not slot.get("is_open", True):
        return 0
    if str(slot.get("date", ""))[:10] < datetime.now(timezone.utc).strftime("%Y-%m-%d"):
        return 0
    venue = await planning.db.venues.find_one({"id": slot.get("venue_id")}, {"_id": 0}) or {}
    _apply_venue_location(slot, venue)
    sent = 0
    async for alert in planning.db.stage_alerts.find({}, {"_id": 0}):
        uid = alert["user_id"]
        f = alert.get("filters") or {}
        if not _match_slot_filters(
            slot, f.get("country"), f.get("region"), f.get("department"), f.get("style"), f.get("is_guso"), f.get("artist_category")
        ):
            continue
        sg = f.get("spectacle_genre")
        if sg and ("Artiste spectacle" not in (slot.get("artist_categories") or [])
                   or ((slot.get("spectacle_genres") or []) and sg not in slot["spectacle_genres"])):
            continue
        if f.get("plateau_only") and not slot.get("plateau_only"):
            continue
        user = await planning.db.users.find_one({"id": uid}, {"_id": 0, "id": 1, "role": 1})
        if not user or not await _is_musician_pro(user):
            continue
        res = await planning.db.stage_alert_sent.update_one(
            {"user_id": uid, "planning_slot_id": slot_id},
            {"$setOnInsert": {"user_id": uid, "planning_slot_id": slot_id, "sent_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )
        if not res.upserted_id:
            continue
        venue_name = slot.get("venue_name") or venue.get("name") or "Un établissement"
        title = "🎸 Nouvelle scène pour toi"
        message = f"{venue_name} cherche des artistes le {slot.get('date')} ({slot.get('venue_city') or ''})"
        data = {"planning_slot_id": slot_id, "venue_id": slot.get("venue_id"), "date": slot.get("date")}
        await create_notification(uid, "stage_alert_match", title, message, f"/musician?tab=find-stage&apply={slot_id}", data=data, push=False)
        try:
            await send_push(
                recipients=[uid],
                data={"title": title, "message": message, "type": "stage_alert_match", **data},
                idempotency_key=f"stage-alert-{uid}-{slot_id}",
            )
        except Exception as e:
            logger.warning(f"Push failed (stage_alert_match): {e}")
        sent += 1
    return sent


def trigger_stage_alerts(slot_id: str) -> None:
    async def _safe():
        try:
            await _run_stage_alerts(slot_id)
        except Exception as e:
            logger.warning(f"Stage alerts failed for {slot_id}: {e}")
    asyncio.create_task(_safe())
