# Auth testing — Build 263 (mot de passe oublié + confirmation email obligatoire)

Endpoints:
- POST /api/auth/register → 200, token "" + email_verification_required: true (pas de session)
- POST /api/auth/login (compte non confirmé) → 403 « Veuillez vérifier votre email… »
- POST /api/auth/resend-verification?email=… (3/jour)
- GET /api/auth/verify-email?token=…
- POST /api/auth/forgot-password {email} → 200 toujours (message neutre)
- POST /api/auth/reset-password {token, password} → 200 ; token usage unique, 1 h ; < 6 caractères → 400
- POST /api/cron/purge-unverified (Bearer WEBHOOK_CRON_SECRET) → supprime seulement les comptes créés depuis Build 263 (auto_delete_if_unverified) non confirmés après 48 h

Web pages: /auth (lien « Mot de passe oublié ? » data-testid forgot-password-link), /forgot-password, /reset-password?token=, /check-email?email=

ATTENTION : la base preview = base production. Utiliser uniquement des emails @jamconnexion-test.fr et les supprimer après test. Inscription limitée à 5/heure par IP.
Comptes existants : voir /app/memory/test_credentials.md (test@gmail.com / test).
