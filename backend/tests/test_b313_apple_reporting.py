"""Build 313 — tests des déclarations Apple (aucun appel Stripe ni Apple réel ; données de test supprimées à la fin)."""
import asyncio
import base64
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import dotenv_values

os.environ.update({k: v for k, v in dotenv_values(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")).items() if k not in os.environ})
from motor.motor_asyncio import AsyncIOMotorClient
import stripe

import utils.apple_reporting as ar
import utils.store_tokens as st

PFX = "b313test-"
RESULTS = []


def check(name, cond, info=""):
    RESULTS.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f" — {info}" if info and not cond else ""))


def fake_token(epid, created_ms=None):
    return base64.urlsafe_b64encode(json.dumps({"appAppleId": 1, "bundleId": "com.jamconnexion.mobile", "tokenCreationDate": created_ms or int(time.time() * 1000), "externalPurchaseId": epid}).encode()).decode().rstrip("=")


def invoice(inv_id, ref, sub, reason, paid, tax, start, days, pi=None, price="price_1Ts4y5BykagrgoTUpDjrgOhS"):
    return {"id": inv_id, "billing_reason": reason, "amount_paid": paid, "total_taxes": [{"amount": tax}] if tax else [],
            "status_transitions": {"paid_at": start}, "created": start,
            "parent": {"subscription_details": {"subscription": sub, "metadata": {"store_platform": "ios", "external_txn_ref": ref}}},
            "lines": {"data": [{"period": {"start": start, "end": start + days * 86400}, "pricing": {"price_details": {"price": price}}}]},
            "payments": {"data": [{"payment": {"payment_intent": pi}}] if pi else []}}


class FakeResp:
    def __init__(self, code, text="{}"):
        self.status_code, self.text = code, text


async def main():
    if os.environ.get("DB_NAME") != "jamconnexion_test" or os.environ.get("MONGO_URL_OVERRIDE"):
        raise SystemExit("⛔ test_b313 refusé : base de test jamconnexion_test obligatoire (jamais la production)")
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])["jamconnexion_test"]
    await ar.ensure_indexes(db)
    user = PFX + uuid.uuid4().hex[:8]
    await db.users.insert_one({"id": user, "email": f"{user}@jamconnexion-test.fr", "is_test_account": True})
    alerts, calls = [], []

    async def fake_alert(summary):
        alerts.append(summary)
    ar._alert_admin = fake_alert

    async def no_refund_sync(db_, days=40):
        return 0
    ar.sync_refunds = no_refund_sync

    async def no_history(db_, env, days=30):
        return 0
    ar.sync_notification_history = no_history
    try:
        # 1. Jeton iOS sandbox + version d'iOS, chiffrement nouvelle clé
        now = int(time.time())
        epid = f"SANDBOX_{PFX}{uuid.uuid4().hex[:6]}"
        tok = fake_token(epid, (now - 3600) * 1000)
        rec = await st.register_token(db, user, "ios", tok, "acquisition", "26.4.1")
        stored = await db.external_store_tokens.find_one({"ref": rec["ref"]})
        check("jeton enregistré avec os_version et clé v2", stored["os_version"] == "26.4.1" and stored["key_version"] == 2)
        check("jeton déchiffrable", st.decrypt_token(stored) == tok)
        check("réponse sans jeton chiffré", "token_encrypted" not in rec)
        again = await st.register_token(db, user, "ios", tok, "acquisition")
        check("même jeton envoyé deux fois : pas de doublon", again["ref"] == rec["ref"] and await db.external_store_tokens.count_documents({"external_purchase_id": epid}) == 1)

        # 2. Verrou anti double paiement iOS
        body = {"store_platform": "ios", "external_purchase_token": tok, "external_token_type": "acquisition", "os_version": "26.4.1"}
        r = await asyncio.gather(st.checkout_store_context(db, user, body), st.checkout_store_context(db, user, body), return_exceptions=True)
        codes = sorted(getattr(x, "status_code", 200) for x in r)
        check("deux paiements iOS simultanés : un seul accepté (409 CHECKOUT_IN_PROGRESS)", codes == [200, 409], str(codes))
        web = await st.checkout_store_context(db, user, {})
        check("site web inchangé (store_platform web, sans verrou)", web == {"store_platform": "web"})

        # 3. Journal : essai gratuit, paiements, renouvellement, doublons
        sub = f"sub_{PFX}{uuid.uuid4().hex[:6]}"
        t0 = now - 70 * 86400
        start = await ar.record_invoice(db, invoice(f"in_{PFX}a{now}", rec["ref"], sub, "subscription_create", 0, 0, t0, 60))
        check("essai gratuit : SUBSCRIPTION_START à 0 €", start and start["subscription_event"] == "SUBSCRIPTION_START" and start["amount_incl_milli"] == 0 and start["days_of_paid_service"] == 0)
        dup = await ar.record_invoice(db, invoice(f"in_{PFX}a{now}", rec["ref"], sub, "subscription_create", 0, 0, t0, 60))
        check("même facture reçue deux fois : ignorée", dup is None)
        p1 = await ar.record_invoice(db, invoice(f"in_{PFX}b{now}", rec["ref"], sub, "subscription_cycle", 499, 83, t0 + 60 * 86400, 30, pi=f"pi_{PFX}1{now}"))
        check("1er paiement après essai : RENEWAL 4,99 € dont 0,83 € TVA", p1["subscription_event"] == "RENEWAL" and p1["amount_incl_milli"] == 4990 and p1["tax_milli"] == 830 and p1["amount_excl_milli"] == 4160)
        check("jours payés : l'essai n'est pas compté", p1["days_of_paid_service"] == 0 and p1["reference_line_item_id"] == start["id"])
        p2 = await ar.record_invoice(db, invoice(f"in_{PFX}c{now}", rec["ref"], sub, "subscription_cycle", 499, 83, t0 + 90 * 86400, 30, pi=f"pi_{PFX}2{now}"))
        check("renouvellement suivant : 30 jours payés cumulés", p2["days_of_paid_service"] == 30)
        check("essai démarré dans les 7 jours du clic : commissionnable, hérité par les renouvellements", start["commissionable"] and p1["commissionable"] and p2["commissionable"])
        tok_doc = await db.external_store_tokens.find_one({"ref": rec["ref"]})
        check("jeton lié à l'abonnement Stripe", tok_doc["status"] == "purchased" and tok_doc["stripe_subscription_id"] == sub)
        other = await ar.record_invoice(db, {**invoice(f"in_{PFX}w{now}", "x", "sub_web", "subscription_create", 499, 83, now, 30), "parent": {"subscription_details": {"subscription": f"sub_{PFX}web", "metadata": {"store_platform": "web"}}}})
        check("facture d'un abonnement web : non journalisée", other is None)

        # 4. Remboursements partiel puis total
        rf1 = await ar.record_refund(db, {"id": f"re_{PFX}1{now}", "status": "succeeded", "payment_intent": f"pi_{PFX}2{now}", "amount": 200, "created": now})
        check("remboursement partiel 2 € : TVA au prorata, net restant", rf1 and rf1["amount_incl_milli"] == 2000 and rf1["tax_milli"] == 333 and rf1["net_excl_milli"] == 4160 - 1667 and not rf1["full_refund"])
        rf_dup = await ar.record_refund(db, {"id": f"re_{PFX}1{now}", "status": "succeeded", "payment_intent": f"pi_{PFX}2{now}", "amount": 200, "created": now})
        check("même remboursement reçu deux fois : ignoré", rf_dup is None)
        rf2 = await ar.record_refund(db, {"id": f"re_{PFX}2{now}", "status": "succeeded", "payment_intent": f"pi_{PFX}2{now}", "amount": 299, "created": now})
        check("remboursement du solde : total, net à 0", rf2["full_refund"] and rf2["net_excl_milli"] == 0)
        pay = ar.line_payload(rf2)
        check("format Apple RefundLineItem", pay["eventType"] == "REFUND" and pay["referenceLineItemId"] == p2["id"] and pay["taxCountry"] == "FRA")
        bp = ar.line_payload(p1)
        need = {"lineItemId", "creationDate", "subscriptionEvent", "subscriptionStartDate", "subscriptionEndDate", "subscriptionDaysOfPaidService", "pricingCurrency", "reportingCurrency", "amountTaxExclusive", "amountTaxInclusive", "netAmountTaxExclusive", "taxAmount", "taxCountry", "productIdentifier", "quantity", "eventType", "productType"}
        check("format Apple SubscriptionBuyLineItem complet", need <= set(bp) and bp["productIdentifier"] == "jc.musician_pro.monthly")

        # 5. Webhook Stripe → journal
        ev = stripe.Event.construct_from({"id": "evt_t", "type": "invoice.paid", "data": {"object": invoice(f"in_{PFX}d{now}", rec["ref"], sub, "subscription_cycle", 499, 83, t0 + 120 * 86400, 30, pi=f"pi_{PFX}3{now}")}}, "k")
        await ar.handle_stripe_event(db, ev)
        check("webhook invoice.paid journalisé", await db.apple_line_items.count_documents({"stripe_invoice_id": f"in_{PFX}d{now}"}) == 1)
        ev2 = stripe.Event.construct_from({"id": "evt_t2", "type": "invoice.payment_succeeded", "data": {"object": invoice(f"in_{PFX}d{now}", rec["ref"], sub, "subscription_cycle", 499, 83, t0 + 120 * 86400, 30)}}, "k")
        await ar.handle_stripe_event(db, ev2)
        check("invoice.paid + invoice.payment_succeeded pour la même facture : une seule ligne", await db.apple_line_items.count_documents({"stripe_invoice_id": f"in_{PFX}d{now}"}) == 1)

        # 6. Jeton sans achat, jeton manuel (iOS 26.2), jeton version inconnue
        old = (now - 11 * 86400) * 1000
        rec_np = await st.register_token(db, user, "ios", fake_token(f"SANDBOX_{PFX}np{now}", old), "services", "26.4")
        await db.external_store_tokens.update_one({"ref": rec_np["ref"]}, {"$set": {"token_expires_ms": old + 86400000}})
        rec_man = await st.register_token(db, user, "ios", fake_token(f"{PFX}man{now}", (now - 86400) * 1000), "acquisition", "26.2")
        await ar.record_invoice(db, invoice(f"in_{PFX}m{now}", rec_man["ref"], f"sub_{PFX}m", "subscription_create", 999, 167, now - 86400, 30, pi=f"pi_{PFX}m{now}", price="price_1Ts50gBykagrgoTUYVtaNj8T"))
        rec_unk = await st.register_token(db, user, "ios", fake_token(f"SANDBOX_{PFX}unk{now}"), "acquisition")
        await ar.record_invoice(db, invoice(f"in_{PFX}u{now}", rec_unk["ref"], f"sub_{PFX}u", "subscription_create", 0, 0, now, 60))

        # 7. Mode off : rien n'est préparé ni envoyé
        os.environ["APPLE_REPORTING_MODE"] = "off"
        s0 = await ar.run_reporting(db, "test")
        check("mode off : aucun rapport créé", s0["prepared"] == 0 and await db.apple_reports.count_documents({"token_ref": rec["ref"]}) == 0)

        # 8. Mode sandbox, clés absentes → attente + alerte
        os.environ["APPLE_REPORTING_MODE"] = "sandbox"
        for k in ("APPLE_ISSUER_ID", "APPLE_KEY_ID", "APPLE_PRIVATE_KEY"):
            os.environ.pop(k, None)
        s1 = await ar.run_reporting(db, "test")
        reps = {r["token_ref"]: r async for r in db.apple_reports.find({"token_ref": {"$in": [rec["ref"], rec_np["ref"], rec_man["ref"], rec_unk["ref"]]}}, {"_id": 0})}
        check("rapport LINE_ITEM préparé (5 lignes du jeton)", reps[rec["ref"]]["status_sent"] == "LINE_ITEM" and len(reps[rec["ref"]]["line_ids"]) == 6)
        check("jeton sans achat expiré : NO_LINE_ITEM", reps[rec_np["ref"]]["status_sent"] == "NO_LINE_ITEM")
        check("iOS 26.2 : canal manuel (non envoyé)", reps[rec_man["ref"]]["channel"] == "manual")
        check("version inconnue : à vérifier (non envoyé)", reps[rec_unk["ref"]]["channel"] == "review")
        check("clés absentes : alerte administrateur", any("Clés Apple absentes" in e for e in s1["errors"]) and alerts)

        # 9. Envoi simulé : 200, puis nouvelle transaction, 400, 500, coupure réseau puis vérification
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import serialization
        pem = ec.generate_private_key(ec.SECP256R1()).private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
        os.environ.update({"APPLE_ISSUER_ID": "test-issuer", "APPLE_KEY_ID": "TESTKEY", "APPLE_PRIVATE_KEY": pem})
        import jwt as pyjwt
        hdr, claims = pyjwt.get_unverified_header(ar._jwt()), pyjwt.decode(ar._jwt(), options={"verify_signature": False})
        check("JWT Apple ES256 (kid, aud, bid)", hdr["alg"] == "ES256" and hdr["kid"] == "TESTKEY" and claims["aud"] == "appstoreconnect-v1" and claims["bid"] == "com.jamconnexion.mobile")
        queue = []

        async def fake_apple(method, env, path, body=None):
            calls.append((method, env, path, body))
            return queue.pop(0) if queue else FakeResp(200)
        ar._apple = fake_apple
        await db.apple_reports.update_many({"state": {"$ne": "sent"}, "token_ref": {"$nin": [rec["ref"], rec_np["ref"], rec_man["ref"], rec_unk["ref"]]}}, {"$set": {"state": "skip_test"}})
        s2 = await ar.run_reporting(db, "test")
        put = [c for c in calls if c[0] == "PUT"]
        check("2 rapports envoyés au bac à sable Apple (achats + sans achat)", s2["sent"] == 2 and all(c[1] == "sandbox" for c in put), str(s2))
        body = next(c[3] for c in put if c[3]["status"] == "LINE_ITEM")
        check("rapport : requestIdentifier, externalPurchaseId, 6 lignes", body["externalPurchaseId"] == epid and len(body["lineItems"]) == 6 and body["requestIdentifier"])
        nl = next(c[3] for c in put if c[3]["status"] == "NO_LINE_ITEM")
        check("NO_LINE_ITEM sans lineItems", "lineItems" not in nl)
        check("lignes marquées déclarées", await db.apple_line_items.count_documents({"token_ref": rec["ref"], "status": "reported"}) == 6)
        calls.clear()
        s3 = await ar.run_reporting(db, "test")
        check("2e passage : aucune double déclaration", s3["sent"] == 0 and not [c for c in calls if c[0] == "PUT"])

        await ar.record_invoice(db, invoice(f"in_{PFX}e{now}", rec["ref"], sub, "subscription_cycle", 499, 83, t0 + 150 * 86400, 30, pi=f"pi_{PFX}4{now}"))
        queue[:] = [FakeResp(400, '{"errorCode":4000000}')]
        calls.clear()
        s4 = await ar.run_reporting(db, "test")
        failed = await db.apple_reports.find_one({"token_ref": rec["ref"], "state": "failed"}, {"_id": 0})
        check("nouveau renouvellement : nouveau rapport ; refus 400 → échec + alerte", failed and len(failed["line_ids"]) == 1 and any("refusée" in e for e in s4["errors"]))
        await db.apple_reports.update_one({"request_id": failed["request_id"]}, {"$set": {"state": "pending"}})
        queue[:] = [FakeResp(503)]
        await ar.run_reporting(db, "test")
        check("erreur 503 : nouvelle tentative prévue", (await db.apple_reports.find_one({"request_id": failed["request_id"]}))["state"] == "retry")

        async def boom(method, env, path, body=None):
            calls.append((method, env, path, body))
            if method == "PUT":
                raise TimeoutError("coupure")
            return FakeResp(200)
        ar._apple = boom
        await ar.run_reporting(db, "test")
        check("coupure réseau : état incertain", (await db.apple_reports.find_one({"request_id": failed["request_id"]}))["state"] == "uncertain")
        calls.clear()
        await ar.run_reporting(db, "test")
        rep = await db.apple_reports.find_one({"request_id": failed["request_id"]})
        check("état incertain : vérification chez Apple (GET) avant tout renvoi → déclaré sans doublon", rep["state"] == "sent" and calls[0][0] == "GET" and not [c for c in calls if c[0] == "PUT" and c[3]["requestIdentifier"] == failed["request_id"]])

        # 10. Mode sandbox : un jeton réel (non sandbox) n'est jamais envoyé
        prod_rep = await db.apple_reports.find_one({"token_ref": rec_man["ref"]})
        check("jeton réel : jamais envoyé en mode sandbox", prod_rep["state"] == "pending")

        # 11. Export manuel et commission
        month = datetime.fromtimestamp(now - 86400, timezone.utc).strftime("%Y-%m")
        csv_text = await ar.manual_csv(db, month)
        rows = csv_text.strip().splitlines()
        check("export CSV au modèle Apple (iOS 26.2-26.3)", rows[2].startswith("Transaction Date,SKU,Title") and any("jc.venue_pro.monthly" in r and ",S," in r and "9.99" in r and "1.67" in r for r in rows[3:]), "\n".join(rows[:5]))
        est = await ar.estimate_commission(db, month)
        expected = round(8.32 * 0.15, 2)
        check("commission estimée 15 % sur le hors taxe (jeton réel uniquement)", abs(est["estimated_eur"] - expected) < 0.02, str(est))
        await db.settings.update_one({"key": "apple_commission"}, {"$set": {"key": "apple_commission", "small_business": True, "_b313test": True}}, upsert=True)
        est2 = await ar.estimate_commission(db, month)
        check("Small Business Program : 10 %", abs(est2["estimated_eur"] - round(8.32 * 0.10, 2)) < 0.02, str(est2))

        # 12. Migration du chiffrement + restauration (jetons de test uniquement)
        scope = {"user_id": user}
        await db.external_store_tokens.update_many(scope, [{"$set": {"token_encrypted": "$token_encrypted", "key_version": 1}}])
        legacy_tok = st._legacy_fernet().encrypt(tok.encode()).decode()
        await db.external_store_tokens.update_one({"ref": rec["ref"]}, {"$set": {"token_encrypted": legacy_tok, "key_version": 1}})
        dry = await st.migrate_encryption(db, True, {"ref": rec["ref"]})
        check("migration à blanc : rien n'est modifié", dry["migrated"] == 1 and (await db.external_store_tokens.find_one({"ref": rec["ref"]}))["key_version"] == 1)
        m = await st.migrate_encryption(db, False, {"ref": rec["ref"]})
        d = await db.external_store_tokens.find_one({"ref": rec["ref"]})
        check("migration : nouvelle clé, ancien chiffrement conservé, jeton lisible", m["migrated"] == 1 and d["key_version"] == 2 and d["token_encrypted_legacy"] == legacy_tok and st.decrypt_token(d) == tok)
        rs = await st.restore_encryption(db, {"ref": rec["ref"]})
        d = await db.external_store_tokens.find_one({"ref": rec["ref"]})
        check("restauration : ancien chiffrement remis, jeton lisible", rs["restored"] == 1 and d["token_encrypted"] == legacy_tok and "token_encrypted_legacy" not in d and st.decrypt_token(d) == tok)

        # 13. Notifications Apple V2 (EXTERNAL_PURCHASE_TOKEN / UNREPORTED)
        from types import SimpleNamespace as NS
        known = await st.register_token(db, user, "ios", fake_token(f"SANDBOX_{PFX}ntf{now}"), "acquisition", "26.4")
        mk = lambda epid, u: NS(notificationUUID=f"{PFX}{u}", rawNotificationType="EXTERNAL_PURCHASE_TOKEN", notificationType=None, rawSubtype="UNREPORTED", subtype=None,
                                externalPurchaseToken=NS(externalPurchaseId=epid, tokenCreationDate=now * 1000, tokenExpirationDate=None, tokenType="ACQUISITION"))
        r1 = await ar.process_notification(db, mk(f"SANDBOX_{PFX}ntf{now}", f"n1{now}"))
        check("notification jeton connu sans achat : NO_LINE_ITEM préparé", r1 == "no_line_item" and await db.apple_reports.count_documents({"token_ref": known["ref"], "status_sent": "NO_LINE_ITEM"}) == 1)
        r2 = await ar.process_notification(db, mk(f"SANDBOX_{PFX}ntf{now}", f"n1{now}"))
        check("même notification reçue deux fois : ignorée", r2 == "duplicate")
        r3 = await ar.process_notification(db, mk(f"SANDBOX_{PFX}ntf{now}", f"n2{now}"))
        check("nouvelle notification pour un jeton déjà traité : pas de 2e déclaration", r3 == "already_handled" and await db.apple_reports.count_documents({"token_ref": known["ref"]}) == 1)
        r4 = await ar.process_notification(db, mk(f"SANDBOX_{PFX}inconnu{now}", f"n3{now}"))
        unk = await db.external_store_tokens.find_one({"external_purchase_id": f"SANDBOX_{PFX}inconnu{now}"})
        check("notification jeton inconnu : UNRECOGNIZED_TOKEN préparé", r4 == "unrecognized" and unk and await db.apple_reports.count_documents({"token_ref": unk["ref"], "status_sent": "UNRECOGNIZED_TOKEN"}) == 1)
        r5 = await ar.process_notification(db, NS(notificationUUID=f"{PFX}n4{now}", rawNotificationType="TEST", notificationType=None, rawSubtype=None, subtype=None, externalPurchaseToken=None))
        check("notification TEST : ignorée", r5 == "ignored")
        try:
            ar.decode_notification("eyJhbGciOiJFUzI1NiJ9.e30.faux")
            check("signature falsifiée refusée", False)
        except ValueError:
            check("signature falsifiée refusée", True)
    finally:
        await db.external_store_tokens.update_many({"external_purchase_id": {"$regex": f"^SANDBOX_{PFX}"}, "user_id": None}, {"$set": {"user_id": user}})
        await db.apple_notifications.delete_many({"uuid": {"$regex": f"^{PFX}"}})
        refs = [t["ref"] async for t in db.external_store_tokens.find({"user_id": user}, {"ref": 1})]
        await db.apple_line_items.delete_many({"token_ref": {"$in": refs}})
        await db.apple_reports.delete_many({"token_ref": {"$in": refs}})
        await db.apple_reports.update_many({"state": "skip_test"}, {"$set": {"state": "pending"}})
        await db.apple_runs.delete_many({"trigger": "test"})
        await db.external_store_tokens.delete_many({"user_id": user})
        await db.checkout_locks.delete_many({"_id": f"ios:{user}"})
        await db.settings.delete_many({"key": "apple_commission", "_b313test": True})
        await db.users.delete_one({"id": user})
        left = sum([await db[c].count_documents(q) for c, q in [("external_store_tokens", {"user_id": user}), ("apple_line_items", {"token_ref": {"$in": refs}}), ("apple_reports", {"token_ref": {"$in": refs}})]])
        print("Nettoyage : données de test restantes =", left)
    ok = sum(1 for _, r in RESULTS if r)
    print(f"\n{ok}/{len(RESULTS)} tests réussis")


asyncio.run(main())
