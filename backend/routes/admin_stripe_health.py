"""Build 319 — contrôle Stripe en lecture seule (admin) : aucun paiement, aucune écriture, aucun secret renvoyé."""
import os

import stripe
from fastapi import APIRouter, Depends

from routes.reports import get_admin_user
from utils.stripe_config import PORTAL_CONFIGS, PRICE_IDS, get_stripe_key

router = APIRouter(prefix="/admin", tags=["Admin"])


def _check(fn):
    try:
        return {"ok": True, **(fn() or {})}
    except Exception as e:
        return {"ok": False, "error": type(e).__name__}


@router.get("/stripe-health")
async def stripe_health(admin=Depends(get_admin_user)):
    key = get_stripe_key() or ""
    whsec = os.environ.get("STRIPE_WEBHOOK_SECRET") or ""
    key_mode = "live" if key.startswith(("sk_live_", "rk_live_")) else "test" if key.startswith(("sk_test_", "rk_test_")) else "inconnu"
    live = key_mode == "live"

    def _prices():
        if live:
            ok = all(stripe.Price.retrieve(p, api_key=key).active for r in PRICE_IDS.values() for p in r.values())
        else:
            lookups = [f"jc_{r}_{c}" for r, cs in PRICE_IDS.items() for c in cs]
            ok = len(stripe.Price.list(lookup_keys=lookups, active=True, limit=10, api_key=key).data) == len(lookups)
        if not ok:
            raise ValueError("tarif manquant ou inactif")
        return {"actifs": True}

    checks = {
        "compte": _check(lambda: {"livemode": stripe.Balance.retrieve(api_key=key).livemode}),
        "tarifs": _check(_prices),
        "portails_client": _check(lambda: [stripe.billing_portal.Configuration.retrieve(c, api_key=key) for c in PORTAL_CONFIGS.values()] and None) if live else {"ok": True, "note": "portail Stripe par défaut en mode test"},
        "webhooks": _check(lambda: {"endpoints": [{"url": w.url, "statut": w.status} for w in stripe.WebhookEndpoint.list(api_key=key).data]}),
    }
    return {
        "mode_cle": key_mode,
        "secret_webhook_format_ok": whsec.startswith("whsec_") and whsec != key,
        "base": os.environ.get("DB_NAME"),
        "checks": checks,
        "conforme_production": key_mode == "live" and checks["compte"].get("livemode") is True and whsec.startswith("whsec_"),
    }


@router.post("/stripe-events/mark-history")
async def mark_stripe_history(admin=Depends(get_admin_user)):
    """Build 319 — marque les événements Stripe passés (90 j) comme déjà traités, sans les traiter : un renvoi depuis Stripe devient sans effet."""
    from datetime import datetime, timedelta, timezone
    from utils.db import db
    key = get_stripe_key()
    since = int((datetime.now(timezone.utc) - timedelta(days=90)).timestamp())
    now = datetime.now(timezone.utc).isoformat()
    marked = 0
    skipped_pending = 0
    for ev in stripe.Event.list(created={"gte": since}, limit=100, api_key=key).auto_paging_iter():
        # Livraison pas encore confirmée (2xx) par tous les webhooks : on ne marque pas, Stripe pourra le relivrer et il sera traité
        if (ev.get("pending_webhooks") or 0) > 0:
            skipped_pending += 1
            continue
        r = await db.stripe_events.update_one(
            {"id": ev.id},
            {"$setOnInsert": {"id": ev.id, "type": ev.type, "processed_at": now, "source": "historique_livre"}},
            upsert=True,
        )
        marked += 1 if r.upserted_id else 0
        if marked >= 5000:
            break
    total = await db.stripe_events.count_documents({})
    return {"nouveaux_marques": marked, "en_attente_non_marques": skipped_pending, "total_evenements_connus": total}
