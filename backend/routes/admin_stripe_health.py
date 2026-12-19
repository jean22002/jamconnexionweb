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


HANDLED = ("checkout.session.completed", "customer.subscription.updated", "customer.subscription.deleted",
           "invoice.paid", "invoice.payment_succeeded", "charge.refunded")


async def _impact(db, ev) -> dict:
    """Comptes Jam Connexion qu'un traitement de cet événement pourrait toucher (id, email, client Stripe)."""
    obj = ev.data.object
    uid = obj.get("client_reference_id") or (obj.get("metadata") or {}).get("user_id")
    email = ((obj.get("customer_details") or {}).get("email") or obj.get("customer_email") or obj.get("receipt_email") or "").strip()
    cust = obj.get("customer") if isinstance(obj.get("customer"), str) else None
    hits = 0
    if uid:
        hits += await db.users.count_documents({"id": uid})
    if email:
        hits += await db.users.count_documents({"email": {"$regex": f"^{__import__('re').escape(email)}$", "$options": "i"}})
    if cust:
        for c in ("users", "musicians", "venues"):
            hits += await db[c].count_documents({"stripe_customer_id": cust})
    return {"comptes_concernes": hits}


@router.get("/stripe-events/candidates")
async def stripe_event_candidates(admin=Depends(get_admin_user)):
    """Build 319 — lecture seule : anciens événements livrés et sans aucun compte concerné (renvoi sans effet possible)."""
    from utils.db import db
    key = get_stripe_key()
    out = []
    for ev in stripe.Event.list(limit=50, api_key=key).auto_paging_iter():
        if ev.type not in HANDLED or (ev.get("pending_webhooks") or 0) > 0:
            continue
        imp = await _impact(db, ev)
        out.append({"id": ev.id, "type": ev.type, "created": ev.created, "deja_protege": bool(await db.stripe_events.find_one({"id": ev.id})), **imp})
        if len(out) >= 10:
            break
    return {"candidats": [c for c in out if c["comptes_concernes"] == 0], "exclus_compte_concerne": sum(1 for c in out if c["comptes_concernes"])}


@router.post("/stripe-events/{event_id}/protect")
async def protect_one_event(event_id: str, admin=Depends(get_admin_user)):
    """Build 319 — marque UN SEUL événement comme déjà traité, après re-vérification (livré, aucun compte concerné)."""
    from datetime import datetime, timezone
    from fastapi import HTTPException
    from utils.db import db
    ev = stripe.Event.retrieve(event_id, api_key=get_stripe_key())
    if ev.type not in HANDLED or (ev.get("pending_webhooks") or 0) > 0:
        raise HTTPException(status_code=400, detail="Événement non éligible (type non traité ou livraison en attente)")
    if (await _impact(db, ev))["comptes_concernes"]:
        raise HTTPException(status_code=400, detail="Événement lié à un compte existant : non protégé")
    await db.stripe_events.update_one(
        {"id": ev.id},
        {"$setOnInsert": {"id": ev.id, "type": ev.type, "processed_at": datetime.now(timezone.utc).isoformat(), "source": "validation_webhook_unitaire", "by": admin.get("email")}},
        upsert=True,
    )
    return {"protege": ev.id, "type": ev.type}
