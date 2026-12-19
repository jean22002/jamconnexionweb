# Jam Connexion — Inventaire des fonctionnalités (référence anti-régression)
Mis à jour : 19/12/2026 (Build 320e). Toute fonctionnalité listée ici doit rester présente après chaque build.
Légende tests : [UI] = couvert par /app/tests/e2e/test_ui_regression.py · [API] = couvert par les tests serveur backend/tests.

## 1. Public (sans connexion)
- Accueil `/`, À propos, FAQ, Blog (`/blog`, `/blog/:slug`), Contact (formulaire), CGU, CGV, Cookies [UI]
- Tarifs `/tarifs` : prix musicien PRO et établissement, mention « TVA incluse », offre 200 premiers établissements [UI]
- Carte publique `/map`, Classement `/leaderboard`, Badges `/badges`
- Fiches publiques : musicien `/musician/:id` (concerts « à venir » et « passés / Références » séparés, triés, dates en français), établissement `/venue/:id`, mélomane `/melomane/:id`

## 2. Compte et sécurité
- Inscription (date de naissance obligatoire, 15 ans minimum), confirmation d'email, connexion, mot de passe oublié et réinitialisation [UI][API]
- Mineurs : coordonnées masquées, abonnements interdits [API]
- Blocage d'utilisateurs, signalements (`/my-reports`), modération
- Suppression de compte

## 3. Musicien (`/musician`)
- Onglets : Carte, Planning, Comptabilité, Statistiques, Mes candidatures, Participations, Musiciens, Établissements, Amis, Abonnements, Groupes, Plateaux, Trouver une scène, Petites annonces matériel, Annonces musiciens [UI]
- Profil (fenêtre) : verrouillé par défaut → Modifier / Annuler / Sauvegarder ; reste ouvert après sauvegarde [UI]
  - Infos : type d'artiste, pseudo, photo, ville avec suggestions (code postal, département, région cohérents), bio, **instruments (puces à cliquer + saisie libre)**, ✕ sur les étiquettes, téléphone, réseaux [UI]
  - Styles : liste déroulante + ✕ [UI]
  - Projets : groupes (Ajouter / Rejoindre / Solo), fonctionnement indépendant du verrouillage, anti-doublon [UI][API]
  - Concerts passés / Références : concert manuel (calendrier, établissement, ville) ; concerts automatiques protégés (cadenas) [UI][API]
  - Paramètres : mot de passe, statut en ligne, synchronisation, préférences de notifications, gestion du compte [UI]
- Abonnement PRO : essai, paiement Stripe, portail client, annulation avec date de fin d'accès, « TVA incluse » [API]
- Comptabilité / GUSO : exclut concerts manuels et annulés non payés ; un cachet payé ou déclaré reste compté [API]
- Annuaire Musiciens : filtres Par Région / Par Département [UI]
- Amis : demande, Demande envoyée, Accepter, Ami ✓ (fiche musicien) [UI] — route `GET /api/friends` (sans « / » final)
- Candidatures aux créneaux, plateaux, groupes, messagerie, notifications temps réel (toast 1 fois par session) [UI]

## 4. Établissement (`/venue`)
- Profil, Planning (créneaux, rémunération, mode plateau), Candidatures, Concerts, Bœufs (jams), Karaoké, Spectacles, Groupes, Galerie, Avis, Abonnés, Comptabilité / factures / GUSO, Paramètres, Notifications
- Suppression depuis la fenêtre de détails du calendrier et depuis les onglets (concert, bœuf, karaoké, spectacle, créneau) [UI]
- Les modifications et annulations d'événements se répercutent sur les profils des musiciens [API]
- Abonnement établissement (offre 180 jours / 200 premiers) [API]

## 5. Mélomane (`/melomane`)
- Carte (OpenStreetMap), Participations, Établissements, Connexions (amis), Paramètres (notifications)

## 6. Administration (`/admin/reports`)
- Signalements, Statistiques, Déclarations Apple (mode off), Sauvegardes chiffrées, Stripe (vérification, événement de validation), Doublons de groupes (analyse + archivage)
- Profils musiciens des comptes admin masqués des annuaires, recherches et cartes [API]

## 7. Intégrations (ne pas modifier sans accord)
- Stripe (Live en prod, Test en preview), Apple (Sandbox, déclarations off), Resend (emails, boîte de test en preview), MongoDB (prod `test_database` / preview `jamconnexion_test`)

- Dashboard musicien > Établissements : recherche par nom / ville / code postal (Build 320g) + onglets Tous / France / Par Région / Par Département + message si aucun établissement [UI]
