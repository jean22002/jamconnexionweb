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

## Build 322 — comptes de test « officiels » (admin › Comptes de test)
Créés / réinitialisés par POST /api/admin/test-accounts (admin). Mots de passe aléatoires, affichés une seule fois, REGÉNÉRÉS à chaque clic.
Preview (20/12/2026, dernier reset) :
- test.etablissement@jamconnexion-test.fr / Jc-g28_WZrkYDxzzqNt (établissement, essai jusqu'au 20/12/2027, Narbonne)
- test.musicien@jamconnexion-test.fr / Jc-XJJAgedu8EQ4V4VG (musicien majeur, projet Solo)
- test.mineur@jamconnexion-test.fr / Jc-y1SkET-oRc3H0jl8 (musicien 16 ans)
- test.melomane@jamconnexion-test.fr / Jc-5Vc3JkdFziPhBVUp (mélomane Narbonne)
Production : à créer par le fondateur depuis l'admin après publication (mots de passe différents, non connus de l'agent).


## Build 323a — PRO de test
- Admin > Comptes de test > « Musicien test PRO + 2 soirées » (POST /api/admin/test-accounts/pro-demo) : test.musicien passe PRO (test_pro, sans Stripe) + bœuf animé 80 € (J+14, avec facture PDF d'exemple) et soirée DJ 150 € (J+21) chez test.etablissement, sans notification. Rejouable (remplace le jeu précédent).

## Démo vidéo (27/12/2026, preview)
- demo.video@jamconnexion-test.fr / JcTest-qwvfEhPsrAPa — établissement « La Note Bleue » Montpellier (compte test), rempli via Admin › Comptes de test › Données fictives pour vidéo.
- demo.musicien@jamconnexion-test.fr / JcTest-qwvfEhPsrAPa — musicien « Alex Moreau » Montpellier (compte test), rempli via Données fictives (Musicien).
- demo.melomane@jamconnexion-test.fr / JcTest-qwvfEhPsrAPa — mélomane « Emma Laurent » Montpellier (compte test), rempli via Données fictives (Mélomane).
