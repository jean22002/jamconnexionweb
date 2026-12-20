"""Build 283 — un seul essai gratuit par personne (compte, email même après suppression, carte bancaire)."""
import hashlib
import logging
from datetime import datetime, timezone

import stripe

from utils.stripe_config import get_stripe_key

logger = logging.getLogger(__name__)


def email_hash(email: str) -> str:
    return hashlib.sha256(f"jamconnexion-trial:{(email or '').strip().lower()}".encode()).hexdigest()


async def has_used_trial(db, user_id: str, email: str) -> bool:
    return bool(await db.trial_history.find_one(
        {"$or": [{"user_id": user_id}, {"email_hash": email_hash(email)}]}, {"_id": 1}
    ))


def _card_fingerprint(subscription):
    pm = getattr(subscription, "default_payment_method", None)
    try:
        if pm and isinstance(pm, str):
            pm = stripe.PaymentMethod.retrieve(pm, api_key=get_stripe_key())
        if not pm:
            customer = stripe.Customer.retrieve(subscription.customer, api_key=get_stripe_key())
            pm_id = (customer.get("invoice_settings") or {}).get("default_payment_method")
            pm = stripe.PaymentMethod.retrieve(pm_id, api_key=get_stripe_key()) if pm_id else None
        return ((pm or {}).get("card") or {}).get("fingerprint")
    except Exception as e:
        logger.warning(f"[trial_guard] fingerprint unavailable for {getattr(subscription, 'id', '?')}: {e}")
        return None


async def on_trial_started(db, user_id: str, role: str, subscription) -> bool:
    """Enregistre l'essai ; si la carte a déjà servi à un essai d'une autre personne, termine l'essai (paiement immédiat).
    Retourne True si l'essai a été annulé."""
    if getattr(subscription, "status", None) != "trialing":
        return False
    if await db.trial_history.find_one({"subscription_id": subscription.id}, {"_id": 1}):
        return False
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "email": 1})
    h = email_hash((user or {}).get("email", ""))
    fp = _card_fingerprint(subscription)
    # Déjà eu un essai (même compte / même email, ex. via un lien de paiement direct) ou carte déjà utilisée par une autre personne
    reused = await db.trial_history.find_one({"$or": [{"user_id": user_id}, {"email_hash": h}]}, {"_id": 1})
    if not reused and fp:
        reused = await db.trial_history.find_one({"card_fingerprint": fp}, {"_id": 1})
    ended = False
    if reused:
        try:
            stripe.Subscription.modify(subscription.id, trial_end="now", proration_behavior="none", api_key=get_stripe_key())
            ended = True
            logger.warning(f"[trial_guard] trial ended for {user_id} ({role}): card already used for a trial")
        except Exception as e:
            logger.error(f"[trial_guard] could not end trial {subscription.id}: {e}")
    await db.trial_history.insert_one({
        "user_id": user_id, "role": role, "email_hash": h, "card_fingerprint": fp,
        "subscription_id": subscription.id, "trial_refused": ended,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    if ended:
        from utils.db import create_notification
        await create_notification(
            user_id, "trial_refused", "Essai gratuit déjà utilisé",
            "Cette carte bancaire a déjà bénéficié d'un essai gratuit : votre abonnement démarre dès aujourd'hui.",
        )
    return ended


def signup_trial_end(user: dict):
    """Fin de l'essai offert à l'inscription d'un établissement (None si aucun).
    trial_end est effacé à l'abonnement : on garde signup_trial_end, sinon création + 180 j."""
    from datetime import timedelta
    te = user.get("signup_trial_end") or user.get("trial_end")
    if not te and user.get("role") == "venue" and user.get("created_at"):
        created = user["created_at"] if isinstance(user["created_at"], datetime) else datetime.fromisoformat(str(user["created_at"]).replace("Z", "+00:00"))
        te = (created if created.tzinfo else created.replace(tzinfo=timezone.utc)) + timedelta(days=180)
    if not te:
        return None
    dt = te if isinstance(te, datetime) else datetime.fromisoformat(str(te).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
