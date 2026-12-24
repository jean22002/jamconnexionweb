# Build 327 — Festivals, associations, organisateurs (consigne app mobile)

Compte établissement réutilisé + catégorie `venue_type`. Aucun changement d'abonnement / essai / prix.

## Catégories
- Inscription : `POST /api/auth/register` accepte `venue_type` ∈ « Bar / café-concert », « Restaurant », « Salle de spectacle », « Festival », « Association culturelle ou musicale », « Organisateur d'événements » (obligatoire côté écran). Copié sur le profil à la 1re sauvegarde.
- Profil : `venue_type`, `show_admin_address` (bool, organisateurs). PUT /api/venues conserve ces champs s'ils ne sont pas envoyés.
- Organisateur (Festival / Association / Organisateur) : libellés « Mon festival », « Mon association », « Mon organisation ».
- Adresse administrative masquée publiquement (address/latitude/longitude = null dans GET /venues et /venues/{id}) sauf `show_admin_address`.

## Fiches Événement (organisateurs uniquement, 403 sinon)
- GET /api/organizer-events/mine · POST /api/organizer-events · PUT/DELETE /api/organizer-events/{id} (DELETE 409 si artistes confirmés)
- Corps : name, start_date, end_date?, location_name?, address?, city*, postal_code?, department?, region?, stages[], music_styles[], description? — géocodage du LIEU RÉEL.
- GET /api/organizer-events/{id}/program → stats {open_calls, pending, confirmed, places}, calls[], lineup[]
- POST /api/organizer-events/{id}/publish {published} → programmation publique (agenda, alertes locales, mail du jeudi) ; masquée tant que non publiée.
- Public : GET /api/organizer-events/public?venue_id= ; GET /api/organizer-events/{id}/public (lineup vide tant que non publié).

## Appels à candidatures (planning_slots existants)
- Nouveaux champs : organizer_event_id, stage, performance_duration, application_deadline (+ num_bands_needed = places).
- Plusieurs appels le même jour autorisés s'ils sont rattachés à un événement.
- Réponses : organizer_event_name / _start / _end, organizer_category (etablissement|festival|association|organisateur) ; ville/département/région = lieu réel de l'événement.
- Filtres GET /api/planning et /api/planning/find-stage : organizer_category (liste séparée par virgules), date_from, date_to. Appels dont la date limite est passée exclus.
- Acceptation : verrou par appel ; 409 « Une autre acceptation est en cours… » ou « Toutes les places de cet appel sont déjà attribuées (n/n) ». Afficher le detail du serveur.
- Concerts créés : organizer_event_id, stage, event_city/latitude/longitude, unpublished (masqués du public ; visibles par l'organisateur avec son jeton sur GET /venues/{id}/concerts).
- Notification organisateur : « Nouvelle candidature pour votre festival <Nom> ».

## Carte musicien
- Organisateurs masqués par défaut ; bouton « 🎪 Festivals & organisateurs » réservé PRO (gratuit : message « réservé à l'offre Musicien PRO »). Mode actif : épingles 🎪 des événements à venir (GET /organizer-events/public, lat/long) + organisateurs à adresse publique.
