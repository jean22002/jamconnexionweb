# Message pour l'agent de l'application mobile — synchronisation site Web Builds 320 → 321a (19-20/12/2026)

Bonjour, voici tout ce qui a changé côté site et serveur ces derniers jours. L'objectif : que l'application affiche et fasse exactement la même chose que le site.

## RÈGLES À RESPECTER
- Serveur commun (inchangé) : `https://jamconnexion.com/api`. Même authentification : `Authorization: Bearer <token JWT>` (POST /api/auth/login, GET /api/auth/me).
- NE MODIFIE RIEN sur Stripe, Apple (App Store / StoreKit), Google Play, RevenueCat, ni les prix, produits, offres ou liens de paiement. Aucun nouvel identifiant de paiement n'est à créer.
- Ne crée pas de copie de la logique côté app : le serveur décide de tout (droits, durées d'essai, alertes). L'app lit les réponses et les affiche.
- Toutes les dates sont `AAAA-MM-JJ`, les heures `HH:MM`, textes en français.

---

## 1. Groupes / projets : seul le créateur est administrateur
- `GET /api/musicians/me`, `PUT /api/musicians`, `PATCH /api/musicians/me` renvoient chaque groupe de `bands[]` avec `is_admin: true|false`. Pour un membre (`is_admin: false`), `invite_code` n'est PAS renvoyé.
- Un membre ne peut ni modifier, ni supprimer, ni renommer un groupe dont il n'est pas le créateur. Le serveur ignore ses modifications et répond 403 sur `PUT/DELETE /api/musicians/bands/{id}`.
- App : masquer « Modifier », « Supprimer » et le code d'invitation quand `is_admin` vaut false. Afficher le badge « Membre ».
- L'invitation par email ou pseudo est supprimée : on invite seulement avec le **code d'invitation**, avec un bouton « Copier ». Rejoindre : `POST /api/bands/join` (inchangé).
- Quand l'administrateur sauvegarde le groupe, la fiche est mise à jour automatiquement chez tous les membres. L'app n'a rien à faire, il suffit de relire `/musicians/me`.
- Libellé des boutons de groupe et de projet Solo : « Sauvegarder », et non plus « Mettre à jour ».
- `GET /api/bands/search` : 1 seul résultat par groupe (plus de doublons par membre), `members_count` réel, plus de `invite_code`.
- **Candidatures et plateaux** : seul l'administrateur d'un groupe peut postuler avec ce groupe ou le mettre dans un plateau. Un membre reçoit `403 « Seul l'administrateur (créateur) du groupe peut postuler avec ce groupe »` sur `POST /api/planning/{slot_id}/apply`, `POST /api/applications` et les plateaux. Son profil Solo personnel reste autorisé. App : ne proposer que les groupes `is_admin: true` dans les choix de candidature et de plateau.

## 2. Messagerie : pastille de messages non lus
- `GET /api/messages/inbox` : compter les messages où `is_read == false` et dont l'utilisateur est le destinataire.
- Afficher une pastille sur l'icône Messages pour les **musiciens, établissements et mélomanes** (les mélomanes ont maintenant aussi l'icône Messages).
- Rafraîchir toutes les 20 s, au retour de l'app au premier plan et après lecture d'une conversation.

## 3. Localisation temporaire (Mode En déplacement) du musicien
- Saisie manuelle avec les communes officielles (geo.api.gouv.fr) : le code postal se remplit tout seul.
- En GPS, le serveur enregistre le **vrai nom de la commune** dans `temporary_city`, à la place de « GPS (lat, lon) ». L'app affiche `temporary_city`.
- Annuler la localisation temporaire doit rester possible. La fenêtre doit pouvoir se fermer (croix, Annuler, clic à l'extérieur).

## 4. Établissement : profil, adresse, images, galerie
- `PUT /api/venues/me` **crée** le profil s'il n'existe pas encore (avant : erreur « Venue profile not found »).
- Adresse : autocomplétion avec la Base Adresse Nationale (`https://api-adresse.data.gouv.fr/search/?q=...`). Envoyer adresse (numéro compris), ville, code postal, département, région, `latitude`, `longitude`. Si l'adresse change sans coordonnées, le serveur relocalise lui-même.
- Uploads `/api/upload/venue-photo`, `/api/upload/musician-photo`, `/api/upload/melomane-photo` : `photo_type` (`profile` ou `cover`) est accepté dans le formulaire **ou** dans l'URL (avant : seulement dans l'URL, d'où des couvertures enregistrées comme photo de profil).
- Recadrage obligatoire : photo de profil **1:1 → 800x800**, image de fond **1920x400**.
- **Galerie** : elle se gère UNIQUEMENT par les routes `/api/venues/me/gallery` (ajout et suppression). Une sauvegarde du profil (`PUT /api/venues/me`) ne touche plus jamais à la galerie, même si `gallery: []` est envoyé (avant, la galerie était effacée).
- Galerie : sélection de plusieurs photos d'un coup (envoi photo par photo, 20 au maximum). Bouton « Utiliser comme image de fond » sur une photo : recadrage 1920x400, `POST /api/upload/venue-photo?photo_type=cover`, puis `PATCH /api/venues/me {cover_image}`.
- Fiche établissement : 2 icônes rondes **Google Maps** et **Waze** pour l'itinéraire. Utiliser les coordonnées, ou l'adresse si les coordonnées sont absentes ou à 0 :
  - Google : `https://www.google.com/maps/dir/?api=1&destination=LAT,LON`
  - Waze : `https://waze.com/ul?ll=LAT,LON&navigate=yes`
- Concert « plateau » : quand l'interrupteur Plateau est activé, proposer de choisir un plateau existant avec `GET /api/plateaus/browse?status=active&q=...`, puis envoyer `plateau_id` à la création du concert.

## 5. Candidatures (établissement et musicien)
- Accepter une candidature : seulement `POST /api/applications/{id}/accept`. Le serveur crée le concert confirmé et met à jour le créneau, le planning du musicien et les statuts. **Ne pas** appeler en plus `POST /api/concerts` (cela créait un 2e concert).
- Créneau complet : les autres candidatures en attente passent automatiquement « refusée » (`rejected_reason: "slot_filled"`) et les candidats reçoivent la notification « Créneau pourvu ».
- Notifications « Candidature acceptée! », « Candidature non retenue » et « Créneau pourvu », avec la date en français. Des emails partent aussi au candidat et, pour un plateau, à tous les membres du plateau. Tout est géré par le serveur.
- Rappel la veille du concert : email avec adresse, itinéraire et météo, envoyé par le serveur à 18h. Rien à faire côté app.

## 6. Bœufs, karaokés et spectacles confiés à un musicien (animateur / artiste)
- Projet Solo : 3 interrupteurs, champs de `bands[]` : `jam_host` (Animateur de bœuf), `karaoke_host` (Animateur karaoké), `spectacle_host` (Artiste de spectacle).
- Annuaire Musiciens : filtres « 🎸 Animateurs de bœuf », « 🎤 Animateurs karaoké », « 🎭 Artistes de spectacle ». Un musicien y apparaît si l'un de ses `bands[]` est `band_type == "Solo"` avec le drapeau correspondant. Un seul filtre est actif à la fois, et les vues Par Région / Par Département respectent les filtres actifs.
- Création ou modification d'un bœuf (`/api/jams`), karaoké (`/api/karaoke`) ou spectacle (`/api/spectacle`), champs ajoutés :
  - `organizer_type`: `"venue"` (organisé par l'établissement) ou `"host"` (confié à un musicien)
  - `jam_host_musician_id` : choisi via `GET /api/jam-hosts/search?query=...&kind=jams|karaoke|spectacle`
  - conditions : `payment` (cachet, texte), `amount`, `payment_method` (`facture` | `guso` | ...), `payment_mode` (`especes` | `cheque` | `virement`)
  - réponse : `jam_host_name`, `jam_host_status` (`pending` | `accepted` | `declined`), `series_id`
- Côté musicien :
  - `GET /api/musicians/me/jam-invitations` : propositions reçues (les 3 types, champs `kind` et `kind_label`), plus les animations acceptées des 90 derniers jours.
  - `POST /api/{kind}/{event_id}/host-response` `{ "accept": true|false }`, avec `kind` = `jams`, `karaoke` ou `spectacle`.
  - `POST /api/{kind}/{event_id}/host-invoice` (multipart `file`, PDF/JPG/PNG/WebP, 10 Mo max, animateur accepté uniquement) : dépôt de sa facture, visible dans la comptabilité de l'établissement.
- **Séries** (par exemple tous les jeudis du mois) :
  - `POST /api/host-series/{kind}` `{ "event": {...champs de l'événement...}, "dates": ["2027-01-07", ...] }` (26 dates max ; les dates déjà prises sont ignorées). Le musicien reçoit une seule proposition groupée.
  - Le musicien répond pour toute la série : `POST /api/host-series/{series_id}/response?kind=jams` `{ "accept": true|false }`. Il peut aussi répondre date par date avec `host-response`.
- Le serveur gère seul la notification (type `jam_host`), le push, l'email, l'ajout au planning si accepté, la comptabilité des deux côtés, le paiement validé par l'établissement et la relance à J-2 sans réponse.
- Affichage : « 🎤 Animé par X » seulement si `jam_host_status == "accepted"`, sinon « 🏠 Organisé par l'établissement ».

## 7. Essais et abonnements (lecture seule, NE RIEN CHANGER aux paiements)
- Établissement : les 200 premiers établissements **inscrits** ont 6 mois d'essai, les suivants 3 mois. À l'abonnement, l'établissement garde seulement les **jours restants** de son essai d'inscription (plus de 2e essai), avec **+30 jours en annuel**, même si l'essai est fini.
- Musicien PRO : inchangé, 60 jours en mensuel et 90 jours en annuel.
- App : ne pas écrire de durée d'essai en dur. Afficher ce que renvoie `GET /api/payments/trial-eligibility` → `{ eligible, signup_trial, trial_days: { monthly, yearly } }`. Pour un établissement en cours d'essai, le bouton devient : « S'abonner (encore X jours gratuits) ».
- `GET /api/stats/promo` compte maintenant les établissements **inscrits**. Quand `is_promo_available == false`, remplacer le bandeau « places restantes » par :
  « 🎉 Déjà plus de X établissements, Y musiciens & artistes et Z mélomanes sur Jam Connexion ».
  Les chiffres viennent de `GET /api/stats/counts` → `registered: { venue, musician, melomane }`, arrondis à la dizaine inférieure (centaine au-delà de 1000).
- Suspension : un établissement dont l'essai est fini ou l'abonnement arrêté (`subscription_status` = `expired` ou `cancelled`, sans abonnement actif) est **bloqué** et n'apparaît plus sur la carte. App : afficher seulement l'écran « Réabonnez-vous » (« Ton essai gratuit est terminé » ou « Votre abonnement est arrêté », données conservées), avec les boutons d'abonnement **existants** de l'app (Apple / Google, sans les modifier).

## 8. Mélomanes et musiciens : ville, « Près de chez moi », alertes, email du jeudi
- **Inscription mélomane** : la ville est **obligatoire**, avec les communes officielles. `POST /api/auth/register` accepte `location: { city, postalCode, department, region, latitude, longitude }`, enregistrée sur le profil mélomane.
- **Bloc « Près de chez moi »** en haut du tableau de bord **mélomane** et **musicien** (profils `artist_type` « Musicien » ou « DJ » seulement) :
  - `GET /api/events/nearby?radius=10|30|50&limit=10` → `{ center: {city, radius_km} | null, events: [{id, kind, title, date, start_time, venue_id, venue_name, city, distance_km, in_my_city}] }`
  - Les événements de sa ville passent en premier (étiquette « Dans ma ville »), puis les alentours avec la distance en km. Afficher 4 événements, puis « Voir les N événements ». Sélecteur 10 / 30 / 50 km (30 par défaut). Un clic ouvre la fiche de l'établissement.
  - Si `center == null`, afficher : « Ajoutez votre ville dans votre profil pour voir les concerts près de chez vous. »
- **Alertes mélomane** quand un événement est ajouté dans son rayon. Les notifications ont pour type `nearby_concert`, `nearby_jams`, `nearby_karaoke` ou `nearby_spectacle`, et pour lien `/venue/{venue_id}` (ouvrir la fiche établissement). Une série envoie une seule alerte listant les dates.
- **Réglages des alertes** (Paramètres mélomane) :
  - `GET /api/melomanes/me/nearby-alerts` → `{ enabled, kinds: ["concert","jams","karaoke","spectacle"], radius, notification, email, weekend_digest, has_city }`
  - `PUT /api/melomanes/me/nearby-alerts` avec le même corps, sans `has_city`. `radius` vaut 10, 30 ou 50. Par défaut : tout activé, notification seule, 30 km.
- **Email du jeudi 12h30** (sorties du week-end autour de soi), pour mélomanes et musiciens Musicien/DJ, activé par défaut. Interrupteur « ✉️ Email du jeudi » dans les paramètres :
  - `GET /api/me/weekend-digest` → `{ enabled }` ; `PUT /api/me/weekend-digest` `{ "enabled": true|false }`

## 9. Publicités
- Sur le site, les publicités sont **masquées pour l'instant** : bannière mélomane, fenêtre « Publicité » avant Postuler ou Contacter un groupe, et bloc « Préférences publicitaires » des paramètres. Si l'app affiche des publicités web équivalentes, les masquer aussi. L'action (postuler, envoyer) se fait alors directement. Ne rien supprimer du côté consentement : seulement ne plus l'afficher.

## 10. Session expirée
- Si une requête renvoie 401, vérifier une fois `GET /api/auth/me`. S'il renvoie aussi 401, déconnecter et afficher : « Votre session a expiré, reconnectez-vous ». Cela évite les écrans vides et les sauvegardes refusées sans explication.

---

### Ce que le serveur fait seul (rien à coder dans l'app)
Rappels de concert de la veille (18h), relance des animateurs à J-2, relances « revenez » aux établissements et musiciens PRO non abonnés (2 au maximum, à 2 mois d'intervalle), bilan hebdomadaire et alerte des 200 établissements envoyés à l'équipe, emails de candidature, email du jeudi.

### À me confirmer en retour
1. La liste des écrans modifiés dans l'app, point par point.
2. Les éventuels écarts de format (champ absent ou nom différent) constatés sur ces routes en production.
3. La confirmation qu'aucun réglage Stripe / Apple / Google Play n'a été touché.
