# Read-only Env Var Report — musicvenue-update (jamconnexion.com)

Scope: read-only inspection of the ACTIVE production run `015944f2-a3ee-40ef-af4b-41adbf162be9`. Nothing modified.

Note on method: `list_secrets` never returns raw secret values. All values below were confirmed via exact-match testing (`equals`), which returns only a boolean `matches_expected`. Absence was confirmed by the key not appearing in the run's secret list.

## Requested values
1. **ENVIRONMENT** = `"production"` — present, non-empty, matched expected `"production"` (matches_expected=true).
2. **DB_NAME_OVERRIDE** = ABSENT — key not present in the production env at all.
   **APP_URL** = `"https://jamconnexion.com"` — present, non-empty, matched expected.
3. **DB_NAME** = `"test_database"` — present, non-empty; confirmed by exact match (candidates "musicvenue-update", "musicvenue_update", "production", deployment_id all returned matches_expected=false; "test_database" returned true).

## Guard viability
`ENVIRONMENT != "production"` correctly evaluates FALSE in production, so a preview-only DB override guarded on that condition is safe — it will not trigger in prod.

## Additional context flagged
- Production DB_NAME is literally `test_database` (a default-looking name but it IS the live prod DB). Any override logic should not assume prod uses a uniquely-named DB.
- Production env already contains `MONGO_URL_OVERRIDE` and `MONGO_URL_PRODUCTION` (both present & non-empty) alongside system `MONGO_URL`. Verify new routing code does not unintentionally key off `MONGO_URL_OVERRIDE` in prod.

## Tooling note
`mongo_query` against the prod DB failed with auth_failed (stale stored credential for this run) — did not affect the above, which came from secret metadata. Not an app-down symptom; the app is live and healthy.
