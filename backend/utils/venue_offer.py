"""Build 320zj — offre établissement : 200 premiers inscrits = 6 mois, ensuite 3 mois ; +1 mois si annuel."""
import logging
import math
from datetime import datetime, timezone, timedelta

from utils.stripe_config import VENUE_EARLY_LIMIT

logger = logging.getLogger(__name__)
EARLY_DAYS, LATE_DAYS = 180, 90
YEARLY_BONUS_DAYS = 30


DEFAULT_EXCLUDED = ["wendyreynes@gmail.com"]  # Build 324c — comptes test ouverts par le fondateur


async def counter_settings(db) -> dict:
    doc = await db.app_settings.find_one({"id": "venue_counter"}, {"_id": 0}) or {}
    return {"reset_at": doc.get("reset_at"), "excluded_emails": doc.get("excluded_emails", DEFAULT_EXCLUDED),
            "early_offer_active": doc.get("early_offer_active", True) is not False}


async def early_offer_active(db) -> bool:
    """Build 324d — 6 mois tant que l'admin n'a pas basculé l'interrupteur (pas de passage automatique au 200e)."""
    return (await counter_settings(db))["early_offer_active"]


async def counted_venues_query(db) -> dict:
    """Build 324c — seuls les ÉTABLISSEMENTS comptent ; hors comptes de test, emails exclus et inscrits avant la remise à zéro."""
    cfg = await counter_settings(db)
    q = {"role": "venue", "is_test_account": {"$ne": True}, "email": {"$nin": [e.lower() for e in cfg["excluded_emails"]]}}
    if cfg["reset_at"]:
        q["created_at"] = {"$gte": cfg["reset_at"]}
    return q


async def registered_venues(db) -> int:
    return await db.users.count_documents(await counted_venues_query(db))


async def signup_trial_days(db) -> int:
    return EARLY_DAYS if await early_offer_active(db) else LATE_DAYS


def remaining_days(end: datetime) -> int:
    secs = (end - datetime.now(timezone.utc)).total_seconds()
    return math.ceil(secs / 86400) if secs > 0 else 0


def subscription_trial(signup_end: datetime, billing_cycle: str):
    """Jours restants de l'essai d'inscription (+30 j en annuel) -> (jours, timestamp de fin Stripe ou None)."""
    bonus = YEARLY_BONUS_DAYS if billing_cycle == "yearly" else 0
    now = datetime.now(timezone.utc)
    end = max(signup_end, now) + timedelta(days=bonus)
    days = remaining_days(end)
    if not days:
        return 0, None
    # +1 h : Stripe arrondit à la baisse ; fin d'essai à 48 h minimum
    return days, int(max(end + timedelta(hours=1), now + timedelta(hours=49)).timestamp())


async def alert_limit_reached(db) -> None:
    """Email unique à l'admin quand le 200e établissement s'inscrit."""
    count = await registered_venues(db)
    if count < VENUE_EARLY_LIMIT:
        return
    flag = await db.app_settings.find_one_and_update(
        {"key": "venue_early_limit_alert"},
        {"$setOnInsert": {"key": "venue_early_limit_alert", "sent_at": datetime.now(timezone.utc).isoformat(), "count": count}},
        upsert=True,
    )
    if flag:
        return
    from utils.email import send_email
    from utils.winback import SUMMARY_EMAIL
    admins = [SUMMARY_EMAIL]  # Build 320zp — alerte envoyée à la boîte Gmail de Jam Connexion
    html = (
        f"<h2>🎉 {VENUE_EARLY_LIMIT} établissements inscrits sur Jam Connexion</h2>"
        f"<p>Le {count}e établissement vient de s'inscrire.</p>"
        "<p>L'offre de lancement (6 mois gratuits) <strong>reste active tant que vous ne la coupez pas</strong> : "
        "Admin › Inscriptions › « Offre de lancement 6 mois ». Une fois coupée, les nouveaux établissements reçoivent "
        "<strong>3 mois gratuits</strong> (+1 mois s'ils choisissent l'annuel).</p>"
    )
    for email in admins:
        try:
            await send_email(to_email=email, subject=f"Jam Connexion : {VENUE_EARLY_LIMIT} établissements atteints", html_content=html)
        except Exception as e:
            logger.error(f"[venue_offer] alerte admin non envoyée : {e}")
    logger.info(f"[venue_offer] limite {VENUE_EARLY_LIMIT} atteinte ({count}), admins alertés : {len(admins)}")
