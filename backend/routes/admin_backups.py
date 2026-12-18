"""Build 318 — Sauvegardes MongoDB chiffrées (AES-256) téléchargeables par l'administrateur."""
import hashlib
import io
import json
import os
from datetime import datetime, timezone

import bson
import pyzipper
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from routes.reports import get_admin_user
from utils import get_db

router = APIRouter()
db = get_db()
BACKUP_DIR = "/app/backups"


def _snapshots() -> list:
    # Base de test (preview) : les sauvegardes de la base réelle ne sont jamais proposées
    if os.environ.get("JC_TEST_DATABASE") or not os.path.isdir(BACKUP_DIR):
        return []
    out = []
    for name in sorted(os.listdir(BACKUP_DIR), reverse=True):
        man = os.path.join(BACKUP_DIR, name, "manifest.json")
        if os.path.isfile(man):
            m = json.load(open(man))
            out.append({"name": name, "collections": len(m), "documents": sum(c["count"] for c in m.values())})
    return out


async def _dump_now(zf) -> dict:
    manifest = {}
    for c in sorted(await db.list_collection_names()):
        buf, h, n = io.BytesIO(), hashlib.sha256(), 0
        async for doc in db[c].find({}).sort("_id", 1):
            b = bson.BSON.encode(doc)
            buf.write(b)
            h.update(b)
            n += 1
        zf.writestr(f"{c}.bson", buf.getvalue())
        manifest[c] = {"count": n, "sha256": h.hexdigest()}
    return manifest


@router.get("/admin/backups")
async def list_backups(admin=Depends(get_admin_user)):
    return {"snapshots": _snapshots()}


class BackupIn(BaseModel):
    password: str
    snapshot: str | None = None


@router.post("/admin/backups/download")
async def download_backup(body: BackupIn, admin=Depends(get_admin_user)):
    if len(body.password) < 12:
        raise HTTPException(400, detail={"code": "WEAK_PASSWORD", "message": "Mot de passe de 12 caractères minimum."})
    out = io.BytesIO()
    with pyzipper.AESZipFile(out, "w", compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as zf:
        zf.setpassword(body.password.encode())
        if body.snapshot:
            if body.snapshot not in {s["name"] for s in _snapshots()}:
                raise HTTPException(404, detail={"code": "SNAPSHOT_NOT_FOUND", "message": "Sauvegarde introuvable sur ce serveur."})
            folder = os.path.join(BACKUP_DIR, body.snapshot)
            for f in sorted(os.listdir(folder)):
                zf.write(os.path.join(folder, f), f)
            label = body.snapshot
        else:
            manifest = await _dump_now(zf)
            zf.writestr("manifest.json", json.dumps(manifest, indent=1))
            label = "maintenant_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        zf.writestr("LISEZMOI.txt", "Sauvegarde MongoDB Jam Connexion.\nRestauration : décompresser puis "
                    "mongorestore --uri \"<URI>\" --nsInclude \"<base>.*\" --dir <dossier> (un fichier .bson par collection).\n"
                    "manifest.json : nombre de documents et empreinte SHA-256 par collection.\n")
    db_audit = {"action": "backup_download", "user_id": admin["id"], "resource_id": label, "timestamp": datetime.now(timezone.utc).isoformat()}
    await db.audit_logs.insert_one(db_audit)
    return Response(out.getvalue(), media_type="application/zip", headers={
        "Content-Disposition": f'attachment; filename="jamconnexion_{label}.zip"', "Cache-Control": "private, no-store"})
