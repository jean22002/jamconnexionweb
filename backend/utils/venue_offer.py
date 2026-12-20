"""Build 320zj — offre établissement : 200 premiers inscrits = 6 mois, ensuite 3 mois ; +1 mois si annuel."""
import logging
import math
import os
from datetime import datetime, timezone, timedelta

from utils.stripe_config import VENUE_EARLY_LIMIT

logger = logging.getLogger(__name__)
EARLY_DAYS, LATE_DAYS = 180, 90
YEARLY_BONUS_DAYS = 30


async def registered_venues(db) -> int:
    return await db.users.count_documents({"role": "venue"})


async def signup_trial_days(db) -> int:
    return EARLY_DAYS if await registered_venues(db) < VENUE_EARLY_LIMIT else LATE_DAYS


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


async def admin_emails(db) -> list:
    emails = [u["email"] async for u in db.users.find({"role": "admin"}, {"_id": 0, "email": 1}) if u.get("email")]
    if os.environ.get("ADMIN_EMAIL"):
        emails.append(os.environ["ADMIN_EMAIL"])
    return sorted(set(emails))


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
    admins = await admin_emails(db)
    html = (
        f"<h2>🎉 {VENUE_EARLY_LIMIT} établissements inscrits sur Jam Connexion</h2>"
        f"<p>Le {count}e établissement vient de s'inscrire. L'offre de lancement est terminée.</p>"
        "<p>À partir de maintenant, les nouveaux établissements reçoivent <strong>3 mois gratuits</strong>, "
        "puis l'abonnement mensuel. S'ils choisissent l'abonnement annuel, ils ont <strong>1 mois gratuit de plus</strong>.</p>"
    )
    for email in admins:
        try:
            await send_email(to_email=email, subject=f"Jam Connexion : {VENUE_EARLY_LIMIT} établissements atteints", html_content=html)
        except Exception as e:
            logger.error(f"[venue_offer] alerte admin non envoyée : {e}")
    logger.info(f"[venue_offer] limite {VENUE_EARLY_LIMIT} atteinte ({count}), admins alertés : {len(admins)}")
