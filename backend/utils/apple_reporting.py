"""Build 313 — Déclarations Apple des achats Stripe faits depuis l'app iOS (External Purchase Server API)."""
import csv
import io
import logging
import os
import time
import uuid
from datetime import datetime, timezone, timedelta

import httpx
import jwt
import stripe

from utils.stripe_config import PRICE_IDS, get_stripe_key

logger = logging.getLogger(__name__)

API_URLS = {"production": "https://api.storekit.apple.com", "sandbox": "https://api.storekit-sandbox.apple.com"}
BUNDLE_ID = "com.jamconnexion.mobile"
COMMISSION_WINDOW_MS = 7 * 86400 * 1000
NO_PURCHASE_DELAY_MS = 10 * 86400 * 1000
PRODUCT_IDS = {pid: f"jc.{role}_pro.{cycle}" for role, c in PRICE_IDS.items() for cycle, pid in c.items()}
PRODUCT_LOOKUPS = {f"jc_{role}_{cycle}": f"jc.{role}_pro.{cycle}" for role, c in PRICE_IDS.items() for cycle in c}
PRODUCT_TITLES = {"musician": "Musicien PRO", "venue": "Établissement PRO"}
EVENTS = {"subscription_create": "SUBSCRIPTION_START", "subscription_cycle": "RENEWAL", "subscription_update": "SUBSCRIPTION_CHANGE"}


def _now_ms() -> int:
    return int(time.time() * 1000)


def _iso_ms(iso: str | None) -> int | None:
    return int(datetime.fromisoformat(iso).timestamp() * 1000) if iso else None


def report_mode() -> str:
    mode = os.environ.get("APPLE_REPORTING_MODE", "off")
    return mode if mode in ("off", "sandbox", "production") else "off"


def keys_configured() -> bool:
    return all(os.environ.get(k) for k in ("APPLE_ISSUER_ID", "APPLE_KEY_ID", "APPLE_PRIVATE_KEY"))


def os_channel(os_version: str | None) -> str:
    """api (iOS 26.4+), manual (26.2-26.3), review (version inconnue : rien n'est envoyé automatiquement)."""
    try:
        major, minor = (int(x) for x in (os_version or "").split(".")[:2])
    except ValueError:
        return "review"
    return "api" if (major, minor) >= (26, 4) else "manual"


# ---------- Journal alimenté par Stripe ----------

def _sub_meta(invoice) -> tuple[str | None, dict]:
    parent = invoice.get("parent") or {}
    details = parent.get("subscription_details") or {}
    sub_id = details.get("subscription") or invoice.get("subscription")
    meta = dict(details.get("metadata") or invoice.get("subscription_details", {}).get("metadata") or {})
    return (sub_id if isinstance(sub_id, str) else (sub_id or {}).get("id")), meta


def _invoice_line(invoice) -> dict:
    lines = (invoice.get("lines") or {}).get("data") or [{}]
    return lines[0]


def _price_id(line: dict) -> str | None:
    pricing = (line.get("pricing") or {}).get("price_details") or {}
    return pricing.get("price") or (line.get("price") or {}).get("id")


def _payment_intent(invoice) -> str | None:
    if invoice.get("payment_intent"):
        return invoice["payment_intent"]
    payments = (invoice.get("payments") or {}).get("data")
    if payments is None and invoice.get("amount_paid"):
        try:
            payments = stripe.InvoicePayment.list(invoice=invoice["id"], api_key=get_stripe_key()).data
        except Exception as e:
            logger.warning(f"Apple ledger: InvoicePayment lookup failed {invoice.get('id')}: {e}")
            payments = []
    for p in payments or []:
        pi = (p.get("payment") or {}).get("payment_intent")
        if pi:
            return pi if isinstance(pi, str) else pi.get("id")
    return None


async def _find_token(db, sub_id: str | None, meta: dict) -> dict | None:
    if meta.get("store_platform") == "ios" and meta.get("external_txn_ref"):
        t = await db.external_store_tokens.find_one({"ref": meta["external_txn_ref"], "platform": "ios"}, {"_id": 0, "token_encrypted": 0, "token_encrypted_legacy": 0})
        if t:
            return t
    if sub_id:
        return await db.external_store_tokens.find_one({"stripe_subscription_id": sub_id, "platform": "ios"}, {"_id": 0, "token_encrypted": 0, "token_encrypted_legacy": 0})
    return None


async def record_invoice(db, invoice) -> dict | None:
    """Une ligne par facture Stripe payée d'un abonnement iOS (essai à 0 € inclus). Idempotent."""
    sub_id, meta = _sub_meta(invoice)
    token = await _find_token(db, sub_id, meta)
    if not token:
        return None
    if await db.apple_line_items.find_one({"stripe_invoice_id": invoice["id"]}, {"_id": 1}):
        return None
    line = _invoice_line(invoice)
    period = line.get("period") or {}
    previous = await db.apple_line_items.find({"token_ref": token["ref"], "kind": "buy"}, {"_id": 0}).sort("creation_ms", 1).to_list(500)
    start = previous[0] if previous else None
    event = "SUBSCRIPTION_START" if not start else EVENTS.get(invoice.get("billing_reason"), "SUBSCRIPTION_PAYMENT")
    if event == "SUBSCRIPTION_START" and start:
        event = "SUBSCRIPTION_PAYMENT"
    paid = int(invoice.get("amount_paid") or 0)
    tax = sum(int(t.get("amount") or 0) for t in (invoice.get("total_taxes") or []))
    created_ms = int(((invoice.get("status_transitions") or {}).get("paid_at") or invoice.get("created") or time.time()) * 1000)
    days_before = sum(p["paid_days"] for p in previous)
    p_start, p_end = int(period.get("start") or 0) * 1000, int(period.get("end") or 0) * 1000
    tap_ms = token.get("token_created_ms") or _iso_ms(token.get("created_at"))
    commissionable = start["commissionable"] if start else (created_ms - (tap_ms or created_ms)) <= COMMISSION_WINDOW_MS
    doc = {
        "id": str(uuid.uuid4()), "kind": "buy", "token_ref": token["ref"], "external_purchase_id": token["external_purchase_id"],
        "sandbox": bool(token.get("sandbox")) or invoice.get("livemode") is False, "user_id": token["user_id"], "stripe_invoice_id": invoice["id"],
        "stripe_subscription_id": sub_id, "stripe_payment_intent": _payment_intent(invoice),
        "subscription_event": event, "reference_line_item_id": start["id"] if start else None,
        "creation_ms": created_ms, "period_start_ms": p_start, "period_end_ms": p_end,
        "days_of_paid_service": days_before, "paid_days": round((p_end - p_start) / 86400000) if paid > 0 else 0,
        "amount_incl_milli": paid * 10, "tax_milli": tax * 10, "amount_excl_milli": (paid - tax) * 10,
        "refunded_excl_milli": 0, "product_id": PRODUCT_IDS.get(_price_id(line)) or PRODUCT_LOOKUPS.get(((line.get("price") or {}).get("lookup_key")) or "", _price_id(line) or "jc.unknown"),
        "commissionable": commissionable, "month": datetime.fromtimestamp(created_ms / 1000, timezone.utc).strftime("%Y-%m"),
        "status": "pending", "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        await db.apple_line_items.insert_one({**doc})
    except Exception:
        return None
    await db.external_store_tokens.update_one({"ref": token["ref"]}, {"$set": {"status": "purchased", "stripe_subscription_id": sub_id, "purchased_at": doc["created_at"]}})
    return doc


async def record_refund(db, refund) -> dict | None:
    """Remboursement partiel ou total d'une facture déjà journalisée. Idempotent par remboursement Stripe."""
    if refund.get("status") not in ("succeeded", "pending") or not refund.get("payment_intent"):
        return None
    pi = refund["payment_intent"] if isinstance(refund["payment_intent"], str) else refund["payment_intent"].get("id")
    buy = await db.apple_line_items.find_one({"kind": "buy", "stripe_payment_intent": pi}, {"_id": 0})
    if not buy or await db.apple_line_items.find_one({"stripe_refund_id": refund["id"]}, {"_id": 1}):
        return None
    amount = int(refund.get("amount") or 0) * 10
    tax = round(amount * buy["tax_milli"] / buy["amount_incl_milli"]) if buy["amount_incl_milli"] else 0
    excl = amount - tax
    net_after = max(buy["amount_excl_milli"] - buy["refunded_excl_milli"] - excl, 0)
    created_ms = int((refund.get("created") or time.time()) * 1000)
    doc = {
        "id": str(uuid.uuid4()), "kind": "refund", "token_ref": buy["token_ref"], "external_purchase_id": buy["external_purchase_id"],
        "sandbox": buy["sandbox"], "user_id": buy["user_id"], "stripe_refund_id": refund["id"], "stripe_invoice_id": None,
        "reference_line_item_id": buy["id"], "creation_ms": created_ms, "amount_incl_milli": amount, "tax_milli": tax,
        "amount_excl_milli": excl, "net_excl_milli": net_after, "full_refund": net_after == 0, "product_id": buy["product_id"],
        "commissionable": buy["commissionable"], "month": datetime.fromtimestamp(created_ms / 1000, timezone.utc).strftime("%Y-%m"),
        "status": "pending", "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        await db.apple_line_items.insert_one({**doc})
    except Exception:
        return None
    await db.apple_line_items.update_one({"id": buy["id"]}, {"$inc": {"refunded_excl_milli": excl}})
    return doc


async def handle_stripe_event(db, event) -> None:
    obj = event.data.object
    if event.type in ("invoice.paid", "invoice.payment_succeeded"):
        await record_invoice(db, obj)
    elif event.type == "checkout.session.completed":
        meta = obj.get("metadata") or {}
        if meta.get("store_platform") == "ios" and meta.get("external_txn_ref") and obj.get("subscription"):
            sub = obj["subscription"] if isinstance(obj["subscription"], str) else obj["subscription"].get("id")
            await db.external_store_tokens.update_one({"ref": meta["external_txn_ref"]}, {"$set": {"stripe_subscription_id": sub, "checkout_completed_at": datetime.now(timezone.utc).isoformat()}})
    elif event.type == "charge.refunded":
        for r in ((obj.get("refunds") or {}).get("data") or []):
            await record_refund(db, r)
    elif event.type in ("refund.created", "refund.updated"):
        await record_refund(db, obj)
    elif event.type == "customer.subscription.deleted":
        await db.external_store_tokens.update_one({"stripe_subscription_id": obj.get("id"), "platform": "ios"}, {"$set": {"subscription_ended_at": datetime.now(timezone.utc).isoformat()}})


async def sync_refunds(db, days: int = 40) -> int:
    """Lecture seule Stripe : rattrape les remboursements des factures iOS (aucune écriture chez Stripe)."""
    if not await db.apple_line_items.count_documents({"kind": "buy", "amount_incl_milli": {"$gt": 0}}, limit=1):
        return 0
    since = int(time.time()) - days * 86400
    n = 0
    for r in stripe.Refund.list(created={"gte": since}, limit=100, api_key=get_stripe_key()).auto_paging_iter():
        if await record_refund(db, r):
            n += 1
    return n


# ---------- Rapports Apple ----------

def line_payload(line: dict) -> dict:
    common = {
        "lineItemId": line["id"], "creationDate": line["creation_ms"], "pricingCurrency": "EUR", "reportingCurrency": "EUR",
        "amountTaxExclusive": line["amount_excl_milli"], "amountTaxInclusive": line["amount_incl_milli"],
        "taxAmount": line["tax_milli"], "taxCountry": "FRA",
    }
    if line["kind"] == "refund":
        return {**common, "referenceLineItemId": line["reference_line_item_id"], "netAmountTaxExclusive": line["net_excl_milli"], "eventType": "REFUND"}
    body = {
        **common, "subscriptionEvent": line["subscription_event"], "subscriptionStartDate": line["period_start_ms"],
        "subscriptionEndDate": line["period_end_ms"], "subscriptionDaysOfPaidService": line["days_of_paid_service"],
        "netAmountTaxExclusive": line["amount_excl_milli"], "productIdentifier": line["product_id"], "quantity": 1,
        "eventType": "BUY", "productType": "SUBSCRIPTION",
    }
    if line.get("reference_line_item_id"):
        body["referenceLineItemId"] = line["reference_line_item_id"]
    return body


def _private_key() -> str:
    """Accepte le .p8 complet ou seulement son contenu (lignes BEGIN/END retirées par le formulaire)."""
    raw = os.environ["APPLE_PRIVATE_KEY"].replace("\\n", "\n").strip()
    if "BEGIN PRIVATE KEY" in raw and "\n" in raw:
        return raw
    body = "".join(raw.replace("-----BEGIN PRIVATE KEY-----", "").replace("-----END PRIVATE KEY-----", "").split())
    return "-----BEGIN PRIVATE KEY-----\n" + "\n".join(body[i:i + 64] for i in range(0, len(body), 64)) + "\n-----END PRIVATE KEY-----\n"


def _jwt() -> str:
    key = _private_key()
    now = int(time.time())
    return jwt.encode({"iss": os.environ["APPLE_ISSUER_ID"], "iat": now, "exp": now + 1200, "aud": "appstoreconnect-v1", "bid": BUNDLE_ID},
                      key, algorithm="ES256", headers={"kid": os.environ["APPLE_KEY_ID"], "typ": "JWT"})


async def _apple(method: str, env: str, path: str, body: dict | None = None) -> httpx.Response:
    async with httpx.AsyncClient(timeout=20) as c:
        return await c.request(method, f"{API_URLS[env]}/externalPurchase/v1/reports{path}", json=body,
                               headers={"Authorization": f"Bearer {_jwt()}"})


async def _prepare_reports(db, now_ms: int) -> int:
    """Crée (une seule fois) les rapports à envoyer : lignes en attente, jetons sans achat expirés."""
    created = 0
    pending_refs = await db.apple_line_items.distinct("token_ref", {"status": "pending", "report_id": None})
    for ref in pending_refs:
        lines = await db.apple_line_items.find({"token_ref": ref, "status": "pending", "report_id": None}, {"_id": 0, "id": 1}).to_list(500)
        created += await _new_report(db, ref, "LINE_ITEM", [l["id"] for l in lines])
    async for t in db.external_store_tokens.find({"platform": "ios", "status": {"$in": ["unused", "checkout_started"]}, "no_purchase_reported": {"$ne": True}}, {"_id": 0, "token_encrypted": 0, "token_encrypted_legacy": 0}):
        expires = t.get("token_expires_ms") or ((_iso_ms(t.get("created_at")) or now_ms) + NO_PURCHASE_DELAY_MS)
        if expires < now_ms and not await db.apple_line_items.count_documents({"token_ref": t["ref"]}, limit=1):
            if await _new_report(db, t["ref"], "NO_LINE_ITEM", []):
                await db.external_store_tokens.update_one({"ref": t["ref"]}, {"$set": {"no_purchase_reported": True, "status": "no_purchase"}})
                created += 1
    return created


async def _new_report(db, ref: str, status: str, line_ids: list) -> int:
    token = await db.external_store_tokens.find_one({"ref": ref}, {"_id": 0, "external_purchase_id": 1, "sandbox": 1, "os_version": 1, "report_channel": 1})
    if not token:
        return 0
    rid = str(uuid.uuid4())
    channel = token.get("report_channel") or os_channel(token.get("os_version"))
    await db.apple_reports.insert_one({
        "request_id": rid, "token_ref": ref, "external_purchase_id": token["external_purchase_id"], "status_sent": status,
        "line_ids": line_ids, "env": "sandbox" if token.get("sandbox") else "production", "channel": channel,
        "state": "pending", "attempts": 0, "created_at": datetime.now(timezone.utc).isoformat(),
    })
    if line_ids:
        await db.apple_line_items.update_many({"id": {"$in": line_ids}}, {"$set": {"report_id": rid}})
    return 1


async def _send_report(db, rep: dict) -> str:
    lines = await db.apple_line_items.find({"id": {"$in": rep["line_ids"]}}, {"_id": 0}).sort("creation_ms", 1).to_list(500)
    body = {"requestIdentifier": rep["request_id"], "externalPurchaseId": rep["external_purchase_id"], "status": rep["status_sent"]}
    if rep["status_sent"] == "LINE_ITEM":
        body["lineItems"] = [line_payload(l) for l in lines]
    now = datetime.now(timezone.utc).isoformat()
    try:
        if rep.get("state") == "uncertain":
            check = await _apple("GET", rep["env"], f"/{rep['request_id']}")
            if check.status_code == 200:
                return await _mark_sent(db, rep, now)
        r = await _apple("PUT", rep["env"], "", body)
    except Exception as e:
        await db.apple_reports.update_one({"request_id": rep["request_id"]}, {"$set": {"state": "uncertain", "error": str(e)[:300], "last_attempt_at": now}, "$inc": {"attempts": 1}})
        return "uncertain"
    if r.status_code == 200:
        return await _mark_sent(db, rep, now)
    state = "retry" if r.status_code in (429, 500, 502, 503, 504) else "failed"
    await db.apple_reports.update_one({"request_id": rep["request_id"]}, {"$set": {"state": state, "http_status": r.status_code, "error": r.text[:1000], "last_attempt_at": now}, "$inc": {"attempts": 1}})
    if state == "failed":
        await db.apple_line_items.update_many({"id": {"$in": rep["line_ids"]}}, {"$set": {"status": "failed"}})
    return state


async def _mark_sent(db, rep: dict, now: str) -> str:
    await db.apple_reports.update_one({"request_id": rep["request_id"]}, {"$set": {"state": "sent", "sent_at": now, "error": None}, "$inc": {"attempts": 1}})
    await db.apple_line_items.update_many({"id": {"$in": rep["line_ids"]}}, {"$set": {"status": "reported", "reported_at": now}})
    return "sent"


async def run_reporting(db, trigger: str = "cron") -> dict:
    mode = report_mode()
    summary = {"mode": mode, "keys": keys_configured(), "trigger": trigger, "refunds_synced": 0, "prepared": 0, "sent": 0, "failed": 0, "waiting": 0, "manual": 0, "review": 0, "errors": []}
    if mode == "off":
        summary["at"] = datetime.now(timezone.utc).isoformat()
        summary["note"] = "Déclarations désactivées (APPLE_REPORTING_MODE=off) : rien n'a été préparé ni envoyé."
        return summary
    try:
        summary["refunds_synced"] = await sync_refunds(db)
    except Exception as e:
        summary["errors"].append(f"Synchronisation des remboursements Stripe impossible : {str(e)[:200]}")
    summary["notifications_recovered"] = 0
    if summary["keys"]:
        for env in (["sandbox", "production"] if mode == "production" else ["sandbox"]):
            try:
                summary["notifications_recovered"] += await sync_notification_history(db, env)
            except Exception as e:
                summary["errors"].append(f"Historique des notifications Apple ({env}) indisponible : {str(e)[:150]}")
    summary["prepared"] = await _prepare_reports(db, _now_ms())
    async for rep in db.apple_reports.find({"state": {"$in": ["pending", "retry", "uncertain"]}}, {"_id": 0}):
        if rep["channel"] != "api":
            summary["manual" if rep["channel"] == "manual" else "review"] += 1
            continue
        allowed = mode == "production" or (mode == "sandbox" and rep["env"] == "sandbox")
        if not allowed or not summary["keys"]:
            summary["waiting"] += 1
            continue
        state = await _send_report(db, rep)
        summary["sent" if state == "sent" else "failed" if state == "failed" else "waiting"] += 1
    failed_total = await db.apple_reports.count_documents({"state": "failed"})
    if summary["failed"] or failed_total:
        summary["errors"].append(f"{failed_total} déclaration(s) refusée(s) par Apple à corriger.")
    if mode != "off" and not summary["keys"] and summary["waiting"]:
        summary["errors"].append("Clés Apple absentes : les déclarations ne peuvent pas être envoyées.")
    today = datetime.now(timezone.utc)
    if today.day >= 10:
        first = today.replace(day=1).strftime("%Y-%m")
        late = await db.apple_line_items.count_documents({"status": {"$ne": "reported"}, "month": {"$lt": first}, "sandbox": False})
        if late:
            summary["errors"].append(f"{late} transaction(s) du mois précédent non déclarée(s) : échéance Apple le 15.")
    summary["at"] = today.isoformat()
    await db.apple_runs.insert_one({**summary})
    summary.pop("_id", None)
    if summary["errors"]:
        await _alert_admin(summary)
    return summary


async def _alert_admin(summary: dict) -> None:
    from utils.email import send_email
    to = os.environ.get("HEALTH_ALERT_EMAIL")
    if not to:
        return
    items = "".join(f"<li>{e}</li>" for e in summary["errors"])
    html = (f"<h2>Déclarations Apple : action requise</h2><ul>{items}</ul>"
            f"<p>Mode : {summary['mode']} · envoyées : {summary['sent']} · en attente : {summary['waiting']}</p>"
            "<p>Détails : Administration → Déclarations Apple.</p>")
    try:
        await send_email(to, "⚠️ Jam Connexion — échec des déclarations Apple", html,
                         idempotency_key=f"apple-report-alert-{summary['at'][:10]}")
    except Exception as e:
        logger.error(f"Apple alert email failed: {e}")


# ---------- Commission estimée et export manuel ----------

async def commission_rate(db, line: dict) -> float:
    setting = await db.settings.find_one({"key": "apple_commission"}, {"_id": 0}) or {}
    reduced = setting.get("small_business") or line.get("days_of_paid_service", 0) >= 365
    return 0.10 if reduced else 0.15


async def estimate_commission(db, month: str | None = None) -> dict:
    q = {"commissionable": True, "sandbox": False}
    if month:
        q["month"] = month
    total = 0.0
    async for l in db.apple_line_items.find(q, {"_id": 0}):
        sign = -1 if l["kind"] == "refund" else 1
        total += sign * l["amount_excl_milli"] / 1000 * await commission_rate(db, l)
    return {"month": month, "estimated_eur": round(total, 2)}


CSV_HEADER = ["Transaction Date", "SKU", "Title", "App Apple ID", "Product Type Identifier", "Country of Sale", "Quantity",
              "Customer Price", "Sale Amount", "Customer Currency", "Tax Amount", "Sale or Return", "Order Type",
              "Subscription Duration", "Subscription Start Date", "Original SKU", "Original Title", "Days of Paid Service",
              "Greater than One Year of Paid Service"]


async def manual_csv(db, month: str) -> str:
    """Modèle Apple « Developer Transaction Level Report_EEA » pour iOS 26.2 et 26.3."""
    refs = [r["token_ref"] for r in await db.apple_reports.find({"channel": "manual"}, {"_id": 0, "token_ref": 1}).to_list(5000)]
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Legal Entity Name", os.environ.get("APPLE_LEGAL_ENTITY", "")])
    w.writerow(["Month and Year", month[5:7] + month[:4]])
    w.writerow(CSV_HEADER)
    async for l in db.apple_line_items.find({"token_ref": {"$in": refs}, "month": month, "sandbox": False}, {"_id": 0}).sort("creation_ms", 1):
        start = l if l["kind"] == "buy" and not l.get("reference_line_item_id") else await db.apple_line_items.find_one({"id": l.get("reference_line_item_id")}, {"_id": 0}) or l
        role = "musician" if ".musician_" in l["product_id"] else "venue"
        refund = l["kind"] == "refund"
        price = l["amount_incl_milli"] / 1000
        w.writerow([
            datetime.fromtimestamp(l["creation_ms"] / 1000, timezone.utc).strftime("%m/%d/%Y"), l["product_id"], PRODUCT_TITLES[role],
            os.environ.get("APPLE_APP_APPLE_ID", ""), "IAY", "FR", -1 if refund else 1, f"{price:.2f}", f"{-price if refund else price:.2f}",
            "EUR", f"{l['tax_milli'] / 1000:.2f}", "R" if refund else "S", "", "1 Year" if l["product_id"].endswith("yearly") else "1 Month",
            datetime.fromtimestamp(start["creation_ms"] / 1000, timezone.utc).strftime("%m/%d/%Y"), "", "",
            l.get("days_of_paid_service", start.get("days_of_paid_service", 0)), "Y" if l.get("days_of_paid_service", 0) >= 365 else "N",
        ])
    return out.getvalue()


async def ensure_indexes(db) -> None:
    await db.apple_line_items.create_index("id", unique=True)
    await db.apple_line_items.create_index("stripe_invoice_id", unique=True, partialFilterExpression={"stripe_invoice_id": {"$type": "string"}})
    await db.apple_line_items.create_index("stripe_refund_id", unique=True, partialFilterExpression={"stripe_refund_id": {"$type": "string"}})
    await db.apple_reports.create_index("request_id", unique=True)
    await db.apple_notifications.create_index("uuid", unique=True)


# ---------- Notifications App Store Server V2 (jetons externes non déclarés) ----------

CERTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "certs")


def _verifier(env: str):
    from appstoreserverlibrary.models.Environment import Environment
    from appstoreserverlibrary.signed_data_verifier import SignedDataVerifier
    roots = [open(os.path.join(CERTS_DIR, f), "rb").read() for f in sorted(os.listdir(CERTS_DIR)) if f.endswith(".cer")]
    app_id = int(os.environ["APPLE_APP_APPLE_ID"]) if env == "production" else None
    return SignedDataVerifier(roots, True, Environment.PRODUCTION if env == "production" else Environment.SANDBOX, BUNDLE_ID, app_id)


def decode_notification(signed_payload: str):
    """Vérifie la signature Apple (chaîne jusqu'aux racines Apple) ; essaie production puis sandbox."""
    last = None
    for env in ("production", "sandbox"):
        try:
            return _verifier(env).verify_and_decode_notification(signed_payload)
        except Exception as e:
            last = e
    raise ValueError(f"Signature Apple invalide : {type(last).__name__}")


async def process_notification(db, payload) -> str:
    uid = payload.notificationUUID
    try:
        await db.apple_notifications.insert_one({"uuid": uid, "type": str(payload.rawNotificationType or payload.notificationType),
                                                 "subtype": str(payload.rawSubtype or payload.subtype),
                                                 "env": "sandbox" if "Sandbox" in str(getattr(getattr(payload, "data", None), "rawEnvironment", "") or "") else "production",
                                                 "received_at": datetime.now(timezone.utc).isoformat()})
    except Exception:
        return "duplicate"
    ept = payload.externalPurchaseToken
    if (payload.rawNotificationType or "") != "EXTERNAL_PURCHASE_TOKEN" or not ept:
        return "ignored"
    epid = ept.externalPurchaseId
    await db.apple_notifications.update_one({"uuid": uid}, {"$set": {"external_purchase_id": epid}})
    token = await db.external_store_tokens.find_one({"platform": "ios", "external_purchase_id": epid}, {"_id": 0, "ref": 1, "status": 1, "no_purchase_reported": 1})
    if token:
        has_lines = await db.apple_line_items.count_documents({"token_ref": token["ref"]}, limit=1)
        if has_lines or token.get("no_purchase_reported") or await db.apple_reports.count_documents({"token_ref": token["ref"]}, limit=1):
            return "already_handled"
        await _new_report(db, token["ref"], "NO_LINE_ITEM", [])
        await db.external_store_tokens.update_one({"ref": token["ref"]}, {"$set": {"no_purchase_reported": True, "status": "no_purchase"}})
        return "no_line_item"
    ref = str(uuid.uuid4())
    await db.external_store_tokens.insert_one({
        "ref": ref, "platform": "ios", "user_id": None, "external_purchase_id": epid, "sandbox": epid.startswith("SANDBOX"),
        "token_type": (ept.tokenType or "").lower() or None, "token_created_ms": ept.tokenCreationDate,
        "token_expires_ms": getattr(ept, "tokenExpirationDate", None), "status": "unrecognized", "no_purchase_reported": True,
        "source": "apple_notification", "created_at": datetime.now(timezone.utc).isoformat(),
    })
    await _new_report(db, ref, "UNRECOGNIZED_TOKEN", [])
    return "unrecognized"


async def sync_notification_history(db, env: str, days: int = 30) -> int:
    """Rattrape les notifications Apple manquées (serveur indisponible)."""
    end = _now_ms()
    body, n = {"startDate": end - days * 86400000, "endDate": end}, 0
    url = {"production": "https://api.storekit.itunes.apple.com", "sandbox": "https://api.storekit-sandbox.itunes.apple.com"}[env]
    token = None
    async with httpx.AsyncClient(timeout=20) as c:
        for _ in range(20):
            r = await c.post(f"{url}/inApps/v1/notifications/history", params={"paginationToken": token} if token else None,
                             json=body, headers={"Authorization": f"Bearer {_jwt()}"})
            r.raise_for_status()
            data = r.json()
            for item in data.get("notificationHistory") or []:
                try:
                    if await process_notification(db, decode_notification(item["signedPayload"])) not in ("duplicate", "ignored"):
                        n += 1
                except ValueError as e:
                    logger.error(f"Apple history item rejected: {e}")
            token = data.get("paginationToken")
            if not data.get("hasMore"):
                break
    return n
