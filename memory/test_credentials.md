# Test Credentials - Jam Connexion

## Comptes de test (production et preview)

### Musicien
- **Email** : `test@gmail.com`
- **Password** : `test`

### Établissement
- **Email** : `bar@gmail.com`
- **Password** : `test`

### Admin
- `admin@example.com` n'existe plus (vérifié 18/12, Build 313). Seul admin : compte réel du fondateur (ne pas utiliser). Tester les routes admin en process (dependency override de get_admin_user).

## URLs

- **Production** : https://www.jamconnexion.com
- **Preview Emergent** : https://collapsible-map.preview.emergentagent.com

## Musicien GRATUIT (preview, Build 251)
- free.musicien@jamconnexion-test.fr / Test1234! (email_verified forcé en base) — pour voir l'Offre PRO — date de naissance 1990-05-04 enregistrée (majeur, Build 302, non modifiable)
- test@gmail.com et bar@gmail.com : AUCUNE date de naissance (ne pas en saisir : irréversible) — servent à tester birth_date_missing
- Build 303 — mineur.test@jamconnexion-test.fr / Test1234! (musicien MINEUR, né le 2010-03-15, email confirmé)
- Build 303 — majeur.test@jamconnexion-test.fr / Test1234! (musicien MAJEUR, né le 1996-03-15, email confirmé)

## Base de TEST de la preview (jamconnexion_test) — Build 318, 18/12/2026
La preview utilise la base jamconnexion_test (DB_NAME_OVERRIDE test=jamconnexion_test, live=test_database ; garde-fou APP_URL preview dans server.py). Production = test_database, intacte.
Mot de passe commun : JcTest-qwvfEhPsrAPa
- admin.test@jamconnexion-test.fr (admin)
- musicien.test@jamconnexion-test.fr (musicien, majeur)
- musicien.pro.test@jamconnexion-test.fr (musicien, majeur)
- etablissement.test@jamconnexion-test.fr (établissement)
- melomane.test@jamconnexion-test.fr (mélomane)
- mineur.test@jamconnexion-test.fr (musicien, né 2010 → mineur)
Les anciens comptes (free.musicien@…, test@gmail.com…) n'existent PAS dans la base de test.
