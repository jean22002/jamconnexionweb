from fastapi import APIRouter, HTTPException, Depends, Request, Response
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
import os
import uuid
from utils.artist_categories import normalize_artist_type
import logging

import asyncio
import hashlib
import re
import secrets

from models import UserRegister, UserLogin, UserResponse, TokenResponse, AdConsentUpdate
from models.user import ForgotPasswordRequest, ResetPasswordRequest
from utils import hash_password, verify_password, create_token, get_current_user
from utils.email import send_welcome_email, send_verification_email, send_account_activated_email, send_password_reset_email
from middleware.rate_limit import limiter
from utils.welcome_emails import send_welcome, eligibility_field
from routes.audit import log_action  # Import audit logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

def _email_query(email: str) -> dict:
    # Build 263 — recherche insensible à la casse (comptes existants en majuscules inclus)
    return {"email": {"$regex": f"^{re.escape(email.strip())}$", "$options": "i"}}


@router.post("/register", response_model=TokenResponse)
@limiter.limit("5/hour")
async def register(request: Request, data: UserRegister):
    data.email = data.email.strip().lower()
    existing = await db.users.find_one(_email_query(data.email))
    if existing:
        raise HTTPException(status_code=400, detail="Adresse email déjà existante")
    
    if data.role not in ["musician", "venue", "melomane"]:
        raise HTTPException(status_code=400, detail="Le rôle doit être 'musician', 'venue' ou 'melomane'")
    from routes.signup_gate import ensure_signup_open
    await ensure_signup_open(data.role)  # Build 324
    from utils.age import check_new_account
    birth_date = check_new_account(data.birth_date, data.role)  # Build 302
    
    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Générer un token de vérification unique
    verification_token = str(uuid.uuid4())
    verification_expires = (datetime.now(timezone.utc) + timedelta(hours=48)).isoformat()
    
    trial_end = None
    subscription_status = None
    if data.role == "venue":
        # 🎁 Offre de lancement : 6 mois gratuits pour les 200 premiers, 3 mois ensuite
        from utils.venue_offer import registered_venues, early_offer_active
        venue_count = await registered_venues(db)  # Build 320zj — établissements inscrits
        if await early_offer_active(db):  # Build 324d — interrupteur admin
            # Les 200 premiers : 6 mois gratuits (180 jours)
            trial_days = 180
            logger.info(f"🎁 OFFRE LANCEMENT: Établissement #{venue_count + 1}/200 - 6 mois gratuits attribués")
        else:
            # Après les 200 premiers : 3 mois gratuits (90 jours)
            trial_days = 90
            logger.info(f"📅 Établissement #{venue_count + 1} - 3 mois gratuits standard")
        
        trial_end = (datetime.now(timezone.utc) + timedelta(days=trial_days)).isoformat()
        subscription_status = "trial"
    
    user_doc = {
        **({"venue_type": (data.venue_type or "")[:60] or None} if data.role == "venue" else {}),
        "id": user_id,
        "email": data.email,
        "password": hash_password(data.password),
        "name": data.name,
        "role": data.role,
        "created_at": now,
        "subscription_status": subscription_status,
        "trial_end": trial_end,
        **({"signup_trial_end": trial_end} if trial_end else {}),
        "email_verified": False,
        "verification_token": verification_token,
        "verification_token_expires": verification_expires,
        "verification_resend_count": 0,
        "verification_last_resend": None,
        "auto_delete_if_unverified": True,
        **({"birth_date": birth_date} if birth_date else {}),
        # Build 267/268 — email de bienvenue par catégorie : uniquement les nouveaux comptes
        **({eligibility_field(data.role): True} if eligibility_field(data.role) else {})
    }
    
    await db.users.insert_one(user_doc)
    
    # Audit log: User registration
    await log_action(
        user_id=user_id,
        user_role=data.role,
        action="register",
        resource_type="user",
        resource_id=user_id,
        details={"email": data.email, "name": data.name},
        request=request,
        status="success"
    )
    
    # Créer automatiquement le profil correspondant au rôle
    if data.role == "musician":
        # Build 250 — nouveau musicien = gratuit ; le PRO démarre via « Commencer l'essai gratuit » (Stripe)
        musician_profile = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "pseudo": data.name,
            "artist_type": normalize_artist_type(data.artist_type),
            "instruments": [],
            "music_styles": [],
            "created_at": now,
            "subscription_tier": "free",
            "subscription_status": "inactive",
            "is_pro": False,
        }
        await db.musicians.insert_one(musician_profile)
        # 🎵 Auto-création du Solo band (idempotent) pour ce nouveau musicien
        try:
            existing_solo = await db.bands.find_one(
                {"leader_id": musician_profile["id"], "band_type": "Solo"},
                {"_id": 0, "id": 1}
            )
            if not existing_solo:
                solo_band = {
                    "id": str(uuid.uuid4()),
                    "name": f"{data.name} (Solo)",
                    "leader_id": musician_profile["id"],
                    "leader_name": data.name,
                    "admin_id": user_id,
                    "band_type": "Solo",
                    "description": f"Profil solo de {data.name}",
                    "music_styles": [],
                    "city": "",
                    "members_count": 1,
                    "members": [{
                        "id": musician_profile["id"],
                        "user_id": user_id,
                        "name": data.name,
                        "role": "leader"
                    }],
                    "is_public": False,
                    "created_at": now
                }
                await db.bands.insert_one(solo_band)
        except Exception as e:
            logger.warning(f"Failed to auto-create Solo band on register for {data.email}: {e}")
    elif data.role == "melomane":
        melomane_profile = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "pseudo": data.name,
            "favorite_styles": [],
            "created_at": now,
            **_melomane_location(data.location),
        }
        await db.melomanes.insert_one(melomane_profile)
    
    if data.role == "venue":
        try:
            from utils.venue_offer import alert_limit_reached
            await alert_limit_reached(db)
        except Exception as e:
            logger.error(f"[venue_offer] alerte 200 : {e}")

    # Build 263 — aucun jeton tant que l'email n'est pas confirmé
    # Envoyer l'email de vérification (non-bloquant)
    try:
        await send_verification_email(data.name, data.email, verification_token)
    except Exception as e:
        # Ne pas bloquer l'inscription si l'email échoue
        logger.error(f"Failed to send verification email to {data.email}: {str(e)}")
    
    return TokenResponse(
        token="",
        email_verification_required=True,
        user=UserResponse(
            id=user_id, email=data.email, name=data.name, role=data.role,
            created_at=now, subscription_status=subscription_status, trial_end=trial_end
        )
    )

def _melomane_location(loc: dict | None) -> dict:
    """Build 320zs — ville choisie à l'inscription du mélomane."""
    loc = loc or {}
    city = str(loc.get("city") or "").strip()[:100]
    if not city:
        return {}
    out = {"city": city, "postal_code": str(loc.get("postalCode") or "")[:10] or None,
           "department": str(loc.get("department") or "")[:5] or None, "region": str(loc.get("region") or "")[:100] or None}
    lat, lon = loc.get("latitude"), loc.get("longitude")
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)) and -90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon):
        out.update(latitude=float(lat), longitude=float(lon))
    return out


@router.post("/login")
@limiter.limit("10/5minutes")
async def login(request: Request, response: Response, data: UserLogin):
    user = await db.users.find_one(_email_query(data.email), {"_id": 0})
    
    if not user:
        logger.warning(f"Login attempt for non-existent email: {data.email}")
        await log_action(
            user_id=data.email,
            user_role="unknown",
            action="login",
            resource_type="auth",
            details={"email": data.email, "reason": "user_not_found"},
            request=request,
            status="failed"
        )
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Vérifier le mot de passe
    password_valid = verify_password(data.password, user["password"])
    logger.info(f"Password verification for {data.email}: {password_valid}")
    
    if not password_valid:
        logger.warning(f"Invalid password for {data.email}")
        await log_action(
            user_id=data.email,
            user_role="unknown",
            action="login",
            resource_type="auth",
            details={"email": data.email, "reason": "invalid_password"},
            request=request,
            status="failed"
        )
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Vérifier si l'email est vérifié (seulement pour les nouveaux comptes)
    # Les anciens comptes (email_verified == null) peuvent se connecter
    email_verified = user.get("email_verified")
    if email_verified is not None and not email_verified:
        raise HTTPException(
            status_code=403, 
            detail="Veuillez vérifier votre email avant de vous connecter. Consultez votre boîte mail."
        )
    
    # Audit log: Successful login
    await log_action(
        user_id=user["id"],
        user_role=user["role"],
        action="login",
        resource_type="auth",
        request=request,
        status="success"
    )
    
    token = create_token(user["id"], user["email"], user["role"])
    
    # Set httpOnly cookie for security (for same-domain access)
    is_production = os.environ.get('ENVIRONMENT') == 'production'
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=is_production,  # HTTPS only in production
        samesite="lax",
        max_age=3600 * 24 * 7,  # 7 days
        path="/"
    )
    
    # Return user info WITH token for cross-domain compatibility (jamconnexion.com)
    return {
        "token": token,  # ← Token returned for localStorage (cross-domain compatibility)
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user.get("name", user["email"]),
            "role": user["role"],
            "created_at": user["created_at"].isoformat() if isinstance(user["created_at"], datetime) else user["created_at"],
            "subscription_status": user.get("subscription_status"),
            "trial_end": user.get("trial_end").isoformat() if isinstance(user.get("trial_end"), datetime) else user.get("trial_end")
        }
    }


@router.post("/logout")
async def logout(response: Response):
    """Logout - Delete httpOnly cookie"""
    response.delete_cookie(key="access_token", path="/")
    return {"message": "Déconnexion réussie"}

@router.get("/me", response_model=UserResponse)
async def get_me(request: Request, current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"], email=current_user["email"], name=current_user.get("name", current_user["email"]),
        role=current_user["role"], 
        created_at=current_user["created_at"].isoformat() if isinstance(current_user["created_at"], datetime) else current_user["created_at"],
        subscription_status=current_user.get("subscription_status"),
        trial_end=current_user.get("trial_end").isoformat() if isinstance(current_user.get("trial_end"), datetime) else current_user.get("trial_end"),
        ad_consent=current_user.get("ad_consent"),
        ad_consent_date=current_user["ad_consent_date"].isoformat() if isinstance(current_user.get("ad_consent_date"), datetime) else current_user.get("ad_consent_date"),
    )


@router.patch("/me/ad-consent", response_model=UserResponse)
@limiter.limit("20/hour")
async def update_ad_consent(
    request: Request,
    data: AdConsentUpdate,
    current_user: dict = Depends(get_current_user),
):
    """Met à jour le consentement publicitaire RGPD de l'utilisateur (sync Web↔Mobile).

    Stocke `ad_consent` (bool) + `ad_consent_date` (datetime ISO UTC).
    Utilisé par la CMP web (Google Funding Choices) et le UMP SDK mobile.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"ad_consent": bool(data.ad_consent), "ad_consent_date": now_iso}},
    )
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        name=current_user.get("name", current_user["email"]),
        role=current_user["role"],
        created_at=current_user["created_at"].isoformat() if isinstance(current_user["created_at"], datetime) else current_user["created_at"],
        subscription_status=current_user.get("subscription_status"),
        trial_end=current_user.get("trial_end").isoformat() if isinstance(current_user.get("trial_end"), datetime) else current_user.get("trial_end"),
        ad_consent=bool(data.ad_consent),
        ad_consent_date=now_iso,
    )


@router.get("/verify-email")
async def verify_email(token: str):
    """
    Vérifie l'email d'un utilisateur via le token de vérification
    """
    user = await db.users.find_one({"verification_token": token}, {"_id": 0})
    
    if not user:
        raise HTTPException(status_code=404, detail="Token de vérification invalide")
    
    # Vérifier si le token est expiré
    expires = datetime.fromisoformat(user["verification_token_expires"])
    if expires < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=400, 
            detail="Le lien de vérification a expiré. Demandez un nouveau lien."
        )
    
    # Vérifier si déjà vérifié
    if user.get("email_verified", False):
        return {"message": "Email déjà vérifié", "already_verified": True}
    
    # Marquer l'email comme vérifié
    await db.users.update_one(
        {"id": user["id"]},
        {
            "$set": {
                "email_verified": True,
                "verification_token": None,
                "verification_token_expires": None
            }
        }
    )
    
    # Envoyer l'email de confirmation d'activation
    try:
        await send_account_activated_email(user.get("name", ""), user["email"])
    except Exception as e:
        logger.error(f"Failed to send activation email to {user['email']}: {str(e)}")
    
    _schedule_welcome(user)
    return {"message": "Email vérifié avec succès !", "email": user["email"]}


@router.post("/resend-verification")
@limiter.limit("3/day")
async def resend_verification(request: Request, email: str):
    """
    Renvoie l'email de vérification (limité à 3 par jour)
    """
    user = await db.users.find_one(_email_query(email), {"_id": 0})
    
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
    
    # Vérifier si déjà vérifié
    if user.get("email_verified", False):
        raise HTTPException(status_code=400, detail="Email déjà vérifié")
    
    # Vérifier le nombre de renvois aujourd'hui
    resend_count = user.get("verification_resend_count", 0)
    last_resend = user.get("verification_last_resend")
    
    if last_resend:
        last_resend_date = datetime.fromisoformat(last_resend).date()
        today = datetime.now(timezone.utc).date()
        
        # Reset le compteur si c'est un nouveau jour
        if last_resend_date < today:
            resend_count = 0
    
    if resend_count >= 3:
        raise HTTPException(
            status_code=429, 
            detail="Vous avez atteint la limite de 3 renvois par jour. Réessayez demain."
        )
    
    # Générer un nouveau token
    new_token = str(uuid.uuid4())
    new_expires = (datetime.now(timezone.utc) + timedelta(hours=48)).isoformat()
    
    # Mettre à jour l'utilisateur
    await db.users.update_one(
        {"id": user["id"]},
        {
            "$set": {
                "verification_token": new_token,
                "verification_token_expires": new_expires,
                "verification_resend_count": resend_count + 1,
                "verification_last_resend": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Envoyer le nouvel email
    try:
        await send_verification_email(user.get("name", ""), user["email"], new_token)
    except Exception as e:
        logger.error(f"Failed to resend verification email to {user['email']}: {str(e)}")
        raise HTTPException(status_code=500, detail="Erreur lors de l'envoi de l'email")
    
    return {"message": "Email de vérification renvoyé avec succès"}


def _schedule_welcome(user: dict | None) -> None:
    # Build 267/268 — envoi en arrière-plan : ne ralentit ni ne bloque la validation
    field = eligibility_field(user.get("role")) if user else None
    if field and user.get(field):
        asyncio.create_task(send_welcome(db, user["id"], user["role"]))


def _hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/forgot-password")
@limiter.limit("5/hour")
async def forgot_password(request: Request, data: ForgotPasswordRequest):
    """Build 263 — envoie un lien (1 h, usage unique) pour choisir un nouveau mot de passe."""
    user = await db.users.find_one(_email_query(data.email), {"_id": 0, "id": 1, "email": 1, "name": 1})
    if user:
        token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        await db.password_reset_tokens.delete_many({"user_id": user["id"]})
        await db.password_reset_tokens.insert_one({
            "user_id": user["id"],
            "token_hash": _hash_reset_token(token),
            "expires_at": (now + timedelta(hours=1)).isoformat(),
            "used": False,
            "created_at": now.isoformat(),
        })
        try:
            await send_password_reset_email(user.get("name", ""), user["email"], token)
        except Exception as e:
            logger.error(f"Failed to send reset email: {e}")
    return {"message": "Si un compte existe avec cet email, un lien de réinitialisation vient d'être envoyé."}


@router.post("/reset-password")
@limiter.limit("10/hour")
async def reset_password(request: Request, data: ResetPasswordRequest):
    """Build 263 — remplace le mot de passe via le lien reçu par email."""
    if len(data.password) < 6:
        raise HTTPException(status_code=400, detail="Le mot de passe doit contenir au moins 6 caractères")
    entry = await db.password_reset_tokens.find_one({"token_hash": _hash_reset_token(data.token), "used": False})
    if not entry or datetime.fromisoformat(entry["expires_at"]) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Ce lien est invalide ou a expiré. Demandez un nouveau lien.")
    # Le lien reçu par email prouve aussi la propriété de l'adresse
    await db.users.update_one(
        {"id": entry["user_id"]},
        {"$set": {"password": hash_password(data.password), "email_verified": True,
                  "verification_token": None, "verification_token_expires": None}},
    )
    await db.password_reset_tokens.update_one({"_id": entry["_id"]}, {"$set": {"used": True}})
    _schedule_welcome(await db.users.find_one({"id": entry["user_id"]}, {"_id": 0, "id": 1, "role": 1, "venue_welcome_eligible": 1, "musician_welcome_eligible": 1, "melomane_welcome_eligible": 1}))
    await log_action(user_id=entry["user_id"], user_role="unknown", action="password_reset",
                     resource_type="auth", request=request, status="success")
    return {"message": "Votre mot de passe a été modifié. Vous pouvez vous connecter."}
