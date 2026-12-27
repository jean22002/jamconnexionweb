"""Build 322 — admin : création / réinitialisation des 4 comptes de test (mots de passe affichés une seule fois)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from routes.reports import get_admin_user
from routes.audit import log_action
from utils.db import db
from utils.test_accounts import create_or_reset, status, seed_pro_demo

router = APIRouter(prefix="/admin/test-accounts", tags=["Admin"])


@router.get("")
async def list_test_accounts(_: dict = Depends(get_admin_user)):
    return {"accounts": await status(db)}


@router.post("")
async def create_test_accounts(admin: dict = Depends(get_admin_user)):
    accounts = await create_or_reset(db)
    await log_action(user_id=admin["id"], user_role="admin", action="create", resource_type="test_accounts",
                     resource_id="test_accounts", details={"emails": [a["email"] for a in accounts]}, request=None, status="success")
    return {"accounts": accounts}


class VideoDemoIn(BaseModel):
    email: str
    kind: str = "venue"


@router.post("/video-demo")
async def video_demo(body: VideoDemoIn, admin: dict = Depends(get_admin_user)):
    from utils.video_demo import seed_video_demo, seed_musician_demo, seed_melomane_demo
    fn = {"musician": seed_musician_demo, "melomane": seed_melomane_demo}.get(body.kind, seed_video_demo)
    res = await fn(db, body.email)
    if not res["ok"]:
        raise HTTPException(status_code=404, detail=res["detail"])
    await log_action(user_id=admin["id"], user_role="admin", action="create", resource_type="test_accounts",
                     resource_id="video_demo", details={"kind": body.kind, "email": body.email}, request=None, status="success")
    return res


@router.post("/video-demo/delete")
async def video_demo_delete(body: VideoDemoIn, admin: dict = Depends(get_admin_user)):
    from utils.video_demo import purge_video_demo, purge_musician_demo
    res = await (purge_musician_demo if body.kind in ("musician", "melomane") else purge_video_demo)(db, body.email)
    if not res["ok"]:
        raise HTTPException(status_code=404, detail=res["detail"])
    await log_action(user_id=admin["id"], user_role="admin", action="delete", resource_type="test_accounts",
                     resource_id="video_demo", details=res["deleted"], request=None, status="success")
    return res


@router.post("/pro-demo")
async def pro_demo(admin: dict = Depends(get_admin_user)):
    res = await seed_pro_demo(db)
    if not res["ok"]:
        raise HTTPException(status_code=400, detail=res["detail"])
    await log_action(user_id=admin["id"], user_role="admin", action="create", resource_type="test_accounts",
                     resource_id="pro_demo", details={"events": len(res["events"])}, request=None, status="success")
    return res
