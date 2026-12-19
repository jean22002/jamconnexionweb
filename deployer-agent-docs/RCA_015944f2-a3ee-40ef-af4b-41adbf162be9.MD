# Read-only Stripe secret verification — Jam Connexion (musicvenue-update)

Scope: READ-ONLY. No deploy, no modification. Secret values are never exposed by platform tooling.

## Critical timing context
- Active (currently serving) run: `015944f2-a3ee-40ef-af4b-41adbf162be9`, deployed **2026-12-18 21:31:45 UTC**.
- User saved STRIPE_SECRET_KEY / STRIPE_WEBHOOK_SECRET via the Secrets card at **23:53 / 23:55 UTC on 2026-12-18** — i.e. AFTER the active deploy.
- Therefore the running pod runs the PRE-23:53 values. The newly-saved LIVE-slot values are staged for the NEXT publish and are NOT live yet.

## Q1 — Prefix(8)+length of STRIPE_SECRET_KEY / STRIPE_WEBHOOK_SECRET / STRIPE_API_KEY in the running pod
NOT RETRIEVABLE. The platform's list_secrets tool returns key NAME + is_empty metadata only; it never returns the value, a prefix, or a length. Verified facts: all three keys are PRESENT and NON-EMPTY on the active run.

## Q2 — Stored LIVE-slot values (what injects at next publish): prefix+length + hash match vs production
NOT RETRIEVABLE. (a) No tool exposes secret values, lengths, or hashes. (b) list_secrets reads the ACTIVE run only — it cannot read staged/pending secret-card values that have not yet been deployed, and there is no separate test/live-slot inspection tool. A hash comparison is impossible with available tooling.

## Q3 — Read-only Stripe API call in livemode with the production key
CANNOT execute directly (no outbound Stripe call capability; the eph sandbox injects no secrets and has no network to Stripe). INDIRECT EVIDENCE from live production logs (last 24h): the running key is accepted by Stripe and returns 200:
- 2026-12-18 22:09:05 POST https://api.stripe.com/v1/billing_portal/sessions -> 200
- 2026-12-18 21:36:59 POST https://api.stripe.com/v1/billing_portal/sessions -> 200
- 2026-12-18 21:31:43 GET /v1/tax_rates -> 200; GET /v1/subscriptions -> 200
These prove the CURRENTLY running (pre-23:53) key is valid. They do NOT prove livemode=true (log lines don't include the mode flag). The staged LIVE-slot value cannot be tested at all.

## Q4 — POST /api/webhook/stripe over last 7 days (200 vs 400 invalid signature)
PARTIAL. Tool max look-back is 1440 min (24h), so 7 days cannot be covered. In the last 24h: ZERO POST /api/webhook/stripe entries found (filters: "webhook/stripe" and "(?i)stripe|webhook"). No 200 and no 400 signature failures observed in-window. Inconclusive on webhook-secret correctness — no webhook traffic to judge.

## Q5 — ENVIRONMENT / DB_NAME_OVERRIDE / DB_NAME
- ENVIRONMENT == "production": CONFIRMED (matches_expected=true).
- DB_NAME == "test_database": CONFIRMED (matches_expected=true).
- DB_NAME_OVERRIDE: ABSENT (no such key in the active run's secret set). Note: MONGO_URL_OVERRIDE and MONGO_URL_PRODUCTION keys ARE present and non-empty.
- mongo_query returned auth_failed (stale stored credential on this run), so DB content was not independently read; DB_NAME value confirmed via secret metadata comparison instead.

## Bottom line on the stated risk
The risk (a test value landing in the LIVE slot) CANNOT be confirmed or denied with read-only platform tooling — secret values/prefixes/hashes are never exposed, and the staged LIVE-slot value is not readable until a publish injects it. The running pod is unaffected for now (its Stripe calls return 200). The user must verify the LIVE-slot values themselves before the next publish.
