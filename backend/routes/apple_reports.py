"""Build 313 — Administration « Déclarations Apple » et cron quotidien des déclarations."""
import asyncio
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel

from routes.cron import _check_auth
from routes.reports import get_admin_user
from utils import get_db
from utils import apple_reporting as ar
from utils.store_tokens import migrate_encryption, restore_encryption

logger = logging.getLogger(__name__)
router = APIRouter()
db = get_db()
HIDDEN = {"_id": 0, "token_encrypted": 0, "token_encrypted_legacy": 0}


@router.post("/cron/apple-reports")
async def cron_apple_reports(request: Request, authorization: str | None = Header(None)):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    _check_auth(authorization)
    try:
        body = await request.json()
    except Exception:
        body = {}
    run_id = request.headers.get("x-webhook-id") or (body or {}).get("run_id")
    if run_id:
        res = await db.cron_runs.update_one({"run_id": run_id}, {"$setOnInsert": {"run_id": run_id, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
        if not res.upserted_id:
            return {"status": "duplicate"}

    async def _safe():
        try:
            await ar.run_reporting(db, "cron")
        except Exception as e:
            logger.error(f"Apple reporting cron failed: {e}")
            await ar._alert_admin({"errors": [f"Le traitement des déclarations a échoué : {str(e)[:200]}"], "mode": ar.report_mode(), "sent": 0, "waiting": 0, "at": datetime.now(timezone.utc).isoformat()})
    asyncio.create_task(_safe())
    return {"status": "accepted"}


@router.post("/apple/notifications")
async def apple_notifications(request: Request):
    """App Store Server Notifications V2 : adresse à renseigner dans App Store Connect."""
    try:
        signed = (await request.json()).get("signedPayload")
        payload = ar.decode_notification(signed)
    except Exception as e:
        logger.warning(f"Apple notification rejected: {e}")
        raise HTTPException(400, detail={"code": "INVALID_SIGNATURE", "message": "Notification Apple invalide."})
    result = await ar.process_notification(db, payload)
    logger.info(f"Apple notification {payload.notificationUUID}: {result}")
    return {"status": result}


@router.get("/admin/apple/overview")
async def overview(admin=Depends(get_admin_user)):
    tokens = await db.external_store_tokens.find({"platform": "ios"}, HIDDEN).sort("created_at", -1).to_list(200)
    for t in tokens:
        t["channel"] = t.get("report_channel") or ar.os_channel(t.get("os_version"))
    lines = await db.apple_line_items.find({}, {"_id": 0}).sort("creation_ms", -1).to_list(300)
    reports = await db.apple_reports.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    runs = await db.apple_runs.find({}, {"_id": 0}).sort("at", -1).to_list(10)
    setting = await db.settings.find_one({"key": "apple_commission"}, {"_id": 0}) or {}
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    count = lambda coll, key: {s: sum(1 for x in coll if x.get(key) == s) for s in {x.get(key) for x in coll}}
    return {
        "mode": ar.report_mode(), "keys_configured": ar.keys_configured(), "small_business": bool(setting.get("small_business")),
        "notifications": await db.apple_notifications.find({}, {"_id": 0}).sort("received_at", -1).to_list(50),
        "tokens": tokens, "lines": lines, "reports": reports, "runs": runs,
        "counts": {"tokens": count(tokens, "status"), "lines": count(lines, "status"), "reports": count(reports, "state")},
        "commission_month": await ar.estimate_commission(db, month), "commission_total": await ar.estimate_commission(db),
        "encryption": {"v2": await db.external_store_tokens.count_documents({"key_version": 2}), "v1": await db.external_store_tokens.count_documents({"key_version": {"$ne": 2}}),
                       "restorable": await db.external_store_tokens.count_documents({"token_encrypted_legacy": {"$exists": True}})},
    }


@router.post("/admin/apple/run")
async def run_now(admin=Depends(get_admin_user)):
    return await ar.run_reporting(db, f"admin:{admin['id']}")


class CommissionIn(BaseModel):
    small_business: bool


@router.put("/admin/apple/commission")
async def set_commission(body: CommissionIn, admin=Depends(get_admin_user)):
    await db.settings.update_one({"key": "apple_commission"}, {"$set": {"key": "apple_commission", "small_business": body.small_business}}, upsert=True)
    return {"small_business": body.small_business}


class ChannelIn(BaseModel):
    channel: str


@router.put("/admin/apple/tokens/{ref}/channel")
async def set_channel(ref: str, body: ChannelIn, admin=Depends(get_admin_user)):
    if body.channel not in ("api", "manual"):
        raise HTTPException(400, detail={"code": "INVALID_CHANNEL", "message": "Canal : api ou manual."})
    res = await db.external_store_tokens.update_one({"ref": ref, "platform": "ios"}, {"$set": {"report_channel": body.channel}})
    if not res.matched_count:
        raise HTTPException(404, detail={"code": "TOKEN_NOT_FOUND", "message": "Jeton introuvable."})
    await db.apple_reports.update_many({"token_ref": ref, "state": {"$ne": "sent"}}, {"$set": {"channel": body.channel}})
    return {"ref": ref, "channel": body.channel}


@router.post("/admin/apple/reports/{request_id}/retry")
async def retry_report(request_id: str, admin=Depends(get_admin_user)):
    """Apple demande de renvoyer le rapport corrigé avec le même requestIdentifier."""
    rep = await db.apple_reports.find_one({"request_id": request_id, "state": "failed"}, {"_id": 0, "line_ids": 1})
    if not rep:
        raise HTTPException(404, detail={"code": "REPORT_NOT_FAILED", "message": "Rapport introuvable ou non en échec."})
    await db.apple_reports.update_one({"request_id": request_id}, {"$set": {"state": "pending"}})
    await db.apple_line_items.update_many({"id": {"$in": rep["line_ids"]}}, {"$set": {"status": "pending"}})
    return {"request_id": request_id, "state": "pending"}


@router.post("/admin/apple/manual/{month}/declared")
async def mark_manual_declared(month: str, admin=Depends(get_admin_user)):
    """Après envoi du fichier manuel à Apple (iOS 26.2-26.3) pour ce mois (AAAA-MM)."""
    now = datetime.now(timezone.utc).isoformat()
    ids = [l["id"] for l in await db.apple_line_items.find({"month": month, "status": "pending"}, {"_id": 0, "id": 1, "report_id": 1}).to_list(5000)]
    reps = await db.apple_reports.find({"channel": "manual", "state": {"$ne": "sent"}, "$or": [
        {"line_ids": {"$in": ids}}, {"status_sent": "NO_LINE_ITEM", "created_at": {"$regex": f"^{month}"}}]}, {"_id": 0, "request_id": 1, "line_ids": 1}).to_list(5000)
    line_ids = [i for r in reps for i in r["line_ids"]]
    await db.apple_reports.update_many({"request_id": {"$in": [r["request_id"] for r in reps]}}, {"$set": {"state": "sent", "sent_at": now, "manual_by": admin["id"]}})
    await db.apple_line_items.update_many({"id": {"$in": line_ids}}, {"$set": {"status": "reported", "reported_at": now}})
    return {"month": month, "reports": len(reps), "lines": len(line_ids)}


@router.get("/admin/apple/manual/{month}.csv")
async def manual_export(month: str, admin=Depends(get_admin_user)):
    return Response(await ar.manual_csv(db, month), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="TD_JamConnexion_{month[5:7]}{month[:4]}.csv"', "Cache-Control": "private, no-store"})


@router.post("/admin/apple/encryption/migrate")
async def encryption_migrate(dry_run: bool = True, admin=Depends(get_admin_user)):
    return await migrate_encryption(db, dry_run)


@router.post("/admin/apple/encryption/restore")
async def encryption_restore(admin=Depends(get_admin_user)):
    return await restore_encryption(db)
