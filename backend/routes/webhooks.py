from utils.stripe_config import period_end  # Build 315 — API Stripe 2025+
from fastapi import APIRouter, HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
import asyncio
import os
import logging
import json
import stripe

router = APIRouter(prefix="/webhook", tags=["Webhooks"])

mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

logger = logging.getLogger(__name__)

STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET')

from utils.stripe_config import get_stripe_key
stripe.api_key = get_stripe_key()


async def _sync_musician_pro(user_id: str, subscription) -> None:
    """Build 250 — reflète l'abonnement Stripe sur le profil musicien (PRO si trialing/active)."""
    status = getattr(subscription, "status", None) or "active"
    is_pro = status in ("trialing", "active")
    upd = {
        "subscription_tier": "pro" if is_pro else "free",
        "subscription_status": status,
        "is_pro": is_pro,
    }
    if subscription is not None:
        upd["stripe_subscription_id"] = subscription.id
        upd["stripe_customer_id"] = subscription.customer
        upd["subscription_cancel_at_period_end"] = bool(getattr(subscription, "cancel_at_period_end", False))
        if getattr(subscription, "trial_end", None):
            upd["subscription_trial_end"] = datetime.fromtimestamp(subscription.trial_end, tz=timezone.utc).isoformat()
        try:
            interval = subscription["items"]["data"][0]["price"]["recurring"]["interval"]
            upd["billing_cycle"] = "yearly" if interval == "year" else "monthly"
        except Exception:
            pass
        if period_end(subscription):
            upd["subscription_expires"] = datetime.fromtimestamp(period_end(subscription), tz=timezone.utc).isoformat()
    m = await db.musicians.find_one({"user_id": user_id}, {"_id": 0, "subscription_started": 1})
    if is_pro and not (m or {}).get("subscription_started"):
        upd["subscription_started"] = datetime.now(timezone.utc).isoformat()
    await db.musicians.update_one({"user_id": user_id}, {"$set": upd})
    logger.info(f"Musician PRO sync {user_id}: {status}")
    if subscription is not None:
        from utils.trial_guard import on_trial_started
        await on_trial_started(db, user_id, "musician", subscription)
    if is_pro:
        await _send_pro_welcome(user_id, upd.get("subscription_trial_end"))



async def _sync_venue_sub(user_id: str, subscription) -> None:
    """Build 258 — reflète l'abonnement Stripe sur le compte et la fiche établissement."""
    if subscription is None:
        return
    status = getattr(subscription, "status", None) or "active"
    is_pro = status in ("trialing", "active", "past_due")
    upd = {
        "stripe_subscription_id": subscription.id,
        "stripe_customer_id": subscription.customer,
        "stripe_subscription_status": status,
        "subscription_tier": "pro" if is_pro else "free",
        "subscription_status": "active" if is_pro else "cancelled",
        "subscription_cancel_at_period_end": bool(getattr(subscription, "cancel_at_period_end", False)),
    }
    try:
        interval = subscription["items"]["data"][0]["price"]["recurring"]["interval"]
        upd["billing_cycle"] = "yearly" if interval == "year" else "monthly"
    except Exception:
        pass
    if getattr(subscription, "trial_end", None):
        upd["stripe_trial_end"] = datetime.fromtimestamp(subscription.trial_end, tz=timezone.utc).isoformat()
    if period_end(subscription):
        upd["subscription_end_date"] = datetime.fromtimestamp(period_end(subscription), tz=timezone.utc).isoformat()
    await db.venues.update_one({"user_id": user_id}, {"$set": upd})
    await db.users.update_one({"id": user_id}, {"$set": {
        "stripe_customer_id": subscription.customer,
        "stripe_subscription_id": subscription.id,
        "subscription_status": upd["subscription_status"],
        "has_active_subscription": is_pro,
        "subscription_cancel_at_period_end": upd["subscription_cancel_at_period_end"],
        **({"subscription_end_date": upd["subscription_end_date"]} if "subscription_end_date" in upd else {}),
    }})
    logger.info(f"Venue subscription sync {user_id}: {status}")
    from utils.trial_guard import on_trial_started
    await on_trial_started(db, user_id, "venue", subscription)

async def _send_pro_welcome(user_id: str, trial_end: str | None) -> None:
    """Build 253 — email de bienvenue PRO, une seule fois par musicien."""
    res = await db.musicians.update_one(
        {"user_id": user_id, "pro_welcome_sent_at": {"$exists": False}},
        {"$set": {"pro_welcome_sent_at": datetime.now(timezone.utc).isoformat()}},
    )
    if not res.modified_count:
        return
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "email": 1, "name": 1})
    if not user or not user.get("email"):
        return
    from utils.email import send_email
    site = os.environ.get("FRONTEND_URL") or "https://jamconnexion.com"
    trial_line = ""
    if trial_end:
        trial_line = f"<p>Ton essai gratuit court jusqu'au <strong>{datetime.fromisoformat(trial_end).strftime('%d/%m/%Y')}</strong>. On te préviendra 7 jours avant.</p>"
    html = f"""
<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#222">
<img src="https://jamconnexion.com/email/logo-jamconnexion.png" width="80" height="80" alt="Jam Connexion" style="display:block;margin:0 0 12px;border-radius:50%;border:0;">
  <h2 style="color:#c026d3">🎸 Bienvenue dans Jam Connexion PRO, {user.get('name') or ''} !</h2>
  <p>Ton compte <strong>Musicien PRO</strong> est activé.</p>
  {trial_line}
  <p><strong>3 choses à essayer dès maintenant :</strong></p>
  <ol>
    <li><strong>🔎 Trouver une scène</strong> : choisis ta région et ton style, puis appuie sur « Rechercher » pour voir les établissements qui cherchent des artistes.</li>
    <li><strong>🔔 Créer ton alerte nouvelle scène</strong> : avec les mêmes filtres, clique sur « Créer une alerte » et sois prévenu dès qu'une scène correspond.</li>
    <li><strong>💰 Gérer ta comptabilité</strong> : dans l'onglet « Compta », suis tes cachets concert par concert (payé / en attente), range tes factures (normales et GUSO) et exporte le tout en CSV.</li>
  </ol>
  <p style="margin:28px 0"><a href="{site}/musician?tab=find-stage" style="background:#c026d3;color:#fff;padding:12px 22px;border-radius:999px;text-decoration:none">Trouver ma première scène</a></p>
  <p>Ton badge PRO est déjà visible sur ton profil. Tu peux gérer ou résilier ton abonnement à tout moment depuis ton tableau de bord.</p>
  <p>À très vite sur scène,<br/>L'équipe Jam Connexion</p>
</div>"""
    try:
        await send_email(user["email"], "🎸 Bienvenue dans Jam Connexion PRO : 3 choses à essayer", html)
        logger.info(f"PRO welcome email sent to {user_id}")
    except Exception as e:
        logger.warning(f"PRO welcome email failed {user_id}: {e}")

@router.post("/stripe")
async def stripe_webhook(request: Request):
    """Build 319 — anti-doublon : un événement Stripe déjà traité (même id) n'est jamais rejoué."""
    payload = await request.body()
    try:
        event_id = json.loads(payload).get("id")
    except Exception:
        event_id = None
    result = await _stripe_webhook_inner(request)
    if event_id and isinstance(result, dict) and result.get("status") == "success":
        await db.stripe_events.update_one(
            {"id": event_id},
            {"$setOnInsert": {"id": event_id, "processed_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )
    return result


async def _stripe_webhook_inner(request: Request):
    """Handle Stripe webhook events with signature verification"""
    payload = await request.body()
    sig_header = request.headers.get("Stripe-Signature")
    
    if not STRIPE_WEBHOOK_SECRET:
        logger.error("Webhook Stripe refusé : STRIPE_WEBHOOK_SECRET absent")
        raise HTTPException(status_code=503, detail="Webhook not configured")
    else:
        # Verify webhook signature
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, STRIPE_WEBHOOK_SECRET
            )
        except ValueError as e:
            logger.error(f"Invalid webhook payload: {e}")
            raise HTTPException(status_code=400, detail="Invalid payload")
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid webhook signature: {e}")
            raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Build 313c — un événement Stripe test n'est jamais traité par un serveur live (et inversement)
    from utils.stripe_config import stripe_mode
    if bool(event.get("livemode")) != (stripe_mode() == "live"):
        logger.warning(f"Stripe event {event.id} ignored: livemode={event.get('livemode')} vs server {stripe_mode()}")
        return {"status": "ignored_mode"}

    # Build 319 — signature déjà vérifiée : un événement déjà traité (ou historique marqué) n'est jamais rejoué
    if await db.stripe_events.find_one({"id": event.id}, {"_id": 1}):
        logger.info(f"Stripe event {event.id} déjà traité — ignoré (doublon, signature valide)")
        return {"status": "duplicate"}

    # Build 313 — journal des achats iOS pour les déclarations Apple (n'affecte jamais le traitement Stripe)
    try:
        from utils.apple_reporting import handle_stripe_event
        await handle_stripe_event(db, event)
    except Exception as e:
        logger.error(f"Apple ledger failed for {event.type}: {e}")

    # Handle the event
    try:
        if event.type == 'checkout.session.completed':
            session = event.data.object
            logger.info(f"Processing checkout.session.completed: {session.id}")
            
            # Try to get user_id from client_reference_id or metadata
            user_id = session.get('client_reference_id') or session.get('metadata', {}).get('user_id')
            
            # If no user_id, try to find user by email (for payment links)
            customer_email = session.get('customer_details', {}).get('email') or session.get('customer_email')
            
            user = None
            if user_id:
                user = await db.users.find_one({"id": user_id}, {"_id": 0})
                logger.info(f"Found user by ID: {user_id}")
            elif customer_email:
                user = await db.users.find_one({"email": customer_email}, {"_id": 0})
                if user:
                    logger.info(f"Found user by email: {customer_email}")
                else:
                    logger.warning(f"No user found with email: {customer_email}")
            
            if user:
                # Get subscription details from Stripe
                subscription_id = session.get('subscription')
                subscription = None
                
                update_data = {
                    "subscription_status": "active",
                    "has_active_subscription": True,
                    "subscription_started": datetime.now(timezone.utc).isoformat(),
                    "trial_end": None,  # Clear trial status
                    "trial_days_left": None  # Clear trial days
                }
                
                # If subscription ID exists, store it and get end date
                if subscription_id:
                    try:
                        subscription = stripe.Subscription.retrieve(subscription_id)
                        update_data["stripe_subscription_id"] = subscription_id
                        update_data["stripe_customer_id"] = subscription.customer
                        update_data["subscription_end_date"] = datetime.fromtimestamp(
                            period_end(subscription), tz=timezone.utc
                        ).isoformat()
                        update_data["subscription_cancel_at_period_end"] = subscription.cancel_at_period_end
                        logger.info(f"Retrieved subscription details: {subscription_id}")
                    except Exception as e:
                        logger.error(f"Error retrieving subscription: {e}")
                
                # Update user subscription status
                result = await db.users.update_one(
                    {"id": user["id"]},
                    {"$set": update_data}
                )
                logger.info(f"Subscription activated for user {user['id']} (email: {user['email']}), matched: {result.matched_count}, modified: {result.modified_count}")
                
                if user.get("role") == "musician":
                    await _sync_musician_pro(user["id"], subscription)

                # Update venue subscription status if user is a venue
                if user.get("role") == "venue":
                    await db.venues.update_one(
                        {"user_id": user["id"]},
                        {"$set": {
                            "subscription_status": "active",
                            "trial_end": None,
                            "trial_days_left": None
                        }}
                    )
                    logger.info(f"Updated venue subscription for user {user['id']}")
                    await _sync_venue_sub(user["id"], subscription)
                
                # Update transaction status
                await db.payment_transactions.update_one(
                    {"session_id": session.id},
                    {"$set": {
                        "status": "completed",
                        "payment_status": "paid",
                        "completed_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
            else:
                logger.error(f"Could not find user for checkout session {session.id}. Email: {customer_email}, ID: {user_id}")
        
        elif event.type == 'customer.subscription.deleted':
            # Handle subscription cancellation
            subscription = event.data.object
            customer_id = subscription.customer
            
            # Find user by Stripe customer ID if stored
            user = await db.users.find_one({"stripe_customer_id": customer_id}, {"_id": 0})
            if user:
                await db.users.update_one(
                    {"id": user["id"]},
                    {"$set": {
                        "subscription_status": "cancelled",
                        "has_active_subscription": False,
                        "subscription_cancelled": datetime.now(timezone.utc).isoformat()
                    }}
                )
                logger.info(f"Subscription cancelled for user {user['id']}")
                if user.get("role") == "musician":
                    await _sync_musician_pro(user["id"], subscription)
                elif user.get("role") == "venue":
                    await _sync_venue_sub(user["id"], subscription)

        elif event.type == 'customer.subscription.updated':
            subscription = event.data.object
            try:
                from utils.stripe_config import ensure_subscription_vat
                await asyncio.to_thread(ensure_subscription_vat, subscription)
            except Exception as e:
                logger.error(f"VAT ensure failed: {e}")
            user = await db.users.find_one({"stripe_customer_id": subscription.customer}, {"_id": 0})
            if user and user.get("role") == "musician":
                await _sync_musician_pro(user["id"], subscription)
            elif user and user.get("role") == "venue":
                await _sync_venue_sub(user["id"], subscription)

        elif event.type == 'invoice.payment_succeeded':
            # Build 95.13 — Bonus "1 mois offert au 1er paiement réussi" (anti-triche)
            invoice = event.data.object
            billing_reason = invoice.get("billing_reason")
            subscription_id = invoice.get("subscription")
            customer_email = invoice.get("customer_email")

            logger.info(
                f"invoice.payment_succeeded: reason={billing_reason} sub={subscription_id} email={customer_email}"
            )

            # On applique le bonus UNIQUEMENT au premier paiement d'un abonnement
            if billing_reason != "subscription_create" or not subscription_id:
                return {"status": "success"}

            # Retrouver l'utilisateur (client_reference_id, email, ou stripe_customer_id)
            user = None
            if customer_email:
                user = await db.users.find_one({"email": customer_email}, {"_id": 0})
            if not user and invoice.get("customer"):
                user = await db.users.find_one(
                    {"stripe_customer_id": invoice["customer"]}, {"_id": 0}
                )
            if not user:
                logger.warning(f"Bonus skip: no user for invoice {invoice.get('id')}")
                return {"status": "success"}

            # Anti-triche : bonus déjà appliqué pour ce user ?
            if user.get("bonus_applied") is True:
                logger.info(f"Bonus already applied for user {user['id']}, skipping")
                return {"status": "success"}

            # Récupérer la subscription pour lire metadata + current_period_end
            try:
                subscription = stripe.Subscription.retrieve(subscription_id)
            except Exception as e:
                logger.error(f"Bonus: cannot retrieve subscription {subscription_id}: {e}")
                return {"status": "success"}

            plan_type = (subscription.metadata or {}).get("plan_type", "musician_yearly")
            current_end = period_end(subscription)  # timestamp UTC

            # Étendre de +30 jours via l'API Stripe (trial_end en mode "extend")
            new_end_ts = current_end + 30 * 86400
            try:
                stripe.Subscription.modify(
                    subscription_id,
                    trial_end=new_end_ts,
                    proration_behavior="none",
                )
                logger.info(
                    f"Bonus +30j appliqué: sub={subscription_id} old_end={current_end} new_end={new_end_ts}"
                )
            except Exception as e:
                logger.error(f"Bonus: cannot extend subscription {subscription_id}: {e}")
                return {"status": "success"}

            # Activer PRO côté user + marquer bonus_applied
            new_end_iso = datetime.fromtimestamp(new_end_ts, tz=timezone.utc).isoformat()
            user_update = {
                "bonus_applied": True,
                "bonus_applied_at": datetime.now(timezone.utc).isoformat(),
                "subscription_status": "active",
                "has_active_subscription": True,
                "subscription_end_date": new_end_iso,
                "stripe_subscription_id": subscription_id,
                "stripe_customer_id": subscription.customer,
                "subscription_tier": "pro",
                "plan_type": plan_type,
            }
            await db.users.update_one({"id": user["id"]}, {"$set": user_update})

            # Si venue, activer aussi son doc venue
            if user.get("role") == "venue" or plan_type.startswith("venue"):
                await db.venues.update_one(
                    {"user_id": user["id"]},
                    {"$set": {
                        "subscription_status": "active",
                        "trial_end": None,
                        "trial_days_left": None,
                    }},
                )

            logger.info(f"Bonus 1 mois + PRO activé pour user {user['id']} (plan={plan_type})")
        
        return {"status": "success"}
    
    except Exception as e:
        logger.error(f"Error processing webhook event: {e}")
        raise HTTPException(status_code=500, detail="Webhook processing failed")


# Build 95.13 — Router alias avec le prefix "/webhooks" (pluriel) pour matcher
# la demande de l'agent mobile. Expose exactement le même handler à 2 URLs :
#   - POST /api/webhook/stripe   (existant, historique)
#   - POST /api/webhooks/stripe  (nouveau, demandé par l'agent mobile)
router_plural = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router_plural.post("/stripe")
async def stripe_webhook_alias(request: Request):
    return await stripe_webhook(request)
