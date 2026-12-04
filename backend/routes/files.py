"""
Public file proxy for Object Storage
Serves files from authenticated storage to public browsers
"""
from typing import Optional
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import Response
from utils.storage import get_object
import logging

router = APIRouter(prefix="/files", tags=["files"])
logger = logging.getLogger(__name__)

def _check_private_access(full_path: str, request: Request, authorization: Optional[str], token: Optional[str]) -> bool:
    """Build 248 — factures : réservées au propriétaire (ou admin). Retourne True si privé."""
    parts = full_path.split("/")
    if "invoices" not in parts:
        return False
    owner = parts[parts.index("invoices") + 1] if len(parts) > parts.index("invoices") + 1 else None
    tok = (authorization[7:] if authorization and authorization.startswith("Bearer ") else None) or token or request.cookies.get("access_token")
    if not tok:
        raise HTTPException(status_code=401, detail="Not authenticated")
    from utils.auth import decode_token
    payload = decode_token(tok)
    if payload.get("role") != "admin" and payload.get("user_id") != owner:
        raise HTTPException(status_code=403, detail="Accès refusé")
    return True


@router.get("/{full_path:path}")
async def serve_file(full_path: str, request: Request, token: Optional[str] = None, authorization: Optional[str] = Header(None)):
    """
    Public proxy endpoint to serve files from Object Storage
    Fetches file from authenticated storage and returns it to browser
    
    Example: GET /api/files/jamconnexion/profiles/user-id/file.webp
    """
    private = _check_private_access(full_path, request, authorization, token)
    try:
        # Fetch file from storage (authenticated)
        file_data, content_type = get_object(full_path)
        
        if not file_data:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Return file with proper headers for browser caching
        return Response(
            content=file_data,
            media_type=content_type or "application/octet-stream",
            headers={
                "Cache-Control": "private, no-store" if private else "public, max-age=31536000, immutable",
                "Access-Control-Allow-Origin": "*",  # Allow CORS for images
            }
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found")
    except Exception as e:
        logger.error(f"Error serving file {full_path}: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving file")
