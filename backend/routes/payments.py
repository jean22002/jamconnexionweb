from utils.stripe_config import period_end  # Build 315 — API Stripe 2025+
from fastapi import APIRouter, HTTPException, Depends, Request
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone, timedelta
import math
import os
import logging
import json
import stripe
import uuid

from models import CheckoutRequest
from utils import get_current_user

router = APIRouter(prefix="/payments", tags=["Payments"])

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

logger = logging.getLogger(__name__)

STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY')
STRIPE_PRICE_ID = os.environ.get('STRIPE_PRICE_ID', 'price_1SpH8aBykagrgoTUBAdOU10z')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET')
SUBSCRIPTION_PRICE = 9.99

from utils.stripe_config import get_stripe_key, VENUE_TRIAL_DAYS, VENUE_YEARLY_CENTS, PRICE_IDS, PORTAL_CONFIGS, VENUE_EARLY_LIMIT, get_vat_rate_id, price_id, portal_config
stripe.api_key = get_stripe_key()

@router.post("/checkout")
async def create_checkout(data: CheckoutRequest, request: Request, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venue accounts can subscribe")
    if current_user.get("has_active_subscription") and current_user.get("stripe_subscription_id"):
        raise HTTPException(status_code=400, detail={"code": "ALREADY_SUBSCRIBED", "message": "Votre établissement a déjà un abonnement actif"})
    # Build 302 — représentant majeur + contexte paiement app (Apple / Google)
    from utils.age import require_adult
    from utils.store_tokens import checkout_store_context
    await require_adult(db, current_user["id"])
    store_meta = await checkout_store_context(db, current_user["id"], data.model_dump())
    
    try:
        # Build 270 — retour autorisé uniquement vers le site, la preview ou l'app (évite toute redirection externe)
        origin = (data.origin_url or "").rstrip("/")
        allowed = ("jamconnexion://", "https://jamconnexion.com", "https://www.jamconnexion.com",
                   "https://musicvenue-update.emergent.host", os.environ.get("FRONTEND_URL") or "https://jamconnexion.com",
                   request.headers.get("origin") or "https://jamconnexion.com")
        from utils.stripe_config import is_allowed_return
        if not is_allowed_return(origin, allowed):
            origin = "https://jamconnexion.com"
        success_url = f"{origin}/payment/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{origin}/payment/cancel"
        
        # ✨ Compter les venues PRO actuelles pour déterminer la durée du trial
        # 200 premiers : 180 jours (6 mois) — au-delà : 90 jours (3 mois)
        # Build 258 — compteur « 200 premiers » : établissements ayant déjà souscrit via Stripe (essai ou payant, même résiliés)
        venue_pro_count = await db.venues.count_documents({"stripe_subscription_id": {"$nin": [None, ""]}})
        billing_cycle = "yearly" if data.billing_cycle == "yearly" else "monthly"
        early, late = VENUE_TRIAL_DAYS[billing_cycle]
        trial_days = early if venue_pro_count < VENUE_EARLY_LIMIT else late
        from utils.trial_guard import has_used_trial, signup_trial_end
        trial_end_ts = None
        signup_end = signup_trial_end(current_user)
        if await has_used_trial(db, current_user["id"], current_user["email"]):
            trial_days = 0  # Build 283 — un seul essai par personne
        elif signup_end:
            # Build 320zi — essai d'inscription déjà accordé : seuls les jours restants, pas de 2e essai
            now_dt = datetime.now(timezone.utc)
            remaining = (signup_end - now_dt).total_seconds()
            trial_days = math.ceil(remaining / 86400) if remaining > 0 else 0
            if trial_days:
                # Stripe impose une fin d'essai à 48 h minimum
                trial_end_ts = int(max(signup_end, now_dt + timedelta(hours=49)).timestamp())
        line_item = {'price': price_id("venue", billing_cycle), 'quantity': 1}
        
        # Create Stripe checkout session for subscription
        session = stripe.checkout.Session.create(
            api_key=get_stripe_key(),
            mode='subscription',
            line_items=[line_item],
            subscription_data={
                **({'trial_end': trial_end_ts} if trial_end_ts else {'trial_period_days': trial_days} if trial_days else {}),
                'default_tax_rates': [get_vat_rate_id()],
                'metadata': {
                    'trial_days': str(trial_days),
                    'billing_cycle': billing_cycle,
                    'venue_pro_count_at_subscribe': str(venue_pro_count),
                    'user_id': current_user["id"],
                    **store_meta,
                }
            },
            success_url=success_url,
            cancel_url=cancel_url,
            client_reference_id=current_user["id"],
            customer_email=current_user["email"],
            metadata={
                "user_id": current_user["id"],
                "email": current_user["email"],
                "type": "venue_subscription",
                "trial_days": str(trial_days),
                "billing_cycle": billing_cycle,
                **store_meta,
            }
        )
        
        # Store transaction in database
        transaction_doc = {
            "id": str(uuid.uuid4()),
            "session_id": session.id,
            "user_id": current_user["id"],
            "email": current_user["email"],
            "amount": SUBSCRIPTION_PRICE if billing_cycle == "monthly" else VENUE_YEARLY_CENTS / 100,
            "billing_cycle": billing_cycle,
            "currency": "eur",
            "status": "initiated",
            "payment_status": "pending",
            "trial_days": trial_days,
            "venue_pro_count_at_subscribe": venue_pro_count,
            "store_platform": store_meta["store_platform"],
            "external_txn_ref": store_meta.get("external_txn_ref"),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.payment_transactions.insert_one(transaction_doc)
        
        return {"url": session.url, "session_id": session.id, "trial_days": trial_days, "billing_cycle": billing_cycle}
    
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(status_code=400, detail="Erreur lors de la création de la session de paiement")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail="Erreur interne du serveur")

@router.get("/status/{session_id}")
async def get_payment_status(session_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    try:
        # Retrieve session from Stripe
        session = stripe.checkout.Session.retrieve(session_id, expand=["subscription"])
        if (session.get("metadata") or {}).get("user_id") != current_user["id"]:
            raise HTTPException(status_code=403, detail="Cette session de paiement ne correspond pas à votre compte")
        # Build 270 — active l'abonnement tout de suite, sans attendre le webhook Stripe
        if session.status == "complete" and session.get("subscription") and current_user["role"] == "venue":
            from routes.webhooks import _sync_venue_sub
            await _sync_venue_sub(current_user["id"], session["subscription"])
        
        # Get transaction from database
        transaction = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
        
        # Update transaction status if payment is complete
        if transaction and transaction.get("payment_status") != "paid":
            if session.payment_status == "paid":
                await db.payment_transactions.update_one(
                    {"session_id": session_id},
                    {"$set": {"status": "completed", "payment_status": "paid", "completed_at": datetime.now(timezone.utc).isoformat()}}
                )
                await db.users.update_one(
                    {"id": current_user["id"]},
                    {"$set": {
                        "subscription_status": "active",
                        "has_active_subscription": True,
                        "subscription_started": datetime.now(timezone.utc).isoformat()
                    }}
                )
            elif session.status == "expired":
                await db.payment_transactions.update_one(
                    {"session_id": session_id},
                    {"$set": {"status": "expired", "payment_status": "failed"}}
                )
        
        return {
            "status": session.status,
            "payment_status": session.payment_status,
            "amount_total": session.amount_total,
            "currency": session.currency,
            "subscription_status": session["subscription"].status if session.get("subscription") else None,
        }
    
    except HTTPException:
        raise
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(status_code=400, detail="Erreur lors de la récupération du statut du paiement")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail="Erreur interne du serveur")


@router.post("/cancel-renewal")
async def cancel_subscription_renewal(current_user: dict = Depends(get_current_user)):
    """
    Annule le renouvellement automatique de l'abonnement.
    L'abonnement reste actif jusqu'à la fin de la période payée.
    """
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venue accounts can manage subscriptions")
    
    try:
        # Récupérer le stripe_subscription_id de l'utilisateur
        user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0})
        
        if not user:
            raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
        
        stripe_subscription_id = user.get("stripe_subscription_id")
        
        if not stripe_subscription_id:
            raise HTTPException(status_code=400, detail="Aucun abonnement actif trouvé")
        
        # Annuler le renouvellement dans Stripe (à la fin de la période)
        subscription = stripe.Subscription.modify(
            stripe_subscription_id,
            cancel_at_period_end=True
        )
        
        # Mettre à jour l'utilisateur dans la BD
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$set": {
                "subscription_cancel_at_period_end": True,
                "subscription_cancelled_at": datetime.now(timezone.utc).isoformat(),
                "subscription_end_date": datetime.fromtimestamp(period_end(subscription), tz=timezone.utc).isoformat()
            }}
        )
        
        return {
            "success": True,
            "message": "Le renouvellement automatique a été annulé. Votre abonnement restera actif jusqu'à la fin de la période.",
            "end_date": datetime.fromtimestamp(period_end(subscription), tz=timezone.utc).isoformat()
        }
    
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error in cancel_renewal: {str(e)}")
        return {
            "success": False,
            "message": f"Erreur Stripe: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Unexpected error in cancel_renewal: {str(e)}")
        return {
            "success": False,
            "message": "Erreur interne du serveur"
        }

@router.post("/reactivate-renewal")
async def reactivate_subscription_renewal(current_user: dict = Depends(get_current_user)):
    """
    Réactive le renouvellement automatique de l'abonnement.
    """
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venue accounts can manage subscriptions")
    
    try:
        # Récupérer le stripe_subscription_id de l'utilisateur
        user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0})
        
        if not user:
            raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
        
        stripe_subscription_id = user.get("stripe_subscription_id")
        
        if not stripe_subscription_id:
            return {
                "success": False,
                "message": "Aucun abonnement actif trouvé"
            }
        
        # Réactiver le renouvellement dans Stripe
        subscription = stripe.Subscription.modify(
            stripe_subscription_id,
            cancel_at_period_end=False
        )
        
        # Mettre à jour l'utilisateur dans la BD
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$set": {
                "subscription_cancel_at_period_end": False,
                "subscription_reactivated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {
            "success": True,
            "message": "Le renouvellement automatique a été réactivé.",
            "next_billing_date": datetime.fromtimestamp(period_end(subscription), tz=timezone.utc).isoformat()
        }
    
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error in reactivate_renewal: {str(e)}")
        return {
            "success": False,
            "message": f"Erreur Stripe: {str(e)}"
        }
    except HTTPException:
        # Re-raise HTTPException for proper FastAPI handling (404, 403)
        raise
    except Exception as e:
        logger.error(f"Unexpected error in reactivate_renewal: {str(e)}")
        return {
            "success": False,
            "message": "Erreur interne du serveur"
        }


@router.post("/simulate-successful-payment")
async def simulate_successful_payment(current_user: dict = Depends(get_current_user)):
    """
    Endpoint temporaire pour simuler un paiement réussi et activer l'abonnement
    À UTILISER UNIQUEMENT POUR LES TESTS QUAND LE WEBHOOK NE FONCTIONNE PAS
    """
    # Build 270 — faille : tout compte pouvait s'offrir un abonnement ; réservé à l'admin
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Réservé à l'administrateur")
    try:
        # Calculer la date de fin d'abonnement (1 mois à partir de maintenant)
        from dateutil.relativedelta import relativedelta
        end_date = datetime.now(timezone.utc) + relativedelta(months=1)
        
        # Mise à jour du statut d'abonnement
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$set": {
                "subscription_status": "active",
                "has_active_subscription": True,
                "subscription_started": datetime.now(timezone.utc).isoformat(),
                "subscription_end_date": end_date.isoformat(),
                "subscription_cancel_at_period_end": False,
                "trial_end": None,
                "trial_days_left": None
            }}
        )
        
        logger.info(f"Simulated successful payment for user {current_user['id']}")
        
        return {
            "success": True,
            "message": "Abonnement activé avec succès",
            "subscription_status": "active",
            "subscription_end_date": end_date.isoformat()
        }
    
    except Exception as e:
        logger.error(f"Error simulating payment: {str(e)}")
        raise HTTPException(status_code=500, detail="Erreur lors de la simulation du paiement")


@router.post("/billing-portal")
async def venue_billing_portal(request: Request, current_user: dict = Depends(get_current_user)):
    """Build 258 — espace client Stripe établissement (formules établissement uniquement)."""
    if current_user["role"] != "venue":
        raise HTTPException(status_code=403, detail="Only venue accounts can access billing")
    user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "stripe_customer_id": 1}) or {}
    venue = await db.venues.find_one({"user_id": current_user["id"]}, {"_id": 0, "stripe_customer_id": 1}) or {}
    customer = user.get("stripe_customer_id") or venue.get("stripe_customer_id")
    if not customer:
        raise HTTPException(status_code=404, detail={"code": "NO_STRIPE_CUSTOMER", "message": "Aucun abonnement Stripe trouvé pour ce compte"})
    origin = request.headers.get("origin") or os.environ.get("FRONTEND_URL") or "https://jamconnexion.com"
    try:
        session = stripe.billing_portal.Session.create(api_key=get_stripe_key(), customer=customer,
                                                       **({"configuration": portal_config("venue")} if portal_config("venue") else {}), return_url=f"{origin}/venue")
    except Exception as e:
        logger.error(f"Venue billing portal error: {e}")
        raise HTTPException(status_code=503, detail={"code": "PORTAL_UNAVAILABLE", "message": "Espace abonnement momentanément indisponible"})
    return {"url": session.url}


@router.get("/trial-eligibility")
async def trial_eligibility(current_user: dict = Depends(get_current_user)):
    """Build 283 — l'utilisateur a-t-il encore droit à l'essai gratuit ? (compte ou email déjà utilisé → non)"""
    from utils.trial_guard import has_used_trial
    from utils.stripe_config import MUSICIAN_TRIAL_DAYS
    eligible = not await has_used_trial(db, current_user["id"], current_user["email"])
    from utils.age import age_info
    if (await age_info(db, current_user["id"]))["is_adult"] is False:
        return {"eligible": False, "reason": "ADULT_REQUIRED", "trial_days": {"monthly": 0, "yearly": 0}}
    if current_user["role"] == "venue":
        count = await db.venues.count_documents({"stripe_subscription_id": {"$nin": [None, ""]}})
        days = {c: (VENUE_TRIAL_DAYS[c][0] if count < VENUE_EARLY_LIMIT else VENUE_TRIAL_DAYS[c][1]) for c in ("monthly", "yearly")}
        from utils.trial_guard import signup_trial_end
        signup_end = signup_trial_end(current_user)
        if eligible and signup_end:
            left = max(0, math.ceil((signup_end - datetime.now(timezone.utc)).total_seconds() / 86400))
            return {"eligible": left > 0, "signup_trial": True, "trial_days": {"monthly": left, "yearly": left}}
    else:
        days = dict(MUSICIAN_TRIAL_DAYS)
    return {"eligible": eligible, "trial_days": days if eligible else {"monthly": 0, "yearly": 0}}
