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
