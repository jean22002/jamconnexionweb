"""Build 322 — admin : création / réinitialisation des 4 comptes de test (mots de passe affichés une seule fois)."""
from fastapi import APIRouter, Depends, HTTPException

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


@router.post("/pro-demo")
async def pro_demo(admin: dict = Depends(get_admin_user)):
    res = await seed_pro_demo(db)
    if not res["ok"]:
        raise HTTPException(status_code=400, detail=res["detail"])
    await log_action(user_id=admin["id"], user_role="admin", action="create", resource_type="test_accounts",
                     resource_id="pro_demo", details={"events": len(res["events"])}, request=None, status="success")
    return res
