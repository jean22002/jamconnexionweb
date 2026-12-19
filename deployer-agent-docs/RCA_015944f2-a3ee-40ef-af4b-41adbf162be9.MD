# RCA / Verification — Jam Connexion production safeguard pre-check

Read-only check (no deploy, no modification) against production run `015944f2-a3ee-40ef-af4b-41adbf162be9` (musicvenue-update.emergent.host).

Proposed safeguard treats the pod as "preview" (requires MONGO_URL_TEST, else refuses to start) if EITHER:
(a) APP_URL contains ".preview.emergentagent.com", OR
(b) socket.gethostname() starts with "agent-env-".

## Findings

1. **Production pod hostname** — from get_pod_events: pod name = `r-015944f2-a3ee-40ef-af4b-41adbf162be9-685dcf7568-rnphq`. K8s sets hostname = pod name. Prefix is `r-<run_id>-...`, NOT `agent-env-`. `agent-env-` is the preview-pod naming convention. → condition (b) FALSE.

2. **APP_URL** — list_secrets with equals check: matches_expected=true for `https://jamconnexion.com`. Value equals that and does not contain `.preview.emergentagent.com`. → condition (a) FALSE.

3. **Env var presence** (from list_secrets, active run):
   - MONGO_URL_TEST: NOT present (NO).
   - preview_endpoint: NOT present (NO).

## Conclusion
Neither preview condition is true in production. The safeguard would NOT block startup on the current production pod. Caveat: MONGO_URL_TEST is absent, so the fallback branch would refuse to start only if a future change ever flips the pod into "preview" mode — which does not happen with current prod values.
