"""Build 302 — POST /api/store/external-tokens : tokens Apple obtenus dans l'app, même sans achat."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from utils import get_current_user, get_db
from utils.store_tokens import register_token

router = APIRouter(prefix="/store", tags=["store"])
db = get_db()


class ExternalTokenIn(BaseModel):
    platform: str
    token: str
    token_type: str | None = None
    os_version: str | None = None


@router.post("/external-tokens")
async def post_external_token(body: ExternalTokenIn, current_user: dict = Depends(get_current_user)):
    record = await register_token(db, current_user["id"], body.platform, body.token, body.token_type, body.os_version)
    return {"ref": record["ref"]}
