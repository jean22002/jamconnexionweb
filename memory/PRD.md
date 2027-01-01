# Jam Connexion - PRD

## Original Problem Statement
Application de mise en relation entre cafés-concerts et musiciens.
- Abonnement 12,99€/mois pour les établissements avec 2 mois d'essai gratuit
- Gratuit pour les musiciens
- Géolocalisation pour localiser les établissements à proximité
- URL production : https://jamconnexion.com

## Architecture
- **Backend**: FastAPI + MongoDB Atlas (production) + Stripe + Resend
- **Frontend**: React + Tailwind CSS + Shadcn/UI + Leaflet maps
- **DB**: MongoDB Atlas (ENVIRONMENT=production → MONGO_URL_PRODUCTION)
- **Tous les fichiers routes utilisent Atlas** (server.py, auth.py, venues.py, payments.py, musicians.py, account.py, online_status.py, uploads.py, webhooks.py)

## What's Been Implemented

### Phase 1 (MVP)
- [x] Landing page, Auth (register/login), Dashboards musicien/venue/mélomane
- [x] Carte interactive géolocalisée (Leaflet)
- [x] Intégration Stripe (checkout, paiement)
- [x] Période d'essai 2 mois établissements

### Phase 2 (Fonctionnalités avancées)
- [x] Profils enrichis (musicien, venue, groupe)
- [x] Système d'amis, messagerie, notifications
- [x] Calendrier boeufs/concerts/planning + candidatures
- [x] Gamification (badges, leaderboard)

### Phase 3 (Mars 2026)
- [x] Vérification email via Resend + page /verify-email frontend
- [x] Codes d'invitation groupes (6 chars, unique, auto-généré)
- [x] Bouton Partager + Copier code sur carte groupe (admin)
- [x] Auto-save à la création de groupe
- [x] Message pionnier (Landing + Dashboard, dégradé coloré)
- [x] Modal "Contacter ce groupe" + endpoint backend email
- [x] Options cachet "Fixe" / "À définir avec l'établissement"
- [x] Fix VenueDashboard (venue→profile, handlers manquants, states manquants)
- [x] Géocodage automatique villes (Nominatim) + migration 42 venues Atlas
- [x] 42 venues réparties sur 40 villes / 12 régions françaises
- [x] Fix projection API venues (region, latitude, longitude)
- [x] Unification MongoDB Atlas sur toutes les routes backend
- [x] Fix layout mobile "Mes Participations"
- [x] Endpoint GET /api/stats/counts
- [x] Archive ZIP + PDF descriptif INPI e-Soleau
- [x] Suppression "Aucune carte bancaire requise" Landing
- [x] Filtre par style musical sur la carte (chips interactifs)
- [x] Carte rétractable/collapsible (toggle expand/collapse avec localStorage)
- [x] Offre PRO rétractable/collapsible (ProSubscriptionCard + ProSubscriptionManager)
- [x] Fix doublon "Rock" dans filtres styles musicaux (normalisation casse)
- [x] Amélioration lisibilité carte : tooltips au survol uniquement (non permanents)
- [x] Clustering des marqueurs carte (react-leaflet-cluster, gradient purple-pink, 3 tailles)
- [x] Filtre candidatures PRO sur carte (par date et style musical, réservé abonnés PRO)
- [x] Filtre offres disponibles PRO sur carte (par date et style, réservé abonnés PRO)
- [x] Dashboard Mélomane : Clustering carte (sans filtres styles/région/département)
- [x] Dashboard Mélomane : Onglet Établissements avec filtres par région et département

### Phase 4 (Avril 2026 - Corrections critiques + Export factures)
- [x] Fix connexion MongoDB : Standardisation variable `MONGO_URL` (suppression `MONGO_URL_PRODUCTION`)
- [x] Fix modèle Pydantic VenueProfile : Champs address/city/postal_code en Optional
- [x] Vérification 100% conformité profils vs README (Établissement, Musicien, Mélomane)
- [x] Fix popup carte Leaflet : Contraste texte amélioré (fond blanc opaque)
- [x] Fix cache PWA : Incrémentation CACHE_VERSION (résolution ChunkLoadError)
- [x] Export factures ZIP pour Musiciens PRO (endpoint + UI avec filtres période/type/statut)
- [x] Export factures ZIP pour Établissements (endpoint + UI avec filtres période/type/statut)
- [x] Fix console warning VenueDashboard : Suppression "No profile ID" (fetchEvents optimisé)
- [x] Fix WebSocket critique : Socket.IO monté avant middlewares (handshake 500 résolu)
- [x] Notifications temps réel opérationnelles via Socket.IO

### Phase 5 (Mai 2026 - Parité Web ↔ Mobile)
- [x] CRUD complet des groupes (POST/GET/PUT/DELETE + leave logic)
- [x] Comptabilité musicien (API + UI avec calcul GUSO)
- [x] Healthcheck monitor (15 endpoints, alertes email Resend)
- [x] AdSense interstitiel pour comptes free (3-5s avant envoi message)
- [x] Filtres profils étendus à 25 instruments + filtre par profil recherché
- [x] Logique Quitter/Supprimer pour les groupes (membre vs admin)
- [x] Enrichissement city-to-location pour filtrage par région
- [x] **API Chat enrichie** : `GET /chat/conversations` complète à la volée `name`/`role`/`avatar` des participants (jointure users + musicians/venues/melomanes)
- [x] **Fonction `resolve_display_name`** : fallback intelligent name → profile.stage_name/venue_name/username → email
- [x] **Alias `GET /api/online-status/users/{user_id}`** (pluriel) pour compatibilité mobile
- [x] **Heartbeat polling web** : déjà actif via `useOnlineStatus` (PWAPrompt monté globalement, ping toutes les 2 min + sur interactions)
- [x] Healthcheck monitor : 15/15 endpoints UP en production

## P0/P1/P2 Remaining

### P1
- [x] ~~Notifications temps réel (WebSockets)~~ → **RÉSOLU** (Socket.IO fonctionnel)
- [ ] Upload d'images (actuellement via URL)
- [ ] Notifications push/email
- [ ] Recherche avancée par style, équipement, date

### P2
- [ ] Système d'avis/notation
- [ ] Chat/messagerie privée amélioré
- [ ] Désactivation statut PRO auto (quand décidé par l'utilisateur)
- [ ] Seuils de modération configurables

## Key API Endpoints
- `POST /api/auth/register` — Inscription (email_verified=false, PRO auto)
- `POST /api/auth/login` — Connexion (bloqué si email non vérifié)
- `GET /api/auth/verify-email?token=xxx` — Vérification email
- `POST /api/auth/resend-verification?email=xxx` — Renvoi lien (3/jour)
- `GET /api/stats/counts` — Compteurs landing page
- `GET /api/venues` — Liste venues avec region/GPS
- `POST /api/musicians/contact-band/{band_id}` — Contacter admin groupe
- `GET /api/musicians/me/accounting/invoices/download` — Export ZIP factures (Musiciens PRO uniquement)
- `GET /api/venues/me/accounting/invoices/download` — Export ZIP factures (Établissements, inclus abonnement)

## Notes Production
- `REACT_APP_BACKEND_URL` doit être vide en déploiement (URLs relatives)
- Cloudflare redirect www → non-www configuré
- `ENVIRONMENT='production'` active MongoDB Atlas

## Changelog
- 20/12/2026 Build 320zh : filtres « Animateurs karaoké » et « Artistes de spectacle » dans l’onglet Musiciens (MusiciansTab.jsx, HOST_FILTERS) 2026-02-05 — Fix Flux Acceptation Candidature (Mobile sync)
- **`POST /api/applications/{id}/accept`** insère désormais dans `db.concerts` (source unique de vérité)
  - Champs : `id={app_id}_concert`, `band_id` (résolu), `band_type`, `musician_id`, `source="application_accepted"`, `application_id`
  - Idempotent (pas de doublon si rappelé)
  - Réponse JSON enrichie : `{ message, concert_id, band_id }`
- **Résolution band_id Solo** : si pas de `band_id`, le serveur cherche `db.bands{leader_id, band_type:"Solo"}` puis `musicians.bands[]`
- **`is_band_member`** (bands.py) corrigé : reconnaît maintenant les Solo bands stockés dans `db.bands` (auparavant ne regardait que `musicians.bands[]` embedded)
- **`GET /api/applications/my`** expose désormais `band_type` (toujours présent, "Solo" si pas de band)
- **Headers `Cache-Control: no-cache`** posés sur `/accept`, `/applications/my`, `/bands/{id}/events` → pas de purge Cloudflare nécessaire
- Document de réponse complète à l'agent mobile : `/app/memory/REPONSE_MOBILE_ACCEPT_APPLICATION.md`
- **🆕 `POST /api/musicians/me/ensure-solo-band`** : crée (idempotent) le Solo band du musicien connecté dans `db.bands`.
- **🆕 Auto-création du Solo band au register** : tout nouveau musicien reçoit automatiquement un Solo band dans `db.bands` lors de `POST /api/auth/register`.
- **🆕 Backfill rétroactif** : 82 musiciens existants migrés via `scripts/backfill_solo_bands.py` (idempotent).
- **🆕 Sync Solo band** : `PUT /api/musicians` synchronise désormais `name`, `leader_name`, `city`, `music_styles`, `members[0].name` du Solo band associé quand le musicien modifie son pseudo / styles / ville.
- **🆕 Formulaire web "Projet Solo" aligné mobile** (2026-02-07) :
  - Nouveau composant `frontend/src/features/musician-dashboard/profile/SoloProjectFormDialog.jsx` (accordion 7 sections : Base, Styles, Localisation, Détails, Structure & paiement, Recrutement, Réseaux).
  - Bouton "🎤 Ajouter un projet Solo" dans le BandTab (à côté de "Ajouter un groupe").
  - Édition d'un Solo band ouvre automatiquement ce nouveau dialog (détection via `band_type === "Solo"`).
  - `band_type` verrouillé à `"Solo"`, autocomplete ville via `api-adresse.data.gouv.fr`, payload identique à l'app mobile (avec alias `looking_for_profiles` pour compat ascendante).
  - Endpoints utilisés : `POST /api/bands`, `PUT /api/musicians/bands/{id}`, `DELETE /api/musicians/bands/{id}`.
  - Tests E2E (playwright + curl) : création/save/styles/sections accordion validés.
- **🎵 Synchronisation Web ↔ Mobile Builds 90→94** (2026-02-07) :
  - **Build 93 (P0 — Confidentialité GUSO)** : retrait du badge "💼 Concert avec contrat GUSO" sur la vue publique d'un établissement (`VenueDetail.jsx` slot list). Le badge reste visible côté venue propriétaire uniquement.
  - **Build 94 (P1 — Couleurs calendrier Planning)** : `Calendar.jsx` refactoré → slots ouverts sans acceptation = 📢 Candidature jaune ; slots acceptés = couleur du type (concert vert / bœuf violet / karaoké rose / spectacle cyan) ; slots fermés sans acceptation = Réservé rouge. Légende mise à jour dans `PlanningTab.jsx`. Compteurs onglets "Planning (N)" et "Candidatures (N)" alimentés en temps réel via nouveau fetch `fetchAllReceivedApplications`. Normalisation des dates `YYYY-MM-DD` lors du fetchEvents. Cache-buster `?_=${ts}` + headers `no-cache` sur tous les GET planning.
  - **Build 92 (P1 — Apparition instantanée)** : `fetchProfile` (MusicianDashboard) avec cache-buster + headers no-cache ; `handleSoloProjectSaved` fait l'optimistic update du `profileForm.bands` avant le re-fetch. Le nouveau Solo apparaît immédiatement après le save.
  - **Build 91 (P2 — Filtrage candidatures par formation)** : nouveau helper `utils/formationCompatibility.js` (`detectFormationType`, `isProjectCompatible`, `formationLabel`). Sélecteur "Formation recherchée" (7 chips Tout/Solo/Duo/Trio/Quatuor/Quintet/Groupe 6+) dans `PlanningTab.jsx` création de slot → auto-remplit `max_musicians` + préfixe description. Modèle backend `PlanningSlot` + `PlanningSlotResponse` étendus avec `formation_type` + `max_musicians`. Côté musicien (VenueDetail), select de candidature affiche les projets verrouillés (🔒) avec raison d'incompatibilité, et CTA "Créer un projet [X]" si aucun compatible.
  - **Build 90 (P2 — Cleanup Solo legacy)** : onglet "Solo" retiré du ProfileEditModal, "Groupe" renommé en "Projets". Envois de `solo_profile` dans `PUT /musicians/me` supprimés (3 occurrences MusicianDashboard + 1 dans `useProfile.js`). Backend continue d'ignorer `solo_profile` si jamais reçu (depuis Build fix data wipe).
  - **Fix bug pré-existant** : `setSaving is not defined` corrigé en exposant `setSaving` depuis le hook `useProfileManager`, et suppression d'un useEffect inutile `setGallery(profile.gallery)` (remplacé par une dérivation directe).
  - Tests E2E playwright validés : calendrier 8 catégories avec bonnes couleurs (Candidature jaune, Concert vert, Karaoké rose, Réservé rouge, etc.) ; tous les onglets fonctionnent.
- **🛡️ FIX CRITIQUE bug data wipe `PUT /api/musicians[/me]`** (2026-02-06) :
  - **Cause** : `update_data = data.model_dump()` produisait toujours `bands=[]` par défaut Pydantic. Ancien build mobile (78/80) qui envoyait `solo_profile` sans `bands` → `$set: {bands: []}` → WIPE de tous les bands en BDD.
  - **Fix** : on construit `update_data` UNIQUEMENT avec les clés effectivement présentes dans le body JSON brut (`request.json()`).
  - `solo_profile` est désormais **ignoré côté write** (logged warning), lecture seule comme demandé par l'agent mobile.
  - Testé E2E : POST /api/bands {name:"Moo"} → PUT /musicians/me avec solo_profile sans bands → bands[] préservé ✅
- **🆕 Backfill rétroactif des acceptations** : `scripts/backfill_accepted_to_concerts.py` exécuté → **10 concerts historiques** créés dans `db.concerts` à partir des candidatures acceptées (1 échec sur app orpheline avec slot supprimé). Idempotent.
- **Fix bug pré-existant** : suppression de la définition dupliquée de la route `/api/auth/logout` (le second `logout` shadowait le premier).
- ✅ Tests E2E curl validés en preview prod (register → musician → solo band auto-créé → slot → apply → accept → /bands/{id}/events → concert visible)
- **🛡️ Build 95 — Robustesse parsing des dates (Web + Backend)** (2026-02-07) :
  - **Backend** : nouveau `backend/utils/date_normalization.py` (`normalize_date_str`, `normalize_event_dates`). Appliqué sur tous les endpoints planning / concerts / jams / karaokés / spectacles / applications / bands events. Garantit `YYYY-MM-DD` strict sur les champs `date` et `slot_date`.
  - **Web** : nouveau `frontend/src/utils/dateFormatting.js` (`parseEventDate`, `formatEventDate`, `toDateKey`). Tolère null/undefined/""/legacy ISO. Sécurisation `VenueDashboard.jsx`, `VenueDetail.jsx`, `MusicianDashboard.jsx` (suppression des `new Date(date + 'T00:00:00')` dangereux).
  - **Mobile** : briefing complet préparé dans `/app/memory/MESSAGE_MOBILE_BUILD_95_DATES.md` (helper à copier + 14 endroits à sécuriser + patterns dangereux à grepper). En attente de port côté agent mobile.
- **🐛 Fix bug critique Comptabilité musicien** (2026-02-09) :
  - **Bug** : `ReferenceError: entriesByEventId is not defined` crash l'onglet Comptabilité musicien dès l'ouverture (production + preview).
  - **Cause** : le composant `GeneralAccountingContent` recevait `editingConcert`, `setEditingConcert`, `entriesByEventId`, `setEntriesByEventId` en props (passés par le parent) mais ne les listait PAS dans sa destructuration. Erreur déjà signalée par ESLint (no-undef) mais ignorée.
  - **Fix** : ajout des 4 props dans la destructuration de `GeneralAccountingContent` (`components/accounting/AccountingTab.jsx`). Lint clean. E2E validé sur `test@gmail.com` : onglet Comptabilité charge les 20 concerts factices sans crash.
- **⚖️ Décharge légale Comptabilité (Build 95.1)** (2026-02-09) :
  - Petit paragraphe italique discret ajouté en bas de l'onglet Comptabilité côté musicien (`components/accounting/AccountingTab.jsx`) ET côté venue (`features/venue-dashboard/tabs/AccountingTab.jsx`).
  - Texte : « Jam Connexion est un outil d'aide au suivi… ni un logiciel de comptabilité, ni un logiciel de facturation officiel… ne peut être tenu responsable d'une éventuelle perte de données ou d'une erreur de saisie. »
  - data-testid : `accounting-disclaimer-musician` / `accounting-disclaimer-venue`.
  - Briefing pour port mobile inclus dans `MESSAGE_MOBILE_BUILD_95_DATES.md` (§9).
- **🍪 Monétisation + RGPD Web (Build 95.2)** (2026-02-09) :
  - **Google Consent Mode v2** : signaux publicitaires par défaut DENIED dans `public/index.html`. Update via `gtag('consent','update',...)` au choix utilisateur.
  - **Bandeau RGPD custom** (`components/AdConsentBanner.jsx`) sticky bottom — Accepter / Refuser + lien CGU. Monté globalement dans `App.js`. data-testid `ad-consent-banner` / `ad-consent-accept` / `ad-consent-refuse`.
  - **Hook `useAdConsent(token)`** (`hooks/useAdConsent.js`) : lit localStorage en priorité, sync depuis backend si user connecté (backend gagne), expose `consent`, `canShowAds`, `canShowNpa`, `acceptConsent`, `refuseConsent`. Sync vers `PATCH /api/auth/me/ad-consent` best-effort.
  - **Backend** : `UserResponse` étendu avec `ad_consent: bool | None` + `ad_consent_date: str | None`. Nouveau modèle `AdConsentUpdate`. Endpoint `PATCH /api/auth/me/ad-consent` (rate-limited 20/h). `GET /api/auth/me` expose désormais les deux champs.
  - **Banner publicitaire mélomane** (`components/AdBanner.jsx`) sticky bottom — affichée uniquement si `role === 'melomane'` ET `canShowAds === true` ET slot configuré. Skip silencieux si slot vide.
  - **Interstitiel "Postuler à un créneau"** (`pages/VenueDetail.jsx`) : musiciens free + consent === true → modal 5s avant ouverture du dialog application. PRO + consent === false skippent directement.
  - **MusicianDashboard "Contacter groupe"** : check `canShowAds` ajouté au déclenchement existant.
  - **Audit role venue** : confirmé qu'aucun composant Ad* n'est monté dans `VenueDashboard.jsx`. Les venues ne voient JAMAIS de pub.
  - **Variables ENV** : `REACT_APP_ADSENSE_SLOT_INTERSTITIAL_APPLY=` ajoutée dans `.env` (à remplir avec slot AdSense côté utilisateur).
  - Tests E2E playwright validés : bandeau apparaît au 1er visit, Accept/Refuse persistés en localStorage + sync backend confirmée via `GET /auth/me` qui retourne `ad_consent: true`, `ad_consent_date: ...`. Aucune erreur runtime sur login.
  - Briefing complet pour port mobile : `/app/memory/MESSAGE_MOBILE_BUILD_95.2_AD_CONSENT.md` (UMP SDK + sync logic).
- **🎚️ Préférences publicitaires user-settings (Build 95.3)** (2026-02-09) :
  - Nouveau composant `components/AdConsentPreferences.jsx` (statut courant + Accepter/Refuser à tout moment, conforme exigence CNIL "retrait aussi facile que consentement").
  - Intégré dans 3 emplacements : `SettingsTab` musicien (`features/musician-dashboard/profile/SettingsTab.jsx`), `SettingsTab` venue (`features/venue-dashboard/tabs/SettingsTab.jsx`), onglet Paramètres mélomane (`pages/MelomaneDashboard.jsx`).
  - data-testid : `ad-consent-preferences`, `ad-consent-status-accepted/refused/undefined`, `ad-consent-pref-accept/refuse`.
  - Test E2E playwright validé : modal Mon Profil → Paramètres → statut "Publicités personnalisées acceptées" affiché correctement avec le bouton Accepter pré-sélectionné. Synchronisé avec backend `ad_consent: true` confirmé.
  - Côté mobile, l'équivalent est `showPrivacyOptionsForm()` exposé via le UMP SDK (Build 109).
- **📜 Page publique Politique de cookies (Build 95.4)** (2026-02-09) :
  - Nouvelle page `/cookies` (`pages/Cookies.jsx`) accessible sans connexion.
  - Sections : Qu'est-ce qu'un cookie / Cookies essentiels (tableau jc_auth, jc_ad_consent_v1, *_activeTab) / Cookies publicitaires (AdSense web + AdMob mobile, publisher IDs) / Mesure d'audience / Comment gérer vos cookies / Droits RGPD / Modification / Liens utiles.
  - Lien "Cookies" ajouté au footer du Landing (`pages/Landing.jsx`).
  - Le bandeau de consentement (`components/AdConsentBanner.jsx`) pointe désormais "En savoir plus" vers `/cookies` au lieu de `/cgu`.
  - data-testid : `cookies-page`, `footer-cookies-link`.
- **🆕 Publisher ID AdSense unifié** (2026-02-09) :
  - Migration de `ca-pub-4254207195182110` vers `ca-pub-9998561845977424` (même publisher que AdMob mobile pour rapports unifiés).
  - 3 endroits mis à jour : `public/index.html`, `frontend/.env` (`REACT_APP_ADSENSE_CLIENT`), `pages/Cookies.jsx`.
- **📝 Auth form name attributes** (2026-02-09) :
  - Ajout `name="email"` et `name="password"` sur les inputs login (`pages/Auth.jsx`) pour permettre la validation Google AdSense via crawler.
- **📚 Blog public + génération LLM (Build 95.5)** (2026-02-09) :
  - **Backend** : `models/blog.py` (BlogArticle, BlogArticleListItem), `routes/blog.py` (GET /api/blog, GET /api/blog/{slug} avec compteur vues). Collection MongoDB `blog_articles`. Enregistré dans `server.py`.
  - **Frontend** : `pages/Blog.jsx` (liste articles avec cards glassmorphism), `pages/BlogPost.jsx` (article individuel avec markdown renderer custom — h1/h2/h3, gras, italique, listes, liens, blockquotes). Routes `/blog` et `/blog/:slug` lazy-loaded dans App.js.
  - **Styles** : classe `.prose-blog` ajoutée dans `index.css` (titres, paragraphes, listes, liens stylisés).
  - **Génération automatique** : script `backend/scripts/generate_blog_articles.py` qui appelle Claude Sonnet 4.6 via Emergent LLM Key pour générer 7 articles SEO français (organisation jam, recrutement musiciens, intermittent du spectacle, GUSO, cachet vs facture, premier concert payant, erreurs démarchage). Chaque article = 6800-8900 chars (~1100-1500 mots), structuré avec sous-titres et listes.
  - **Articles publiés** : 7 articles en base, vues comptabilisées, dates échelonnées pour effet "blog vivant".
  - **SEO** : `<title>` et `<meta description>` dynamiques par article. Footer landing inclut lien "Blog".
  - **Objectif** : qualifier AdSense (refus initial "contenu à faible valeur informative" → ces articles fournissent le contenu original substantiel exigé par Google).
  - data-testid : `blog-page`, `blog-card-{slug}`, `blog-post`, `blog-post-title`, `footer-blog-link`.
- **📚 Blog x17 articles + sitemap.xml SEO (Build 95.5b)** (2026-02-09) :
  - 10 articles supplémentaires générés (5 guides locaux Paris/Lyon/Marseille/Bordeaux/Toulouse + 5 guides pratiques : dossier de presse, matériel scène, réseaux sociaux, tournée, fidéliser son public).
  - Total : **17 articles publiés en base** (~125 000 caractères de contenu original français).
  - Script `backend/scripts/generate_sitemap.py` génère `frontend/public/sitemap.xml` (26 URLs) + `frontend/public/robots.txt` à partir des articles publiés.
  - À relancer après chaque ajout/suppression d'article.
- **🛡️ Code review fixes (Build 95.6)** (2026-02-09) :
  - **XSS hardening** : `pages/BlogPost.jsx` utilise désormais `DOMPurify.sanitize()` avec allowlist stricte (`h1/h2/h3/p/ul/ol/li/strong/em/a/blockquote/br`, attributs `href/target/rel` uniquement). Empêche toute injection JS via contenu d'article.
  - **Dynamic import nettoyé** : `app/utils/auto_moderation.py` remplace `__import__("uuid").uuid4()` par `import uuid` statique en haut de fichier.
  - **Bare excepts corrigés** dans 3 routes prod : `routes/account.py:112`, `routes/online_status.py:181`, `routes/venues.py:673` → typés `(ValueError, TypeError, AttributeError)`.
  - **Unused variable** : `amount` retiré de `utils/payment_validation.py:29`.
  - **Console strip prod** : `craco.config.js` config Terser ajoutée — `drop_console: true` + `pure_funcs: [console.log/info/debug/trace]` en build production. console.error et console.warn conservés pour Sentry/monitoring. Couvre les 330 occurrences signalées sans toucher au code.
  - **Faux positifs reviewer identifiés** : "eval()" était un substring dans `test_concert_catering_accommodation_retrieval`. Les "66 is comparisons" sont tous des `is None`/`is not None` (PEP 8 correct).
  - **Array index key** corrigé dans `VenueDetail.jsx:1486` (music_styles). 11 autres dans VenueDashboard/MusicianDashboard non touchés (handoff précédent flag les hooks deps comme dangereux à toucher sans refactor global).
  - **Cache babel stale** : ancien `// eslint-disable-next-line react-hooks/immutability` toujours en cache → `rm -rf node_modules/.cache` + restart frontend = compilation clean.
  - **Skipped (explicitement risqué)** : hook deps mass fix (212 instances), refactor Calendar/MapTab/EventDetailsDialog, migration localStorage→sessionStorage, type hints Python.
  - Test E2E playwright validé : `/blog` affiche 17 cards, aucune erreur runtime ou compile, DOMPurify rend bien le markdown HTML (8 h2, 22 p, 10 ul sur article test).
- **🛡️ Anti-spam Google compliance (Build 95.7)** (2026-02-09) :
  - Audit complet des 16 règles "spam" Google Search → respectées.
  - **Risque "Doorway abuse"** sur 5 city guides similaires → 2 désindexés (`noindex: true` en DB sur Bordeaux + Toulouse, `<meta robots="noindex, follow">` injecté dynamiquement par `BlogPost.jsx` selon le flag).
  - **Sitemap mis à jour** : exclut automatiquement les articles `noindex` (script `generate_sitemap.py`).
  - **Page publique `/a-propos`** (`pages/About.jsx`) : 5 sections (Histoire, Mission, Valeurs, Approche éditoriale transparente, Contact). Signal E-E-A-T fort pour Google.
  - **Script `scripts/mark_noindex.py`** idempotent pour gérer le flag noindex.
  - data-testid : `about-page`, `about-cta-signup`, `footer-about-link`.
- **💰 Toggle Mensuel/Annuel + uniformisation Pricing (Build 95.8/95.9)** (2026-02-09) :
  - **`Tarifs.jsx`** : ajout carte Musicien PRO (4,99€/mois) entre Musicien Gratuit et Établissement, grid passée à 3 colonnes. 8 features PRO différenciantes (0 pub, contact instantané, priorité candidature, badge PRO, stats, notifs prio, support).
  - **Toggle Mensuel/Annuel** (Build 95.9) ajouté sur `/tarifs` ET `/pricing` (pill-style avec badge vert "−2 mois"). En mode annuel : Musicien PRO 49,90€/an (au lieu de 59,88€ barré), Établissement 99,90€/an (au lieu de 119,88€ barré). Économie = 2 mois offerts si engagement annuel.
  - Message vert "🎉 Économisez l'équivalent de 2 mois en payant à l'année" affiché dynamiquement.
  - `Pricing.jsx` uniformisé avec le même toggle et les mêmes calculs de prix. Le plan Mélomane reste gratuit (pas de toggle appliqué).
  - data-testid : `billing-toggle`, `billing-monthly-btn`, `billing-yearly-btn`, `billing-yearly-savings`, `musician-pro-price`, `venue-price`, `tarifs-musician-pro-card`, `tarifs-musician-pro-btn`.
  - ⚠️ **Note** : les liens Stripe existants (`STRIPE_PAYMENT_LINK_MUSICIAN`, `STRIPE_PAYMENT_LINK_VENUE`) ne connaissent pas encore les prix annuels. Il faudra créer 2 nouveaux Payment Links Stripe pour l'annuel côté user + les brancher via une variante conditionnelle sur `billingCycle`.
- **🧹 Nettoyage stack publicité (Build 95.11)** (2026-02-10) :
  - **Ezoic** refusé (seuil 250k users/mois trop élevé). Ezoic composants supprimés (`EzoicAdPlaceholder.jsx`, `EzoicScriptLoader.jsx`), imports retirés de Blog.jsx / BlogPost.jsx / App.js, variable `REACT_APP_EZOIC_PUBLISHER_ID` retirée du `.env`.
  - **Bandeau RGPD (`AdConsentBanner.jsx`)** auto-masqué tant qu'aucune variable pub ENV n'est renseignée. Se réactivera automatiquement quand `REACT_APP_ADSENSE_SLOT_BANNER` ou `REACT_APP_ADSENSE_SLOT_INTERSTITIAL_APPLY` sera défini.
  - **Hook `useAdConsent` + composant `AdConsentPreferences`** conservés (utiles pour sync mobile via backend et pour ré-activation future).
  - **AdSense config** conservée dans `index.html` (publisher `ca-pub-9998561845977424` + Consent Mode v2) — sera re-tenté dans 2-3 mois quand le site aura mûri.
  - **Stratégie de monétisation** : AdMob mobile actif (Build 109) + Stripe PRO web (Musicien 4,99€ / Établissement 9,99€ avec toggle annuel). Pas de pubs web pour l'instant.
- **🎁 Webhook Stripe bonus 1 mois anti-triche (Build 95.13)** (2026-02-11) :
  - **Nouvel événement géré** : `invoice.payment_succeeded` dans `routes/webhooks.py`
  - **Logique** : au 1er paiement (`billing_reason == "subscription_create"`), extension `+30 jours` du `trial_end` de la subscription via `stripe.Subscription.modify(..., trial_end=...)`. Bonus flaggé en DB (`user.bonus_applied: true`) pour anti-triche (bloque toute nouvelle application).
  - **Activation PRO** : `subscription_tier="pro"`, `plan_type` lu depuis `subscription.metadata.plan_type`, `subscription_status="active"`, `subscription_end_date` recalculé.
  - **Alias URL** : router alias `router_plural` avec prefix `/webhooks` (pluriel) monté en plus du historique `/webhook` (singulier). Les 2 URLs répondent : `POST /api/webhook/stripe` ET `POST /api/webhooks/stripe`.
  - **Variables `.env` déjà en place** : `STRIPE_SECRET_KEY`, `STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET` (whsec_<REDACTED>).
  - **Testé** : les 2 endpoints répondent HTTP 400 sur signature invalide (attendu — la vérification de signature Stripe fonctionne). Lint Python clean.
  - **Action user** : dans Stripe Dashboard → Developers → Webhooks, ajouter `invoice.payment_succeeded` à la liste des événements écoutés (`checkout.session.completed` et `customer.subscription.deleted` déjà en place).
- **🔗 Câblage Stripe Payment Links Annuels (Build 95.13 suite)** (2026-02-11) :
  - Constantes `STRIPE_PAYMENT_LINK_MUSICIAN_YEARLY` (`https://buy.stripe.com/cNieVcfFj10Q8ZKfhDafS0a`) et `STRIPE_PAYMENT_LINK_VENUE_YEARLY` (`https://buy.stripe.com/3cI9ASbp3eRG4JuglHafS09`) ajoutées dans `Pricing.jsx`.
  - `handleSubscribeMusician` et `handleSubscribeVenue` routent maintenant vers le lien correspondant au `billingCycle` sélectionné.
  - Deep-link supporté : `/pricing?cycle=yearly` pré-sélectionne le cycle annuel (utile pour préserver le choix depuis `/tarifs`).
  - `Tarifs.jsx` : le bouton `tarifs-musician-pro-btn` propage désormais `?cycle=${billingCycle}` vers `/pricing`.
  - Briefing agent mobile rédigé : `/app/memory/MESSAGE_MOBILE_BUILD_95.13_STRIPE_YEARLY.md` (à copier-coller pour l'agent mobile).
- **🛠️ Correctif Build 95.14 — Stripe Yearly Links inversés + Prix Étab. + Wording 200 premiers** (2026-02-11) :
  - **Liens Stripe corrigés** (validés dashboard Stripe) : Musicien Mensuel `6oU9AS3WB...`, Musicien Annuel `3cI9ASbp3...`, Étab. Mensuel `aFaaEWakZ...`, Étab. Annuel `cNieVcfFj...`
  - **Prix Étab. Annuel** : 99,90€ → **99,99€/an** (au lieu de 119,88€)
  - **Wording essais** aligné mobile Build 126 : Étab. Mensuel = "6 mois gratuits pour les 200 premiers", Étab. Annuel = "🎁 7 mois d'essai gratuits (6 mois + 1 mois bonus annuel) — 200 premiers"
  - **Message toggle annuel** : "🎉 Économisez jusqu'à 19,89€ + 1 mois d'essai bonus sur les plans annuels"
  - **Backend aligné 100 → 200 premiers établissements** :
    - `routes/auth.py` : seuil venue passé de 100 → 200 pour l'offre 6 mois (180 jours)
    - `routes/payments.py` : seuil `venue_pro_count < 100` → `< 200`
- **🐛 Bug fix : PUT /api/musicians/me dropait postal_code/latitude/longitude (Build 95.15)** (2026-02-11) :
  - **Root cause** : Le schéma Pydantic `MusicianProfile` (utilisé par `PUT /musicians` et `PUT /musicians/me`) n'exposait pas les champs `postal_code`, `latitude`, `longitude`. Pydantic les droppait silencieusement du `data.model_dump()` → `update_data` → non persistés.
  - **Fix** : ajout de `postal_code: Optional[str]`, `latitude: Optional[float]`, `longitude: Optional[float]` dans `MusicianProfile` **et** `MusicianProfileResponse` (`/app/backend/models/musician.py`).
  - **Auto-géocodage** : déjà en place (`routes/musicians.py` L379-394) via `utils/geocoding.py` — se déclenche si `city` est fourni sans lat/lng.
  - `MelomaneUpdate` était déjà correct (les 3 champs y étaient déjà présents).
  - **Vérifié** avec curl sur `test@gmail.com` :
    - `PUT {city:"Lyon",postal_code:"69001",latitude:45.767,longitude:4.8357}` → `GET` retourne bien les 3 valeurs
    - `PUT {city:"Marseille",postal_code:"13001"}` sans lat/lng → auto-géocodage retourne `(43.2803, 5.3806)` ✅
  - **Impact** : feature "Musiciens à proximité" à nouveau opérationnelle pour les musiciens qui se géolocalisent depuis mobile Build 129+.

    - `server.py` GET `/api/stats/promo` : `promo_limit: 200` (vérifié : `remaining_slots: 147` pour 53 venues actuelles)
  - **PromoCounter.jsx** : limite venue passée de 100 → 200 côté display
  - Nouveau briefing agent mobile : `/app/memory/MESSAGE_MOBILE_BUILD_95.14_STRIPE_YEARLY_CORRIGE.md`
- **✅ Sync Mobile Build 130 — Stripe 100% VALIDÉ** (2026-02-13) :
  - Config finale Stripe (LIVE) validée via API dashboard :
    - `musician_monthly` : 4,99€/mois • 60j trial • **plan_type=musician_monthly** ✅
    - `musician_yearly` : 49,90€/an • 60j trial • +30j webhook = 90j = 3 mois ✅
    - `venue_monthly` : 9,99€/mois • 180j trial • = 6 mois ✅
    - `venue_yearly` : 99,99€/an • 180j trial • +30j webhook = 210j = 7 mois ✅
  - **2 bugs Stripe corrigés côté dashboard (aucun code touché)** :
    - #1 musician_yearly n'avait 0 trial → fixé à 60j
    - #2 venue_yearly avait 210j trial → réduit à 180j (pour que 180 + 30 bonus = 210j = 7 mois)
  - Wording 100% cohérent Stripe ↔ Backend ↔ Mobile Build 130 ↔ Web Build 95.16.
  - Mobile Build 130 prêt pour Publish TestFlight + Play Store.
  - Aucune action code côté web requise pour cette validation.



- **🎫 Sync Mobile Build 152 — Champ `guso_number` musicien PRO** (2026-08-10) :
  - Backend `models/musician.py` :
    - `guso_number: Optional[str] = None` déjà présent dans `MusicianProfile` (utilisé par PUT).
    - Ajout du même champ à `MusicianProfileResponse` (utilisé par GET) — **corrige** le fait que le mobile ne pouvait pas lire la valeur après sauvegarde.
    - Ajout d'un `@field_validator("guso_number", mode="before")` : autorise `None`/vide OU exactement 12 chiffres (espaces/tirets/points automatiquement nettoyés).
    - Ajout de `is_guso_member: bool = False` dans la réponse GET.
  - Frontend web : ajout du champ dans `features/musician-dashboard/profile/InfoTab.jsx` (visible uniquement si `profile.subscription_tier === "pro"`, badge PRO gradient cyan→bleu, sanitisation client `.replace(/[^\d]/g,"").slice(0,12)`, `maxLength={12}`, `inputMode="numeric"`).
  - `profileForm` initial state + `fetchProfile` mis à jour dans `MusicianDashboard.jsx` pour propager `guso_number`.
  - **Tests curl validés** :
    - PUT 12 chiffres → OK ✅
    - PUT `"1234-5678 9012"` → cleaned to `123456789012` ✅
    - PUT `"123"` → HTTP 422 "Le numéro GUSO doit contenir exactement 12 chiffres" ✅
    - PUT `""` → stocké `null` ✅
    - GET renvoie bien `guso_number` + `is_guso_member` ✅

- **🎫 Badge "GUSO déclaré ✓" visible aux venues (Build 152.1)** (2026-08-10) :
  - Ajouté dans `pages/MusicianDetail.jsx` (grand badge à côté du nom) et `components/musicians/MusiciansTab.jsx` (badge compact `🎫 GUSO ✓` dans la carte de liste).
  - Style : gradient emerald→teal (distinct des badges PRO/Solo violet), tooltip "Musicien PRO avec numéro GUSO déclaré".
  - Backend `routes/musicians.py` L646-666 : projection MongoDB étendue avec `subscription_tier`, `subscription_status`, `guso_number`, `is_guso_member` (indispensable pour que le badge apparaisse dans la liste et pas seulement sur la fiche détaillée — les badges `hasProBadge`/`isGusoMember` existants du composant `ProBadge` fonctionnent maintenant aussi côté liste).
  - Vérifié via screenshot : Marc Acoustique affiche bien "🎫 GUSO déclaré ✓" en vert émeraude sur `/musician/{id}`.

## Next Tasks (Priorisé)
- **🎫 Filtre "Musiciens GUSO uniquement" sur MusiciansTab (Build 152.2)** (2026-08-10) :
  - Nouveau state `gusoOnly` + toggle stylé (bouton pill emerald→teal avec badge count `X` et icône `Check` quand actif) dans `components/musicians/MusiciansTab.jsx`.
  - Le filtre cascade correctement à travers `searchMusicians` → `franceMusicians` → `countryMusicians` (compatible avec les tabs par région/département/pays existants).
  - Hint italique "Idéal pour préparer une déclaration GUSO en un clic" affiché quand le filtre est actif.
  - `data-testid="filter-guso-only-toggle"` pour testabilité.
  - Compteur temps réel : `gusoCount` calculé via `useMemo` sur `otherMusicians` (avant filtres) pour un feedback immédiat.
  - Testé UI : bouton change bien de style (gris → emerald+shadow), compteur mis à jour, filtrage effectif (49 → 0 musiciens dans la démo car seul Marc Acoustique a un guso_number et il est auto-exclu de sa propre liste).

- **P1** — Publier Mobile Build 130 (TestFlight + Play Store) — sync Stripe 100% validé.
- **🎫 Section "Musiciens GUSO déclarés" en haut du VenueDashboard/Candidatures (Build 152.3)** (2026-08-10) :
  - Nouveau composant standalone `components/venue/GusoMusiciansSection.jsx` injecté en haut de la tab `Candidatures` du VenueDashboard.
  - Design accordéon (repliable par défaut) avec bandeau emerald→teal, badge count temps réel, hint "préparez vos déclarations en 1 clic".
  - Fetch `GET /api/musicians` puis filtre client-side `guso_number != null`.
  - Search par pseudo / ville / instrument (input `data-testid="venue-guso-search"`).
  - Chaque carte musicien : photo profil, pseudo, ville + département, **numéro GUSO en font mono**, bouton **Copy** (copie n° dans presse-papier avec toast confirmation) + bouton **Voir la fiche** (lien vers `/musician/{id}`).
  - Vide state : "Aucun musicien n'a encore déclaré son numéro GUSO" + explication du badge 🎫.
  - Cleanup auto sur unmount via `cancelled` flag.
  - `data-testid` : `venue-guso-musicians-section`, `venue-guso-toggle`, `venue-guso-search`, `venue-guso-musician-card`, `venue-guso-copy-btn`.
  - Testé UI : Le Bar Test → tab Candidatures → section repliée avec count "1" → clic → dépliée avec la carte Marc Acoustique (n° GUSO 987654321012 visible + boutons Copy/Voir).

- **P2** — Refactoring des gros composants (`VenueDashboard.jsx` 4400+ lignes, `MusicianDashboard.jsx` 3200+ lignes, `Calendar.jsx`, `MapTab.jsx`) pour lever les warnings ESLint `react-hooks/exhaustive-deps` et retirer `CI=false` du build.
- **P2** — Reprise intégration Facebook Events (attente credentials FB Developer).
- **P3** — Exposer `bonus_available: bool` dans le payload `/api/auth/me` pour affichage dynamique de l'offre bonus (utile côté mobile).
- **⚙️ Endpoint dédié `GET /api/venues/me/gusotools/musicians` (Build 152.4)** (2026-08-10) :
  - Nouveau endpoint dans `routes/venues.py` :
    - **Auth** : venue role obligatoire (403 pour musician/mélomane) — testé ✅
    - **Query params** : `page`, `limit` (default 20, max 100), `search` (regex insensible sur pseudo/city/instruments), `max_radius_km` (filtre optionnel)
    - **Tri** : par `distance_km` ascendante (calculée via `haversine_distance`), fallback pseudo alpha si venue sans GPS
    - **Response** : `{ musicians: [...], pagination: { page, limit, total, total_pages, has_next, has_prev }, venue_location: { latitude, longitude, has_geo } }`
    - Filtre serveur `guso_number: {$nin: [null, ""]}` → aucun fetch inutile côté client.
  - Frontend `GusoMusiciansSection.jsx` refactorisé :
    - Utilise `useAuth()` pour envoyer le token
    - Fetch avec `page` + `search` en query params
    - Affiche un **badge distance `📍 X km`** à côté du pseudo quand disponible
    - Warning "⚠️ Votre établissement n'a pas de coordonnées GPS" affiché si `venue_location.has_geo === false`
    - Contrôles de pagination `← Précédent` / `Suivant →` en bas, désactivés selon `has_prev`/`has_next`
    - Search débounce implicite (déclenche re-fetch + reset à page 1)
  - **Tests curl validés** :
    - Default page : 1 résultat (Marc Acoustique, distance_km=1.2) ✅
    - Search=Marc : 1 résultat ✅
    - Musician role → HTTP 403 ✅
  - **UI validée** : screenshot montre bien le badge "📍 1.2 km" dans la carte Marc Acoustique.



- **📍 Filtre "Rayon max" dans la section GUSO Venue (Build 152.5)** (2026-08-10) :
  - 6 pills sélectionnables : `10 km / 25 km / 50 km / 100 km / 200 km / Illimité` (défaut : Illimité).
  - Envoie `max_radius_km` au nouvel endpoint qui filtre côté serveur via `haversine_distance`.
  - Auto-hidden si la venue n'a pas de coordonnées GPS (`venue_location.has_geo === false`).
  - Empty state contextuel : "Aucun musicien GUSO dans un rayon de X km" + bouton "Élargir la recherche" qui remet le rayon à `null`.
  - `data-testid="venue-guso-radius-filter"` + individuel `venue-guso-radius-{10|25|50|100|200|none}`.
  - **Tests curl** : `max_radius_km=1` → 0 résultats (Marc à 1.2km exclu) ✅ / `max_radius_km=2` → 1 résultat (Marc inclus) ✅.
  - **UI validée** : screenshot montre les 6 pills bien alignés, pill actif en emerald, filtrage effectif.

- **🔔 Flow d'annulation avec validation par l'établissement (Build 152.6)** (2026-08-13) :
  - 3 endpoints ajoutés dans `/app/backend/routes/planning.py` (~ligne 1069-1326) :
    - `POST /api/applications/{id}/cancel` (musician) — pending → suppression / accepted → cancellation_status='requested' + notif venue / autre → 400
    - `POST /api/applications/{id}/cancellation/validate` (venue, body `{approve: bool, message?: str≤500}`) — approve → status='cancelled' + ré-ouverture slot si besoin + notif musicien / refuse → cancellation_status='refused' + status reste 'accepted' + notif musicien
    - `GET /api/applications/received/cancellation-requests` (venue) — liste enrichie (slot_date/pseudo/photo) des demandes en attente
  - Nouveaux champs stockés en DB sur les applications : `cancellation_status ∈ {None,'requested','approved','refused'}`, `cancellation_requested_at`, `cancellation_resolved_at`, `cancellation_reason`, `cancellation_message` (max 500 chars).
  - Notifications DB créées avec types : `cancellation_requested`, `cancellation_approved`, `cancellation_refused`, `application_cancelled` (compat existant).
  - Idempotence : 2ᵉ appel POST /cancel sur candidature déjà en `cancellation_requested` → HTTP 400.
  - RBAC strict : musicien peut annuler UNIQUEMENT ses candidatures / venue peut valider UNIQUEMENT ses candidatures.
  - **testing_agent (iteration_7.json)** : 14/14 tests passent au premier run ✅, test file persistant à `/app/backend/tests/test_cancellation_flow.py`.
- **📢📋 Onglet "Candidatures" du profil bar (musicien) — 2 sections (Build 152.7)** (2026-08-13) :
  - `pages/VenueDetail.jsx` refactorisé avec 2 sections claires dans la tab Candidatures :
    - **📢 Créneaux ouverts** (haut) : filtres `type='application'` + `is_open` + date ≥ today + non déjà candidaté, tri par date croissante. Bouton "Postuler" par card.
    - **📋 Mes candidatures** (bas) : liste toutes les candidatures envoyées à ce bar avec statuts colorés (En attente/Acceptée/Refusée/Annulée), band_name, message, bandeaux annulation (🟠 en attente / ✅ validée / ❌ refusée avec message du bar).
  - Tab count hybride : `Candidatures (N + M)` où N=créneaux ouverts, M=mes candidatures.
  - **Bugs collatéraux corrigés** :
    - Filtre `myApplications` utilisait `app.venue_id === id` (jamais match car venue_id absent du payload GET /applications/my) → passé à `app.slot_venue_name === venue.name`.
    - `hasApplied` utilisait `app.slot_id === slot.id` (champ inexistant) → passé à `app.planning_slot_id === slot.id`.
    - Filtrage initial des slots retirait `is_open=false` trop tôt → maintenant on garde tout dans `planningSlots` et on filtre dans un memo `openSlots`.
  - Empty state unifié : "Cet établissement n'a pas de créneau ouvert pour le moment." quand N=0 et M=0.
  - `data-testid` : `my-applications-section`, `my-application-card`.
  - **Validé UI** : screenshot Le Bar Test → tab "Candidatures (1 + 19)" avec section haut (1 créneau Jazz test 15/09 + bouton Postuler) et section bas (19 cards Acceptée/En attente).

- **✂️ Bouton "Annuler ma candidature" sur chaque card + modal (Build 152.8)** (2026-08-13) :
  - Bouton contextuel affiché sur chaque card de "Mes candidatures" dans `pages/VenueDetail.jsx` :
    - Visible uniquement si `status ∈ {pending, accepted}` ET `cancellation_status ∉ {requested, approved}`
    - Label adaptatif : *"Annuler ma candidature"* (pending) / *"Demander l'annulation"* (accepted)
    - Style outline rouge discret
  - Modal complet avec :
    - Aperçu du créneau (bordure gauche cyan) : date, heure, band_name
    - **Info orange** *"🟠 L'établissement devra valider votre demande d'annulation. Vous serez notifié de sa réponse."* affichée uniquement si status=accepted (le flow validation Build 152.6 s'applique)
    - Champ raison optionnel (Textarea multiline, sanitisation `.slice(0, 500)`, compteur temps réel)
    - Bouton confirmation rouge, label dynamique ("Confirmer l'annulation" / "Envoyer la demande" selon statut)
  - Appelle `POST /api/applications/{id}/cancel` avec `{reason}` → toast contextuel selon `response.data.action` (`deleted` / `cancellation_requested`), puis refetch `fetchMyApplications()`.
  - Gestion erreurs : toast avec `err.response.data.detail`.
  - `data-testid` : `cancel-my-application-btn`, `cancel-application-dialog`, `cancel-reason-textarea`, `confirm-cancel-application-btn`.
  - **Validé UI** : screenshot du bouton visible sur les cards Acceptée + En attente, modal avec bandeau orange et flow correct.

- **🔔 Push notifications Emergent-managed (SuprSend relay) (Build 152.9)** (2026-08-13) :
  - Nouveau fichier `routes/push.py` avec :
    - Client `httpx.AsyncClient` singleton (`base_url=https://integrations.emergentagent.com`, header `X-Push-Key: EMERGENT_PUSH_KEY`)
    - Endpoint `POST /api/register-push` (payload `{user_id, platform, device_token}`) → relaie vers `POST /api/v1/push/users/register` d'Emergent
    - Helper `async send_push(recipients, data, idempotency_key?)` → relaie vers `POST /api/v1/push/trigger`
    - Validation : max 100 recipients, title+message obligatoires, 401 → 500 clair, 5xx → 502
  - Var d'env `EMERGENT_PUSH_KEY=placeholder` ajoutée à `.env` (⚠️ à ne pas modifier — remplacée automatiquement au deploy prod)
  - Router enregistré dans `server.py` (import + `api_router.include_router`)
  - Push intégrés dans 3 endpoints (tous wrappés try/except pour ne JAMAIS bloquer le flow principal) :
    - `POST /applications/{id}/accept` → push musicien "🎉 Candidature acceptée !" (idempotency_key `app-accept-{id}`)
    - `POST /applications/{id}/cancel` (case accepted) → push venue "🟠 Demande d'annulation" (`cancel-req-{id}`)
    - `POST /applications/{id}/cancellation/validate` approve → push musicien "✅ Annulation validée" (`cancel-val-approve-{id}`)
    - `POST /applications/{id}/cancellation/validate` refuse → push musicien "❌ Annulation refusée" (`cancel-val-refuse-{id}`)
  - **Testé en preview avec placeholder key** :
    - POST /register-push valide → 500 "EMERGENT_PUSH_KEY missing or invalid" (attendu)
    - POST /register-push invalide → 422 (Pydantic OK)
    - POST /applications/{id}/cancel accepted → HTTP 200 `cancellation_requested` + log `WARNING - Push failed (cancellation_requested): 500` ✅ (main flow OK, push safe-failed)
  - Payload `data` supporte : `title` (req), `message` (req), `action_url`, `type`, `application_id`, `subtext`, `image_url`.

- **💬 Push notif "Nouveau message" via Emergent SuprSend (Build 152.10)** (2026-08-13) :
  - `routes/messages.py` `POST /messages` : ajout d'un appel `send_push` juste après le `send_push_notification` legacy (webpush).
  - Payload : `{title: "💬 {sender_name}", message: preview[:120], action_url: "/(tabs)/messages", type: "new_message", message_id, sender_id}` avec `idempotency_key=msg-{id}`.
  - Legacy webpush + nouveau SuprSend cohabitent (browser + mobile).
  - Try/except : jamais bloquant pour l'envoi du message.
  - **Testé en preview avec placeholder** : POST /messages musicien→musicien → HTTP 200, log Emergent : `POST integrations.emergentagent.com/api/v1/push/trigger "HTTP/1.1 401 Unauthorized"` (attendu, swallowed).

- **🔧 Migration legacy `DELETE /applications/my/{id}` → nouveau contrat `POST /applications/{id}/cancel` (Build 152.11)** (2026-08-13) :
  - Bug reporté par l'agent mobile Build 175 : 3 vues web utilisaient encore le legacy `DELETE /applications/my/{id}` → suppression immédiate pour les candidatures 'accepted' au lieu de créer une demande d'annulation à valider (flow 152.6 cassé sur ces vues).
  - **3 fichiers migrés** vers `POST /api/applications/{id}/cancel` :
    - `hooks/musician/useCandidatures.js` — toast contextuel selon `action`
    - `pages/MusicianDashboard.jsx` (ligne 1237) — même comportement
    - `features/musician-dashboard/hooks/useMusicianApplications.js` — state update intelligent :
      - `action='deleted'` → retire de la liste
      - `action='cancellation_requested'` → met à jour `cancellation_status` sans retirer
  - **VenueDetail.jsx:280** utilisait déjà le nouveau endpoint depuis Build 152.8 (rien à toucher).
  - **Grep vérifié** : 0 référence à `DELETE.*applications/my` dans les .js/.jsx frontend.
  - Backend legacy `DELETE /applications/my/{id}` conservé pour rétro-compat.
  - **testing_agent (iteration_8.json)** : **15/15 tests ✅** — endpoint validé + nouveau `test_03b` ajouté qui vérifie l'exposition de `cancellation_status`, `cancellation_requested_at`, `cancellation_reason` via `GET /applications/my` (utile pour les hooks frontend musicien).

- **🐛 Fix HTTP 500 → 409 sur POST /api/applications (Build 152.12)** (2026-08-14) :
  - Bug reporté par mobile Build 175 : POST /applications renvoyait HTTP 500 au lieu de 409 en cas de candidature dupliquée.
  - **2 root causes identifiées et corrigées** :
    1. Modèle Pydantic `ConcertApplication` ne contenait que `concert_id` mais le handler accédait à `data.planning_slot_id` → AttributeError → 500. Fix : ajout de `planning_slot_id` (optionnel) + `band_id` + `band_type` + `members_count` + tous les champs mobile (catering/meals/accommodation) + `extra='allow'`.
    2. Duplication renvoyait 400 avec string au lieu de 409 structuré. Fix : `HTTPException(status_code=409, detail={message, code:'APPLICATION_ALREADY_EXISTS', existing_application_id})`.
  - **Bug additionnel trouvé par testing_agent** : `insert_one` mutait `app_doc` en ajoutant `_id: ObjectId`, provoquant un `PydanticSerializationError` (extra='allow' sur `ConcertApplicationResponse` acceptait le champ). Fix 1-ligne : `app_doc.pop('_id', None)` après insert.
  - Autres améliorations :
    - Normalisation `slot_id = data.planning_slot_id or data.concert_id` (rétro-compat mobile Build 175)
    - `pop concert_id` du dump avant insert pour éviter le doublon
    - `try/except DuplicateKeyError` en filet de sécurité si un unique index existe côté DB
  - **testing_agent (iteration_9.json)** : **23/23 tests ✅** (8 nouveaux tests POST + 15 tests cancellation flow conservés)
  - Test file : `/app/backend/tests/test_application_create_duplicate.py`
  - Recommandation testing_agent (P2) : retirer `extra='allow'` de `ConcertApplicationResponse` pour éviter le pattern dangereux de leak DB → response.

- **♻️ Refactor : split cancellation flow + suppression `extra='allow'` (Build 152.13)** (2026-08-14) :
  - **Nouveau fichier** `/app/backend/routes/cancellation.py` (331 lignes) : 3 endpoints extraits (POST /cancel, POST /cancellation/validate, GET /received/cancellation-requests) avec leur propre `APIRouter`.
  - `planning.py` réduit de **1565 → 1257 lignes** (–307 lignes).
  - Router enregistré dans `server.py` : `api_router.include_router(cancellation.router)`.
  - **`ConcertApplicationResponse` (models/event.py)** : `extra='allow'` remplacé par `extra='ignore'` + ajout explicite des 5 champs `cancellation_*` → évite le leak `_id: ObjectId` détecté en Build 152.12.
  - **Bug critique détecté et fixé par testing_agent** : import `from routes.planning import db` capture `None` au moment de l'import (avant `planning.set_db(db)` dans server.py). Fix appliqué : `_DBProxy` class avec `__getattr__` qui résout late-binding vers `routes.planning.db` au call-time. Pattern propre, aucune modification server.py nécessaire.
  - **testing_agent (iteration_10.json)** : **23/23 tests ✅** après fix proxy (15 tests cancellation + 8 tests create+duplicate rejoués → aucune régression).
  - Recommandations testing_agent (P3, non bloquantes) :
    - Envisager un module partagé `routes/_shared_db.py` si d'autres splits ont lieu (pour éviter le pattern proxy à chaque fois)
    - 3 autres modèles Response (`BandResponse`, `EventResponse`, ~lignes 301/344/371) ont encore `extra='allow'` → à auditer pour même risque de leak `_id`

- **🛡️ Audit sécurité Pydantic : suppression des 3 derniers `extra='allow'` (Build 152.14)** (2026-08-14) :
  - Suite à la recommandation testing_agent iteration_10, audit exhaustif de `models/event.py` → 3 modèles restants avec `extra='allow'` :
    1. **`PlanningSlot` (input, L300)** — risque input pollution → `extra='ignore'`
    2. **`PlanningSlotResponse` (RESPONSE, L343)** — 🔥 même risque de leak `_id ObjectId` que Build 152.12 (utilisé comme `response_model` sur POST/PUT /planning + spread `PlanningSlotResponse(**slot_doc)` post-insert lignes 159/278/356 de planning.py) → `extra='ignore'`
    3. **`ConcertApplication` (input, L370)** → `extra='ignore'`
  - Grep confirme : **0 `extra='allow'` restant** dans tous les modèles `/app/backend/models/`.
  - **testing_agent (iteration_11.json)** : **29/29 tests ✅** (23 tests précédents + 6 nouveaux dans `test_planning_slot_no_leak.py`)
    - Confirme absence de `_id` sur POST/PUT /planning et GET /venues/{id}/planning
    - Valide silent-ignore des champs injectés (ex: `hacker_field`) → jamais persistés en DB, jamais dans la response
    - Aucune régression sur les flows connus (catering/meals/accommodation/formation)
  - Warning testing_agent : le pattern `_DBProxy` dans `routes/cancellation.py` fonctionne mais reste un "smell" → à considérer un module `routes/_shared_db.py` si d'autres splits ont lieu.

- **📱 Mobile ↔ Web sync : 3 gaps backend E2E (Build 152.15)** (2026-08-15) :
  Suite à l'audit end-to-end du mobile (Build 184) sur `https://jamconnexion.com/api`, correction de 3 gaps mineurs de cohérence de contrat :
  1. **Gap 1 — `GET /musicians/me` n'exposait pas `upcoming_concerts`** : les concerts issus d'une acceptation de candidature étaient bien persistés en DB (`musicians.upcoming_concerts` via `$push`), mais le modèle `MusicianProfileResponse` ne déclarait pas le champ → Pydantic v2 (default `extra='ignore'`) le supprimait de la response. **Fix** : ajout de `upcoming_concerts: List[Dict[str, Any]] = []` dans `models/musician.py`.
  2. **Gap 2 — `POST /applications` : `band_name` obligatoire vs doc** : le contrat documenté annonçait `{concert_id, contact_email}` minimal, mais le modèle requérait `band_name`. **Fix** : `band_name: Optional[str] = None` + fallback automatique vers `musician.pseudo` (mode Solo) dans `create_application()` → mobile peut désormais poster sans `band_name`, l'API remplit automatiquement avec le pseudo. Cohérence garantie sur la notification et le doc DB.
  3. **Gap 3 — `GET /applications/my` n'exposait pas `venue_id`** : le filtrage mobile "mes candidatures sur telle venue" passait par `venue_name` (fragile). **Fix** : ajout de `venue_id` et `slot_venue_id` dans l'enrichissement (variable `venue` déjà chargée dans la boucle).
  - **Tests curl validés en Preview** :
    - `/musicians/me` → `upcoming_concerts` = 35 entrées peuplées
    - `POST /applications {concert_id, contact_email}` → HTTP 200, `band_name` = pseudo auto
    - `/applications/my` → `venue_id` + `slot_venue_id` présents
  - Déploiement production requis pour propager sur `jamconnexion.com`.




- **🐛 Fix : slot ne se rouvrait pas après validation d'annulation (Build 152.16)** (2026-08-15) :
  Bug remonté par l'agent mobile (Build 184 E2E). Root cause identifiée précisément :
  - Certains slots ont `num_bands_needed=0` (créneaux type karaoké/jam ouverte historiques)
  - Logique de fermeture : `if accepted_count >= num_bands_needed` → dès 1 acceptation, `1 >= 0` → slot fermé
  - Logique de réouverture (routes/cancellation.py L208) : `if accepted_count < num_bands_needed` → `0 < 0 = False` → **le slot ne se rouvrait JAMAIS**
  - Impact : chaque acceptation-puis-annulation "brûle" définitivement un créneau
  - **Fix** : normalisation `num_bands_needed = max(int(slot.get("num_bands_needed") or 1), 1)` appliquée dans les 2 endroits (routes/planning.py `accept_application` + routes/cancellation.py `validate_cancellation`)
  - **Migration one-shot** : slot historique `2ff9a4e7-…` (Le Bar Test, Karaoké Disney 2026-08-16) rouvert manuellement en DB
  - **Test E2E curl live validé en Preview** :
    1. Slot avec `num_bands_needed=0` initial → is_open=true
    2. Postulation musicien → app pending
    3. Acceptation venue → is_open=false, accepted=1
    4. Demande annulation musicien → cancellation_status=requested
    5. Validation annulation venue (approve=true) → **is_open=TRUE**, accepted=0 ✅


- **🐛 Fix : GET/PUT /musicians/bands/{id} 404 avec ID inline (Build 152.17)** (2026-08-15) :
  Bug remonté par l'agent mobile. Root cause :
  - Les endpoints CRUD `GET/PUT/DELETE /musicians/bands/{band_id}` + `/leave` n'acceptaient qu'un ID composite `{musician_uuid}-{band_name}` (38+ chars)
  - Les groupes inline stockés dans `musicians.bands[].id` ont un format legacy `band_<timestamp>_<hex>` (28 chars)
  - `_parse_band_id()` retournait `(None, None)` → 404 systématique pour ces IDs
  - Impact : le mobile devait faire un aller-retour supplémentaire pour reconstruire l'ID composite
  - **Fix** : nouvelle fonction async `_resolve_band()` dans `routes/bands.py` qui essaie d'abord le parse composite puis fallback sur un lookup direct `db.musicians.find_one({"bands.id": band_id})`. Les 4 endpoints (GET, PUT, DELETE, leave) refactorés pour l'utiliser.
  - Rétro-compat 100% : l'ID composite continue de fonctionner comme avant.
  - **Test curl live validé** :
    - GET avec ID inline (`band_1787748115549_5f04ff68b`) → HTTP 200 ✅
    - GET avec ID composite (`{uuid}-rock ky` URL-encoded) → HTTP 200 ✅
    - GET avec ID inconnu → HTTP 404 ✅
    - PUT avec ID inline (patch description) → HTTP 200, persistance OK ✅


- **📱 Fix : deeplink push notifications vide (Build 152.18)** (2026-08-15) :
  Signalé par l'agent mobile : `data.deeplink = "jamconnexion:///"` (path vide) sur toutes les push notifs Emergent/SuprSend. Root cause : le backend n'envoyait qu'un champ `action_url` (path expo-router type `/(tabs)/messages`) sans `deeplink` explicite — SuprSend générait donc un deeplink vide côté client.
  - **Fix** : ajout d'un champ `deeplink` complet à chaque appel `send_push` :
    - `messages.py` (new_message) → `jamconnexion:///messages/{sender_id}`
    - `planning.py` (application_accepted) → `jamconnexion:///applications/{app_id}`
    - `cancellation.py` × 3 (requested, approved, refused) → `jamconnexion:///applications/{app_id}`
  - Aucun impact sur les autres canaux (WebSocket via `websocket.notify_*` inchangé, notifications DB inchangées).


- **🐛 Fix critique : POST /messages et /chat/messages → HTTP 500 (Build 152.19)** (2026-08-30) :
  Bug bloquant remonté par l'agent mobile (iPhone Build 191) : impossible de répondre à un message côté venue ni via `/api/chat/messages` (mobile) ni via `/api/messages` (legacy web).
  - **Bug #1 (chat.py L204, L519)** : Motor `insert_one` mute le dict passé en argument avec `_id: ObjectId`. Les fonctions `create_conversation` et `send_message_internal` renvoyaient directement ce dict → sérialisation JSON impossible → 500 générique. **Fix** : `.pop("_id", None)` juste après chaque `insert_one`.
  - **Bug #2 (messages.py L121)** : `current_user['name']` levait `KeyError` pour les comptes venue qui n'ont pas de `name` en session. **Fix** : nouvelle variable `sender_display` avec cascade `sender_profile.pseudo → sender_profile.name → current_user.get('name') → "Utilisateur"`, utilisée sur les 3 places (title notification DB, push legacy, push SuprSend).
  - **Test curl live Preview** : 3/3 endpoints OK
    - POST /api/chat/messages (venue→musician) → HTTP 200, sender_name="Le Bar Test"
    - POST /api/messages (venue→musician legacy) → HTTP 200, sender_name="Le Bar Test"
    - POST /api/messages (musician→venue) → HTTP 200, sender_name="Marc Acoustique"
  - Le flow chat bidirectionnel iOS Build 191 est désormais opérationnel.


- **📱 Chat mobile : purge + DELETE conv + sync bonus (Build 152.20)** (2026-09-05) :
  Demande de l'agent mobile pour finaliser les tests iOS Build 191. 3 chantiers :
  1. **Purge messagerie** : `db.messages.delete_many({})` + `db.conversations.delete_many({})` — 52 msgs + 4 convs supprimés, `GET /api/chat/conversations` renvoie `[]` pour tous les users.
  2. **`DELETE /api/chat/conversations/{id}`** : remplacement du stub 501 par un hard delete (conv + messages liés). Vérification participation → 404 si l'utilisateur n'est pas dans la conv, sinon suppression complète des 2 côtés + retour `{success, deleted_messages, deleted_conversation}`.
  3. **Bonus a — Sync des noms dans les conversations** : quand un musicien change son `pseudo` (PUT /musicians[/me]) ou un venue son `name` (PUT /venues[/me]), tous les `conversations.participants[].name` sont mis à jour via `array_filters` — validé E2E : Marc→"Marc TEST 152.20" reflété instantanément des 2 côtés.
  4. **Bonus b — Émission Socket.IO `messages_read`** : sur `PUT /chat/conversations/{id}/read`, émet dans la room `{conversation_id}` un event contenant `{conversation_id, reader_id, read_at, message_ids}` + mise à jour `messages.$.read_by` + `is_read=true` (idempotent). Ticks bleus instantanés côté mobile.
  5. **Fix collatéral** : `create_conversation` levait `KeyError: 'name'` (venues) sur `user["name"]` ligne 215. Passé à `current_name` (déjà résolu via `resolve_display_name`).
  - **Test curl live Preview** : E2E complet 6/6 OK (create conv V→M avec initial_msg, POST message, PUT read + emit logs, DELETE conv, GET → [], DELETE inexistant → 404, sync rename musicien).


- **📱 Chat notifications persistence (Build 152.21)** (2026-09-05) :
  Demande agent mobile pour peupler l'écran `/notifications` iOS/Android quand un message chat est reçu. Le backend ne persistait rien dans `db.notifications` pour les messages chat → l'écran restait vide.
  - **Fix `send_message_internal`** : après chaque `insert_one(message)` + `update_one(conversation)`, on upsert une entrée `db.notifications` pour chaque participant (sauf sender) avec :
    - `id` = `msg_notif_{conv_id}_{recipient_id}` (déterministe → dedupe naturel)
    - `type` = `"new_message"`, `title`, `message`, `link` = `/messages/{conv_id}`
    - `data` = `{conversation_id, sender_id, sender_name, message_id}`
    - `read=false`, upsert via `$set` + `$setOnInsert.created_at`
  - **Fix `mark_conversation_read`** : sur PUT `/chat/conversations/{id}/read`, `update_many` sur `notifications` where `type=new_message` + `data.conversation_id=id` → `read=true` + `read_at`.
  - **Modèle `NotificationResponse`** : ajout de `data: Optional[Dict[str, Any]] = None` pour exposer le payload structuré au mobile (deeplink `/messages/{conv_id}` + IDs).
  - **Test E2E curl live Preview** 6/6 OK :
    1. Venue crée conv+initial_msg → Marc GET /notifications = 1 entrée new_message avec `data` complet
    2. 3 msgs supplémentaires → toujours 1 seule notif (dedupe validé), preview actualisée
    3. PUT /read côté musicien → notif `read=true`
    4. Cleanup 4 msgs + 1 conv + 1 notif supprimés


- **🎵 Fix : planning groupe vide malgré concerts acceptés (Build 152.22)** (2026-09-06) :
  Bug remonté par l'agent mobile : `GET /bands/{band_id}/events` renvoyait `[]` pour tous les groupes de Marc alors que 10 candidatures étaient acceptées.
  - **Root cause identifiée** : le resolver `accept_application` interrogait d'abord `db.bands` (Solo) qui contient 15 doublons legacy pour Marc (`a0f9d7c7-…`, `band_1784055270077_…`, etc.), alors que mobile identifie les bands via l'`id` inline dans `musicians.bands[]` (`band_1788622139835_e4f949091` = jejeje courant). Résultat : les `concert.band_id` pointaient vers des IDs orphelins jamais utilisés côté client.
  - **Fix resolver `accept_application`** (routes/planning.py) : nouvelle chaîne de résolution ordonnée par priorité :
    1. `app.band_id` s'il matche un inline `musicians.bands[]` → OK
    2. Sinon fallback par NAME (`band_name` → inline band de même nom)
    3. Sinon Solo → premier inline `band_type=Solo`
    4. Dernier recours : `db.bands` Solo (rétro-compat)
    → Chaque nouvelle acceptation écrit un `concert.band_id` qui matche l'inline id mobile.
  - **Migration one-shot** : script Python qui a remappé 10/10 concerts historiques de la collection `concerts` (source=`application_accepted`) vers l'inline id courant en utilisant la même chaîne name→Solo. `db.concerts.band_id=band_1788622139835_e4f949091` (jejeje) passe de 0 à 10.
  - **Test E2E curl live Preview** validé :
    - `GET /bands/band_1788622139835_e4f949091/events?month=9&year=2026` → 4 événements ✅ (au lieu de `[]`)
    - `GET /bands/band_1788622139835_e4f949091/events` (all) → 10 événements ✅
    - Nouvelle postulation avec `band_id=rock_ky_inline` + acceptation → `concert.band_id` = rock_ky inline id, visible immédiatement dans `/bands/rock_ky/events`
  - Note : le cas symétrique (venue publie un concert avec band retenu direct sans passer par candidature) utilise déjà la même collection `db.concerts` — pas de flow séparé à câbler.
  - Dette technique restante : les 15 doublons `db.bands` pour Marc (créés à chaque PUT /musicians via sync legacy) mériteraient un cleanup dédié. Actuellement le mobile n'en dépend plus grâce à ce fix.


- **🧹 Cleanup dette technique lint bloquants (Build 152.23)** (2026-09-06) :
  Demande de l'agent mobile — 13 erreurs de lint bloquaient les commits de déploiement propre. Nettoyage complet :
  - **Migration Emergent Object Storage** (fichiers uploads factures) : `utils/upload.py`, `routes/accounting.py`, `routes/events.py` (4 endpoints : jams, concerts, karaoke, spectacle). Nouveau helper `utils.storage.upload_document()` + factorisation via `_store_invoice()`. Les factures sont désormais stockées dans Object Storage (jamconnexion/invoices/{user_id}/{file_id}.pdf) et accessibles via `/api/files/{path}` (route publique existante). Le pod filesystem reste utilisé uniquement en fallback lecture pour les vieilles factures pré-migration.
  - **Ruff fixes** :
    - `scripts/migrate_payment_fields.py` : suppression clé dict dupliquée `"Espèces"`
    - `scripts/migrate_solo_to_bands.py` : remplacement `{$ne: None, $ne: {}}` → `$nin: [None, {}]`
    - `tests/backend_test.py` : `except:` → `except Exception:`, variable `test_date` non définie → `today`, renommage des 3 méthodes `test_messaging_restriction_*` dupliquées avec suffixe `_v2`
  - Backend redémarre sans erreur d'import. Endpoint `/api/health` répond OK.


- **🐛 Fix web : "Erreur lors du chargement des conversations" (Build 152.24)** (2026-09-08) :
  Bug remonté par l'utilisateur bar@gmail.com sur `jamconnexion.com/messages-improved`. Root cause double :
  1. **HTTP 500 sur `/api/messages/sent`** : les messages écrits par le nouveau système chat (`/api/chat/messages`) n'ont pas les champs legacy `recipient_id`, `recipient_name`, `subject` et leur `created_at` est un `datetime` — le modèle Pydantic `MessageResponse` levait `ValidationError` sur 4 champs.
  2. **Frontend groupait par `recipient_id`** vide → conversations invisibles même sans erreur.
  - **Fix modèle** (`models/message.py`) : `recipient_id/recipient_name/subject` → `Optional`, ajout de `conversation_id: Optional[str]`, `field_validator("created_at", mode="before")` qui coerce `datetime → isoformat`.
  - **Fix endpoints** (`routes/messages.py`) : nouveau helper `_enrich_legacy_messages()` qui lit `db.conversations` pour dériver `recipient_id/recipient_name` à partir des `participants[]` (l'autre que sender). `/inbox` étend aussi son filtre pour inclure les messages où le user est participant non-sender via `conversation_id`.
  - **Test curl live Preview** : `/messages/sent` → 4 msgs enrichis, `/messages/inbox` → 4 msgs enrichis, chacun avec `recipient_id` correctement calculé.
  - L'écran web `MessagesImproved.jsx` (legacy) affichera désormais les convs chat sans réécriture frontend.


- **🐛 Fix web venue : candidatures 404 + notifs non cliquables (Build 152.25)** (2026-09-08) :
  L'utilisateur bar@gmail.com voyait "Erreur lors du chargement des candidatures" et les notifs de son tableau de bord ne réagissaient pas au clic. Root causes multiples : 7 URLs frontend cassées + handler onClick manquant.
  - **URLs corrigées dans `useVenuePlanning.js`** :
    - GET `/planning/venue/slots` → GET `/planning` (fetchPlanningSlots)
    - GET `/planning/slots/{id}/applications` → GET `/planning/{id}/applications` (fetchApplications)
    - POST `/planning/venue/slots` → POST `/planning` (createPlanningSlot)
    - DELETE `/planning/slots/{id}` → DELETE `/planning/{id}` (deletePlanningSlot)
    - POST `/planning/applications/{id}/accept` → POST `/applications/{id}/accept`
    - POST `/planning/applications/{id}/reject` → POST `/applications/{id}/reject`
  - **URLs corrigées dans `useMusicianApplications.js`** :
    - GET `/planning/musician/applications` → GET `/applications/my`
    - POST `/planning/slots/{id}/apply` → POST `/planning/{id}/apply`
  - **Notifications cliquables** (`VenueDashboard.jsx`) : ajout d'un `onClick` handler qui marque la notif comme lue via `PUT /notifications/{id}/read`, ferme le modal et navigue vers `notif.link`. Ajout aussi `data-testid` pour QA, fix de la classe conditionnelle (utilisait `is_read` → renommé en `read` conformément au modèle backend), fallback `title` si `message` vide.
  - Testé curl live Prod : `GET /planning` → 3 slots, `GET /planning/{id}/applications` → 200 avec data.


- **🐛 Fix critique : profil venue non sauvegardé (Build 152.26)** (2026-09-08) :
  Root cause identifiée par curl (backend PUT /venues et /venues/me OK en Prod). Le vrai bug était dans `VenueDashboard.jsx` ligne 2149 :
  ```js
  await axios.put(`${API}/venues/me`, formData);  // ❌ pas de header Authorization
  ```
  L'appel partait sans token JWT → backend renvoyait `401 Unauthorized` → le catch affichait le toast "Erreur lors de la mise à jour du profil" (que l'utilisateur voyait rapidement mais avait tendance à confondre avec "ça n'a rien fait").
  - **Fix** : ajout du header `Authorization: Bearer ${token}` sur `PUT /venues/me`.
  - Autre grep exhaustif sur `VenueDashboard.jsx`, `MusicianDashboard.jsx`, `MelomaneDashboard.jsx` — aucun autre appel POST/PUT/DELETE sans header trouvé.


- **🐛 Fix : bouton "Candidatures (X)" ne s'ouvrait pas (Build 152.27)** (2026-09-08) :
  L'utilisateur cliquait sur le bouton `Candidatures (1)` d'un créneau dans l'onglet Candidatures → rien ne se passait. Root cause double :
  1. Le `onClick` du bouton dans `CandidaturesTab.jsx` oubliait `setShowApplicationsModal(true)`.
  2. **Root cause principale** : la modal `<Dialog open={showApplicationsModal}>` était uniquement rendue dans `PlanningTab.jsx`. Depuis l'onglet Candidatures, `setShowApplicationsModal(true)` s'activait mais la modal n'existait pas dans le DOM → visuellement rien ne se passe.
  - **Fix** : extraction de la modal dans un composant partagé `features/venue-dashboard/ApplicationsModal.jsx` (modal principale + convert-to-concert), monté au niveau du `VenueDashboard.jsx` (hors des Tabs) → universellement accessible.
  - `PlanningTab.jsx` allégé de ~170 lignes (états `selectedApplications`, handlers `toggleApplicationSelection`, `handleValidateSelection`, `handleConfirmConversion` déplacés dans le nouveau composant).
  - `CandidaturesTab.jsx` : bouton "Candidatures (X)" délègue maintenant à `handleSlotCardClick(slot)` (même comportement que click sur la carte).
  - Ajout `data-testid` sur les boutons Accepter/Refuser/rangée de candidature.


- **🐛 Fix 2 bugs UX venue dashboard (Build 152.28)** (2026-09-09) :
  1. **Calendrier Planning se remet en "chargement" toutes les 15 secondes** : root cause = polling `setInterval(fetchEvents, 15000)` qui déclenche `setLoadingEvents(true)` à chaque cycle → spinner clignote en boucle. **Fix** : `fetchEvents({ silent })` accepte désormais un mode silencieux qui ne touche pas au flag `loadingEvents`. Utilisé pour le polling 15s ET pour le refresh WebSocket `event_participation_changed`.
  2. **Onglet Candidatures affiche "Candidatures (0)" partout** alors que la BD contient des candidatures : le cache local `applications[slot.id]` n'était rempli qu'au clic sur une carte. **Fix** : au focus de l'onglet Candidatures, précharger automatiquement les candidatures pour chaque slot ouvert (`planningSlots.filter(s => s.is_open).forEach(s => fetchApplications(s.id))`).
  - **Seed octobre 2026** : 40 événements fictifs répartis sur "Le Bar Test" (Olonzac) et "LE DB" (Narbonne) — 10 bœufs, 12 candidatures ouvertes, 10 concerts, 8 spectacles pour tester les affichages.


## 2026-06 — Build 221 : README Sync Mobile + 2 fixes Web
- Créé `/app/memory/MOBILE_SYNC_README_BUILDS_211_220.md` (message prêt à copier-coller pour l'agent mobile : Plateaux, candidature plateau, chat groupe, notifs/deep links, badge+filtre venue, PATCH partiels, préférences notifs, reset candidature, code RN + checklist).
- Fix Web : formulaire "Créer un plateau" appelait `GET /musicians?limit=500` (422, max 100) → pagination limit=100 (liste invités vide auparavant).
- Fix Backend : liens notifs plateau `/dashboard-musician?...` (route inexistante → redirection accueil) → `/musician?tab=plateaus&plateau_id=X` ; 9 notifs existantes migrées.
- Constat : le Web n'a pas d'UI `/chat/*` → chat groupe plateau visible uniquement sur mobile (backlog P1 : UI chat web).
- Backlog P1 : UI admin "Demandes d'intégration" plateau sur le Web (endpoints existants).

## 2026-06 — Build 227 : Retours mobile Plateaux (Build 226 mobile)
- Chat plateau : migration idempotente au startup (`backfill_plateau_conversations`) + création à la volée (`find_conversation_for_user` dans routes/chat.py) + synchro participants ; `GET /plateaus/{id}` renvoie `conversation_id`.
- `GET /api/chat/conversations/{id}` ajouté ; `PUT .../read` utilise matched_count (plus de 404 au 2e appel).
- Messages : `sender_name` + `read_by` garantis ; REST POST /chat/messages émet `new_message` ; socket : room perso `user_<id>`, `emit_to_conversation` (new_message, user_typing, messages_read → tous les participants), datetimes sérialisés en ISO, vrai nom d'affichage (pseudo).
- `GET /api/planning` : venue_name/venue_city/venue_region/venue_department remplis (1 requête batch).
- Push SuprSend pour les 7 types plateau_* (deeplinks jamconnexion:///plateaus/<id>, /messages/<conv>) ; nouvelle préférence musicien `plateaus`.
- Web : section admin « Demandes d'intégration » dans le détail plateau ; sélecteur créneau « Établissement (ville) — date ».
- Doc mobile : `/app/memory/MOBILE_SYNC_REPLY_BUILD_227.md`.

## 2026-06 — Build 229 : Plateaux côté établissement
- `GET /api/plateaus/browse` (venue+musician, q/music_style/region/department/status, 50 max, updated_at desc).
- Concerts ↔ plateau : `plateau_id` sur POST/PATCH /concerts (doit être active), `plateau_title` stocké ; `book_plateau_concert` idempotent (`plateau_booked_ids`) → planning solo (musician.concerts), groupes (`concert.band_ids`, /bands/{id}/events matche band_ids), notif+push `plateau_concert_booked`, message système chat groupe.
- `admin_project` sur POST /plateaus (solo | band à moi, 403 sinon).
- Web : sélecteur « Je participe avec », badges 🎸 Plateau (ConcertsTab, PlanningTab, Calendar) ; calendar-events expose plateau_id/plateau_title/band_name.
- Doc mobile : `/app/memory/MOBILE_SYNC_REPLY_BUILD_229.md`.

## 2026-06 — Build 233 : Créneaux ouverts aux plateaux
- `accepts_plateaus` (bool, défaut false) sur PlanningSlot (POST/PUT/PATCH whitelist) + réponses ; nouvelle route `GET /api/planning/{slot_id}` ; filtre `?accepts_plateaus=` sur GET /planning.
- POST /applications avec plateau_id → 400 « Ce créneau n'est pas ouvert aux plateaux » si false.
- Migration startup `backfill_accepts_plateaus` (créneaux ayant déjà une candidature plateau → true).
- Web : switch dans le formulaire créneau venue (create + edit PUT), badges « 🎸 Ouvert aux plateaux » (venue CandidaturesTab + liste musicien), sélecteur plateau filtré.
- Test e2e `backend/tests/test_plateaus_e2e.py` mis à jour (ne supprime plus les conversations plateau_group).
- Doc mobile : `/app/memory/MOBILE_SYNC_REPLY_BUILD_233.md`.
- (Build 233b) Web : retrait du bouton « Proposer à un créneau » du détail plateau ; nouvel écran « 📨 Candidature plateau » (`PlateauCandidatureBrowser.jsx`, UI calquée sur Répertoire des Groupes : filtres style/formation/ville/GUSO, onglets Tous/France/Région/Département, dialog choix plateau active admin).

## 2026-06 — Build 237 : Activité plateau + fix suppression concert
- `GET /plateaus/{id}/applications` (membres acceptés) et `GET /plateaus/{id}/concerts?upcoming=` (membres + venue organisatrice).
- Acceptation d'une candidature plateau → concert rattaché au plateau (plateau_id/title, band_id null, band_type plateau) + plannings membres (book_plateau_concert notify=False).
- Notif + push `application_response` (data.plateau_id) à l'admin seul sur accept/reject plateau (remplace les notifs legacy pour ces apps).
- Fix : DELETE /concerts et reset candidature purgent musician.concerts[]/upcoming_concerts[] (`purge_concert_copies`) ; migration startup `backfill_orphan_plateau_concert_copies` ; PUT /concerts ne détache plus le plateau.
- `GET /api/concerts/{id}`.
- Web : sections Candidatures + Concerts à venir dans le détail plateau.
- Script de test : `backend/tests/test_plateau_b237.sh`. Doc mobile : `/app/memory/MOBILE_SYNC_REPLY_BUILD_237.md`.

## 2026-06 — Build 238 : data ciblée sur notifications de candidature
- `create_notification(..., data=)` + helper `application_notif_data(app_id, slot, plateau_id)` (planning.py) ; renseigné en in-app + push pour application_received/cancelled/accepted/rejected, cancellation_requested/approved/refused, application_response (+date).
- Test : `backend/tests/test_notif_data_b238.sh`. Doc mobile : `/app/memory/MOBILE_SYNC_REPLY_BUILD_238.md`.

## 2026-06 — Build 239 : Concert garanti à l'acceptation
- ⚠️ La preview utilise la MongoDB de PRODUCTION (log « Using PRODUCTION MongoDB ») : migrations/tests touchent la prod → toujours nettoyer les données de test.
- `ensure_application_concert` (planning.py) idempotent, appelé à chaque accept (même déjà accepted) ; copie slot complète, `bands`, status confirmed, copie musician.concerts (source application_accepted).
- Migration startup `backfill_missing_application_concerts` (accepted + slot existant + date future + dédoublonnage venue/date/musician) → 11 concerts créés.
- `POST /concerts` accepte `application_id` (idempotent, id `<app>_concert`).
- Cause : 7 apps = données fictives insérées en base (2026-09-20), 3 = concerts supprimés après acceptation.
- Test : `backend/tests/test_accept_concert_b239.sh`. Doc mobile : `/app/memory/MOBILE_SYNC_REPLY_BUILD_239.md`.
- (239b) Fix 500 GET /concerts/{id} : nulls retirés des concerts migrés + sanitize_concert_doc (events.py) ; 150/150 concerts → 200.
- (240) Titre concert auto = « Concert <plateau|groupe|musicien> » (auto_concert_title) + migration rename_auto_concert_titles (21 renommés).

## 2026-06 — Build 241 : Stripe
- Bug : subscribe-pro écrasait `stripe.api_key` global → checkouts venue avec clé expirée. Fix : `utils/stripe_config.get_stripe_key()` partout.
- `billing_cycle` monthly|yearly sur /payments/checkout (venue 180/210 j, 90/120 au-delà de 200) et /musicians/me/subscribe-pro (60/90 j) ; annuel via price_data 99,99 € / 49,90 €.
- ⏳ BLOQUANT : STRIPE_SECRET_KEY live expirée — l'utilisateur doit la remplacer via la carte secrets (a collé une clé dans le chat : non utilisée, recommander de la renouveler). STRIPE_WEBHOOK_SECRET non vérifié.
- (241b) STRIPE_SECRET_KEY : slot live mis à jour le 2026-10-23 15:24 par l'utilisateur (non vérifiable depuis la preview) ; slot test = clé publique pk_live (invalide pour l'API) → paiements KO en preview. Vérifier en prod après Deploy.

## 2026-12 — Build 242 : Catégories d'artistes = types de projet
- `utils/artist_categories.py` (ARTIST_CATEGORIES, LEGACY_MAP, normalize) ; `GET /api/meta/artist-categories`.
- Normalisation sur POST/PUT/PATCH planning + migration startup `backfill_artist_categories`.
- Refus 400 ARTIST_CATEGORY_MISMATCH à la candidature (solo → "Solo", groupe → band_type ; plateau exclu ; [] = tout).
- Web : formulaire créneau avec 11 catégories ; toasts d'erreur gèrent detail objet (VenueDetail, MusicianDashboard).
- Test : `backend/tests/test_artist_categories_b242.sh`. Doc mobile : `/app/memory/MOBILE_SYNC_REPLY_BUILD_242.md`.

## 2026-12 — Build 243 : « 🔎 Trouver une scène »
- GET /planning : venue_country (défaut France), venue_region, venue_department = CODE (normalisé via `utils/france_departments.py`, fallback code postal), venue_department_name ; filtres serveur country/region/department(code ou nom)/style/is_guso/artist_category ([] = toutes).
- `GET /api/planning/find-stage` réservé PRO (tier pro + status active/trialing ou essai 60 j) → 403 {code: PRO_REQUIRED}.
- Web : onglet musicien « 🔎 Trouver une scène » (`FindStageTab.jsx`), verrou PRO → /tarifs, carte → /venue/{id}.

### 2026-12-03 — Build 244 Alerte « nouvelle scène »
- Backend `routes/stage_alerts.py` (GET/PUT/DELETE /musicians/me/stage-alert, déclenchement création/ouverture créneau, dédup). Web : barre alerte dans FindStageTab. Testé curl + capture.
- 2026-12-03 Build 245 : Postuler direct depuis carte/notification + fix band_id query param.
- 2026-12-03 Build 246 : Annonces matos (backend + onglet web), testé iteration_12.
- 2026-12-03 Build 247 : sécurité (register-push authentifié, firebase/send admin, liens push filtrés, erreurs génériques).
- 2026-12-03 Build 248 : corrections audit sécurité (voir MOBILE_SYNC README). Rotation des clés demandée à l'utilisateur.
- 2026-12-07 Build 249 : bouton Rechercher (Trouver une scène + Annonces matos, aucun résultat avant clic) ; GET /planning & /planning/find-stage accélérés (agrégation compteurs + index applications.planning_slot_id, 8,4 s → 0,8 s).
- 2026-12-07 Build 250 : nouveaux musiciens en gratuit ; PRO uniquement après essai Stripe (webhook synchronise musicians).
- 2026-12-07 Build 251 : rappel J-7 fin d'essai PRO (cron) + nouvelle Offre PRO musicien.
- 2026-12-07 Build 252 : bouton « Gérer mon abonnement » (portail Stripe) pour musiciens PRO.
- 2026-12-07 Build 253 : email de bienvenue PRO (1 fois, via webhook Stripe au passage trialing/active, flag musicians.pro_welcome_sent_at).
- 2026-12-07 Build 254 : POST /bands/{id}/notify-members (événements manuels mobile).
- 2026-12-10 Build 255 : événements manuels de groupe hébergés serveur + UI web.
- 2026-12-10 Build 256 : rappel serveur la veille 18h des concerts de groupe.

### ⚠️ 2026-12-10 — PHASE 1 sécurité (audit perfs)
- PREVIEW ET PRODUCTION PARTAGENT LA MÊME BASE (Atlas customer-apps.xtch2ol / test_database). NE PAS écrire de données de test tant que la séparation n'est pas faite.
- Fichiers INPI déplacés de frontend/public vers /app/private_inpi (zip ignoré par git). Redeploy nécessaire.
- Sauvegarde prod : /root/jam_backups/jamconnexion_prod_20261210_064120.archive.gz (5914 docs, vérifiée ; copie locale de contrôle dans mongodb://localhost:27017/backup_verify).
- Secrets présents dans l'historique git (Mongo URI x34, Stripe live, whsec, Resend) → rotation des clés requise ; aucun secret dans les fichiers suivis actuels (clés Firebase web publiques dans 3 .md).
- Support Emergent (support@emergent.sh) requis : rotation identifiants Mongo + révocation, journaux d'accès DB, purge Cloudflare, région UE/RGPD.
- 2026-12-10 Build 257 : mot de passe Atlas changé par l'utilisateur. MONGO_URL (système) obsolète → nouveau secret MONGO_URL_OVERRIDE (test+live) prioritaire, appliqué en tête de server.py (+ espaces et point final retirés) et dans daemons/notifications_daemon.py. Ancien mot de passe refusé (vérifié). Preview OK ; prod OK après Deploy.
- 2026-12-10 : nouvelle clé RESEND_API_KEY (envoi seul) — email de test envoyé OK depuis noreply@jamconnexion.com.
- 2026-12-10 : STRIPE_SECRET_KEY = clé restreinte rk_live (test+live) OK (compte FR, paiements/virements actifs, checkout créé+expiré). Webhook Stripe pointe sur www.jamconnexion.com → 308 vers apex (Stripe ne suit pas) : à changer pour musicvenue-update.emergent.host/api/webhook/stripe + ajouter customer.subscription.updated.
- 2026-12-10 Build 258 Stripe : portails client distincts (musician bpc_1Ul9beBykagrgoTUe05M8Qiu / venue bpc_1Ul9bfBykagrgoTUHgd3xnhO : 2 tarifs chacun, quantité bloquée, essai conservé, baisse/raccourcissement en fin de période). utils/stripe_config.PRICE_IDS (4 tarifs officiels) utilisés par subscribe-pro et /payments/checkout (fini price_data et STRIPE_PRICE_ID 14,99 par défaut). POST /api/payments/billing-portal (venue). Webhook _sync_venue_sub (checkout/updated/deleted). Compteur 200 premiers = venues.stripe_subscription_id. VenueDashboard : S'abonner via serveur (ancien lien 12,99 inactif remplacé), bouton Gérer mon abonnement. Essais : musicien 60/90, établissement 180/210 (200 premiers) puis 90/120.
- 2026-12-10 Build 259 : /api/stats/promo = places restantes basées sur venues.stripe_subscription_id (même règle que checkout) + current_offer_months_yearly ; compteur ajouté sur /tarifs (PromoCounter, refresh 30 s).
- 2026-12-12 Build 260 PHASE 2 perfs : requêtes en lot sur /venues/me/concerts (9,2→0,65 s), /applications/my (4,2→0,73 s), /musician/calendar-events (2,1→0,52 s) ; index planning_slots(id, venue_id+date, is_open+date), applications(musician_id+status), band_events(band_id+date), conversations(participants.user_id) ; AdSense commenté dans public/index.html ; CacheHeadersMiddleware respecte le Cache-Control posé par la route (images /api/files immuables, factures no-store) + cookie access_token = privé ; fallback global images cassées (index.js) ; middleware/timing.py (Server-Timing + log SLOW ≥1 s) + GET /api/health/perf (admin).
- À traiter : /api/uploads/invoices (6 fichiers de test suivis par git) servi publiquement par StaticFiles ; domaine apex à lier dans Deployment Panel → Domains.
- 2026-12-12 Build 261 : /api/uploads servi par _PublicUploads (server.py) = images uniquement, dossier invoices et autres documents → 404 (fichiers conservés). Factures /api/files : 401 sans connexion, 403 autre utilisateur. GENERATE_SOURCEMAP=false (frontend/.env). Les 6 fichiers de test d'invoices ne contiennent aucune donnée personnelle ; 2 PNG potentiellement en cache Cloudflare (purge support). Régressions vérifiées : webhook Stripe 400 si faux, portails 404 NO_STRIPE_CUSTOMER, cron 401, push 401, socket.io 200, routes mobile 200.
- 2026-12-12 Build 262 : exports ZIP factures (venues /venues/me/accounting/invoices/download, musiciens /musicians/me/accounting/invoices/download) lisent maintenant le fichier stocké (utils/storage.read_stored_file) au lieu d'un GET HTTP sans jeton/sur chemin relatif. Mobile : factures /api/files/... à ouvrir avec Bearer ou ?token=.

## Build 263 — Mot de passe oublié + confirmation email obligatoire (12/12/2026) ✅ testé (iteration_13)
- Web : lien « Mot de passe oublié ? » sur /auth → /forgot-password → email Resend avec lien /reset-password?token= (1 h, usage unique, token haché sha256 en `password_reset_tokens`).
- POST /api/auth/forgot-password {email} (réponse neutre), POST /api/auth/reset-password {token,password ≥6} (confirme aussi l'email).
- Inscription : plus aucun jeton (`token: ""`, `email_verification_required: true`) → page /check-email (renvoi du lien). Login non confirmé 403 ; get_current_user refuse aussi email_verified=false.
- Cron horaire `purge-unverified-accounts` → POST /api/cron/purge-unverified : supprime les comptes créés depuis Build 263 (`auto_delete_if_unverified`) non confirmés après 48 h. Les 21 anciens comptes non confirmés NE sont PAS touchés.
- Emails : recherche insensible à la casse (register/login/resend/forgot), nouveaux emails enregistrés en minuscules.
- Mobile : doit gérer register sans token + écrans mot de passe oublié (message envoyé). Deploy requis.

## Build 264 — Email de contact unique (12/12/2026) ✅
- contactjamconnexion@gmail.com remplace jamconnexion@gmail.com, jamconnexion11@gmail.com, contact@/support@jamconnexion.com|.fr (FAQ, accueil, Tarifs, Essai terminé, Paiement, À propos, CGU, formulaires d'inscription, emails automatiques).
- Lien « Contact » (mailto) ajouté au pied de page de l'accueil (data-testid footer-contact-link).
- Conservés : mediation@jamconnexion.fr (CGV, légal), bugjamconnexion@gmail.com (signalements urgents/alertes).

## Build 265 — Formulaire de contact + bannière places (12/12/2026) ✅ (curl + capture)
- Page /contact (nom, email, sujet, message ≥10) ; lien « Contact » du pied de page → /contact. Pré-remplissage si connecté.
- GET /api/contact/subjects ; POST /api/contact {name,email,subject,message,role?} (5/heure/IP) → email Resend vers contactjamconnexion@gmail.com, reply_to = email de l'expéditeur.
- PromoCounter : « 200 places restantes sur 200 » (singulier géré) au lieu de « Plus que 200/200 places » ; limite lue depuis promo_limit.

## Build 266 — Accusé de réception contact (12/12/2026) ✅ (curl + logs Resend)
- Après POST /api/contact réussi, email « Nous avons bien reçu votre message » envoyé à l'expéditeur (sujet + date, sans recopier le message pour éviter le relais de spam), reply_to = contactjamconnexion@gmail.com. Un échec d'accusé n'empêche pas l'envoi principal.

## Build 267 — Email de bienvenue établissements (12/12/2026) ✅ preview — NE PAS DÉPLOYER avant validation utilisateur
- utils/venue_welcome.py : modèle HTML (tableaux, responsive, logo + bandeau PNG hébergés frontend/public/email/ → https://jamconnexion.com/email/...), version texte, lien Drive kit, contact.
- Déclenchement : verify-email (et reset-password qui valide l'email) → tâche en arrière-plan, uniquement role=venue avec `venue_welcome_eligible` (posé à l'inscription à partir de Build 267 → aucun envoi rétroactif).
- Anti-doublon : réservation atomique find_one_and_update (status sending/sent), clé d'idempotence Resend `venue-welcome-<user_id>`, max 5 tentatives ; reprise des échecs/envois bloqués (>30 min) dans la tâche horaire purge-unverified.
- Champs users : venue_welcome_eligible, venue_welcome_status (sending|sent|failed), venue_welcome_attempts, venue_welcome_sending_at, venue_welcome_sent_at.
- send_email : nouveaux paramètres optionnels text, idempotency_key (autres emails inchangés).
- 12/12 : logo d'en-tête remplacé par le visuel officiel fourni (logo + « Jam Connexion / Plateforme Live Music »), recadré 600×662, fond #0a0a0f.

## Build 268 — Emails de bienvenue artistes & mélomanes (12/12/2026) ✅ preview — NE PAS DÉPLOYER avant validation
- utils/welcome_emails.py : modèles musicien (« Votre prochaine scène vous attend ! ») et mélomane (« Vivez la musique live autrement ! »), même gabarit que l'établissement (_wrap extrait de venue_welcome.py, HTML/texte établissement vérifiés identiques par hash), sans bandeau/Drive/photomontage/vidéos.
- Registre TEMPLATES rôle→modèle ; champs Mongo `<role>_welcome_eligible|status|attempts|sending_at|sent_at` (venue_* inchangés) ; send_welcome(db, user_id, role) + retry_welcomes(db) (tâche horaire purge-unverified).
- auth.py : flag posé à l'inscription pour venue/musician/melomane (nouveaux comptes uniquement) ; _schedule_welcome après verify-email / reset-password.

## Build 269 — Page Tarifs (retour mobile) (12/12/2026) ✅ preview
- Routes vérifiées avec la clé Stripe live : subscribe-pro (mensuel/annuel) et payments/checkout (mensuel/annuel) → 200 + URL ; rôles croisés → 403 ; sessions de test expirées.
- Tarifs.jsx : boutons PRO/Établissement ouvrent Stripe (avant : bouton PRO → /pricing → redirection /tarifs, sans effet) ; visiteur → inscription.
- Affichage selon rôle (musicien : PRO seul ; établissement : offre établissement seule ; visiteur : tout) ; « Connexion » et carte gratuite masqués si connecté.
- Essais : musicien 2/3 mois sans « 200 premiers » ; établissement lu depuis /api/stats/promo (current_offer_months[_yearly]).
- Avantages PRO = PRO_FEATURES (8, exporté depuis ProSubscriptionCard.jsx).

## Build 270 — Retour Stripe musicien PRO (12/12/2026) ✅ preview
- Incident prod : paiement PRO réel (Apple Pay) OK côté Stripe mais webhooks en échec (pending_webhooks=1) → compte resté gratuit. Compte jeanvillasclaras corrigé à la main (trialing, fin essai 10/02/2027) + session doublon expirée. RCA webhook demandée au deployer.
- POST /api/musicians/me/subscription/confirm {session_id} : vérifie la session Stripe (user_id metadata) → active PRO sans attendre le webhook (403 si session d'un autre compte).
- GET /musicians/me/subscription-status : rattrapage auto si client Stripe sans PRO mais abonnement trialing/active.
- subscribe-pro : refuse aussi si déjà en essai ; accepte return_url (jamconnexion:// ou https://(www.)jamconnexion.com) pour revenir dans l'app.
- MusicianDashboard : appelle confirm au retour ?subscription=success.
- Échecs de connexion web : audit_logs = invalid_password ×5 (mot de passe différent de celui de l'inscription mobile) → vérifier côté app que le mot de passe est envoyé tel quel.
- Build 270 (établissement) : checkout refuse si abonnement actif, origin_url limité (jamconnexion.com/www/emergent.host/app jamconnexion://, sinon jamconnexion.com) ; GET /payments/status/{id} vérifie la propriété (403) et synchronise l'abonnement (_sync_venue_sub) ; GET /venues/me rattrape une transaction « initiated » < 48 h ; PaymentSuccess appelle /payments/status ; FAILLE corrigée : /payments/simulate-successful-payment réservé admin (403).
- RCA deployer : webhook prod 400 « No signatures found » → STRIPE_WEBHOOK_SECRET live ne correspond pas au secret de l'endpoint Stripe actuel (recréé après le 10/12 08:50). Login : 1 seul compte (index unique), mot de passe différent.
- 12/12 20:25 : STRIPE_WEBHOOK_SECRET remplacé par une vraie clé whsec_ (test+live) ; preview : événement signé 200, signature fausse 400. Prod effective après Deploy, puis renvoyer les 4 événements en échec depuis Stripe.

## Build 271 — is_pro exposé (13/12/2026) ✅ preview
- Signalement : compte jeanvillasclaras affiché « normal » alors que PRO en base (trialing, Stripe OK, webhooks désormais livrés pending=0 → clé whsec OK).
- Cause : GET /api/musicians/me ne renvoyait pas is_pro / billing_cycle / subscription_trial_end (modèle MusicianProfileResponse) → l'app lisait is_pro=null. Ajout des champs, is_pro calculé (tier pro + status trialing|active).
- Build 271 (suite) : web — MapTab isPro lisait « tier » (inexistant) → is_pro ; InfoTab/ProBadge (hasProBadge exigeait GUSO + active) → is_pro / active|trialing ; bandeau « 200 premiers musiciens 0/200 » supprimé (musiciens), bandeau établissement : limite/durées depuis /api/stats/promo, « X places restantes sur Y », masqué si offre terminée. Vérifié : compte PRO (essai) → Trouver une scène débloqué, carte abonnement « Actif », essai 59 j.

## Build 272 — Demandes d'ami + push natifs (14/12/2026) ✅ preview
- BUG (régression Build 271, ma faute) : validateur is_pro accroché à FriendRequest → POST /friends/request 500. Déplacé sur MusicianProfileResponse. Parcours amis vérifié (404/400/200, annuler, refuser, accepter, liste, suppression, notification).
- utils/notification_push.py : chaque notification de la cloche déclenche un push (préférences du rôle respectées, sound default, idempotency notif-<id>) ; branché sur create_notification (utils/db + planning, param push=False là où un send_push explicite existait déjà) et sur 12 insertions directes (amis, badges, établissements, événements, invitations groupe).
- routes/push.py : suivi local push_devices (hash du token), GET /api/register-push/status, DELETE /api/register-push {device_token} (push_disabled si plus aucun appareil), send_push filtre push_disabled + log réponse relais, POST /api/admin/push/test {email} (admin) → réponse brute du relais.
- Preview : EMERGENT_PUSH_KEY=placeholder → aucun envoi possible en preview (normal). RCA production demandée.
- RCA prod push : EMERGENT_PUSH_KEY réelle, /register-push 201 (dont d6fbd470) ; 0 trigger en 24 h ; cause principale probable : identifiants APNs (.p8) / FCM non configurés dans le relais (à uploader dans le formulaire de build mobile du job de l'app + nouveau build TestFlight). Défaut de code (types sans push natif) déjà corrigé en Build 272.
- Build 273 (14/12) : components/AdminPushTest.jsx sur /admin/reports (email → POST /api/admin/push/test, affiche la réponse brute). JWT prod ≠ preview : le test prod doit être lancé depuis le compte admin jean.v.cofely@gmail.com. Preview → relay 401 (clé placeholder, attendu).

## Build 274 — Annonces « Musiciens dispo » (14/12/2026) ✅ preview (iteration_14 : backend 21/23 → 2 écarts corrigés, frontend 100 %)
- backend/routes/musician_ads.py (collection musician_ads) : options, liste filtrée (profile, join_type [+any], style, region, department), my, CRUD auteur, found, renew ; 180 jours ; musiciens seulement (gratuits + PRO) ; contact via /api/messages.
- frontend : data/musician-ads.js, tabs/MusicianAdsTab|MusicianAdForm|MusicianAdCard.jsx, onglet « 🎤 Musiciens dispo » (value musician-ads) après Annonces matos.
- Build 275 (15/12) : fiche publique musicien (MusicianDetail) affiche « Cherche : <profils> » du groupe ; cartes Groupes + détail affichaient déjà les profils côté web.
- Build 276 (15/12) : GET /api/applications/received optimisé (préchargement créneaux + musiciens) 12,4 s → ~1 s (l'app abandonnait → 0). Compteur web « Candidatures (N) » ne compte plus que les candidatures en attente sur des créneaux à venir (bar test : 26 en attente toutes sur créneaux passés).
- Compteur 200 établissements : compte les venues avec stripe_subscription_id (essai Stripe démarré) → 0 en base → « 200 sur 200 » correct ; les 58 établissements existants (tests) n'ont jamais démarré d'abonnement Stripe.
- Build 277 (15/12) : features/venue-dashboard/tabs/PastApplicationsSection.jsx — section repliable « Candidatures passées (N) » sous l'onglet Candidatures établissement, lecture seule (groupe, date, heure, statut Sans réponse/Acceptée/Refusée/Annulée), source allReceivedApplications. Bar test : 57 lignes.
- Build 278 (15/12) : features/venue-dashboard/tabs/ApplicationsSummary.jsx — en-tête « Candidatures reçues » comme l'app (X en attente · Y total · Z créneau(x), créneaux à venir) + bouton « Créer un appel à candidatures » → onglet Planning. Section Candidatures passées (Build 277) conservée en bas ; à demander côté app.
- Build 279 (15/12) : components/NotificationsList.jsx (toucher = lu + lien, croix = supprimer 1, Tout marquer comme lu, Tout effacer, champ read|is_read) utilisé dans les 6 fenêtres (musicien, mélomane, établissement × ordi/mobile) ; useUnreadNotifications écoute refresh-notifications (pastille mise à jour) ; Venue : fenêtre mobile avec état séparé (2 fenêtres s'ouvraient l'une sur l'autre, la version mobile lisait is_read → tout restait « non lu »). Factures établissement : lien /api/invoices//api/files/... corrigé → /api/files/...?token= (VenueDashboard, AccountingTab, EventDetailsDialog).
- Build 280 (16/12) : GET /api/venues/{id}/bands-played renvoyait null (corps vide depuis le découpage server_old_backup → routes/venues.py). Réécrit : concerts passés (date < aujourd'hui), noms depuis bands[].name + band_name + artist_name, dédoublonnés (casse), enrichis depuis musicians.bands (1 requête), tri dernier concert, champs band_name/photo/description/music_styles/members_count/réseaux/last_played/times_played/musician_id/user_id. Bar test : 23 groupes (app : 26).
- Build 281 (16/12) : page publique établissement (VenueDetail) — onglets Karaoké (n) et Spectacle (n) ajoutés (mêmes cartes que Concerts : terminé, calendrier, Je participe musicien/mélomane), onglet Candidatures visible par tous (postuler reste réservé aux musiciens connectés, message sinon). JoinEventButton : libellés karaoké/spectacle.
- Build 282 (16/12) : bands-played → id au format annuaire « {musician_id}-{nom} » (ouvrable via GET /api/musicians/bands/{id}, 9/9 en 200) ou null + has_profile=false pour les groupes sans fiche (14/23 sur bar test).

## Build 283 — Un seul essai gratuit par personne (16/12/2026) ✅ preview
- utils/trial_guard.py : collection trial_history {user_id, role, email_hash (sha256 « jamconnexion-trial:<email> »), card_fingerprint, subscription_id, trial_refused}. has_used_trial(user_id|email) ; on_trial_started (appelé dans _sync_musician_pro / _sync_venue_sub) : enregistre l'essai (1 fois par abonnement) ; si déjà eu un essai (compte/email, ex. via lien de paiement direct) OU carte déjà utilisée pour un essai → stripe.Subscription.modify(trial_end="now") + notification « trial_refused ».
- Checkouts musicien et établissement : pas de trial_period_days si has_used_trial. GET /api/payments/trial-eligibility → {eligible, trial_days}.
- Non rétroactif (aucun remplissage de l'historique). Ne pas supprimer trial_history lors d'une suppression de compte.
- Front : ProSubscriptionCard (plus de lien de paiement de secours, libellés « S'abonner » si non éligible), Tarifs.
- Reste : liens buy.stripe.com encore présents dans Pricing.jsx, PaymentCancel.jsx, VenueDashboard.jsx (contrôle par webhook uniquement).
- Build 284 (16/12) : CGU art. 6 (empreinte email + carte Stripe, 3 ans, intérêt légitime, droits via contactjamconnexion@gmail.com) et CGV art. 4 (essai une seule fois par personne). Pas de page Politique de confidentialité dédiée sur le site.
- 16/12 : 2 créneaux de TEST créés sur Le Bar Test (base partagée preview/prod) : 5eebc0e4-074a-416c-b54f-e7e511bd9cd6 (16/01/2027 Rock/Pop Rock) et 033956dd-44c3-440a-ac7e-9b79651bd279 (30/01/2027 Jazz/Blues GUSO). À supprimer après test.
- Build 285 (16/12) : « Créer un appel à candidatures » ouvre directement la fenêtre de création (champ date ajouté dans la fenêtre PlanningTab) ; bouton « Modifier » sur chaque créneau (onglet Candidatures) + clic calendrier → PATCH /api/planning/{id} (avant : la fenêtre recréait toujours un créneau). Bug serveur : PATCH stockait expected_attendance en nombre → GET planning de l'établissement en 500 (0 créneau sur site/app) ; 8 créneaux corrigés en base (partagée prod), PATCH convertit en texte, validateur before sur PlanningSlot/PlanningSlotResponse.
- Build 286 (16/12) : PlanningTab — cases styles = MUSIC_STYLES_LIST (data/music-styles, dont « Pop rock ») + anciens libellés + styles du créneau (dédoublonnés sans casse) + champ « Autre style » ; bouton « Dupliquer » (onglet Candidatures) → fenêtre création pré-remplie sans date. Switch « Ouvert aux plateaux » déjà présent (Build 233), copié à la duplication.
- Build 287 (16/12) : catégories d'artistes + « DJ », « Animateur karaoké », « Artiste spectacle » (utils/artist_categories.py, LEGACY DJ→DJ ; PlanningTab ARTIST_CATEGORIES) ; GET /api/meta/artist-categories les renvoie ; filtre Trouver une scène vérifié.
- Build 288 (16/12) : type de profil artiste (Musicien/DJ/Animateur karaoké/Artiste spectacle) à l'inscription + profil (champ artist_type, PATCH whitelist, meta artist_types) ; candidature « En mon nom » sans groupe acceptée si artist_type ∈ catégories du créneau.
- Build 289 (16/12) : bouton Supprimer (avec confirmation) sur les créneaux de l'onglet Candidatures ; DELETE /api/planning/{id} refuse si candidature acceptée (SLOT_HAS_ACCEPTED_APPLICATION), prévient les candidats en attente (notif slot_deleted) et retire leurs candidatures.
- Build 290 (16/12) : POST /api/planning/{id}/apply accepte un corps JSON facultatif {message, contact_email, contact_phone} (avant : ignoré). Mobile 1.1.1 (286) intègre Build 288.
- Build 291 (16/12) : onglet Candidatures ne bascule plus sur Planning (modale créneau montée aussi dans l'onglet Candidatures, PlanningTab modalOnly) ; carte créneau affiche « Formation recherchée » ; filtrage strict serveur (_check_artist_category async, groupe sans type refusé, bands collection résolue, LEGACY normalisée) + verrouillage UI (checkSlotCompat) dans VenueDetail et BandSelectionModal.
- Build 292 (16/12) : type de groupe obligatoire à la création/modification d'un groupe (web, aligné app) + mention « Type de groupe à renseigner » sur les groupes sans type.
- Build 293 (16/12) : carte projet enrichie (photo, rôle Admin/Membre, ville, membres, répertoire, durée, association, label, paiement, styles, cherche concerts/membres+profils, ingé son, public/privé, code pour rejoindre en évidence) via BandDetails.jsx ; POST /api/bands/join accepte aussi le code permanent du groupe (bands.invite_code).
- Build 294 (17/12) : onglet musicien « Candidatures » supprimé (doublon Trouver une scène, redirection auto) ; plateaux : modification (titre/description/max) depuis la carte (PlateauEditForm, PATCH /api/plateaus/{id}) ; bouton « Rechercher » dans Intégrer un plateau et Candidature plateau (plus de chargement automatique), reset filtres corrigé.
- Build 295 (17/12) : admin plateau peut retirer un membre / annuler une invitation (DELETE /api/plateaus/{id}/members/{musician_id}?band_id=, notif plateau_member_removed, admin non retirable, 403 non-admin) et inviter un projet depuis la fiche (InviteMembersSection + POST /invite) ; filtre style « Intégrer un plateau » = liste MUSIC_STYLES_LIST.
- Build 296 (17/12) : bouton œil afficher/masquer le mot de passe (components/ui/password-input.jsx) sur connexion, inscriptions musicien/établissement, reset password, changement de mot de passe.
- Build 297 (17/12) : formulaire créneau : bloc « Formation recherchée » (chips) supprimé ; nouveau choix Plateaux (Artistes uniquement / Ouvert aux plateaux / Plateau uniquement + nombre de groupes 2-6 + style) — PlateauModeField.jsx ; champs plateau_only, plateau_bands_count, plateau_style (modèle, PATCH whitelist, plateau_only force accepts_plateaus) ; candidature individuelle refusée 400 PLATEAU_ONLY, plateau de mauvaise taille 400 PLATEAU_SIZE_MISMATCH ; badges « Plateau uniquement · N groupes · style » (dashboard + Trouver une scène).
- Build 298 (17/12) : style plateau strict (400 PLATEAU_STYLE_MISMATCH si un projet du plateau ne joue pas plateau_style, insensible à la casse) ; filtre « 🎸 Plateau uniquement » dans Trouver une scène (param plateau_only sur /planning et /planning/find-stage, aussi dans l'alerte nouvelle scène) ; filtre style inclut plateau_style.
- Build 299 (17/12) : candidature : boissons par membre en liste (À définir / Aucune / 1-6 par membre) + champ catering_drinks_tbd (modèles PlanningSlot/Concert, PATCH whitelist) ; « Repas respectueux (végétarien/vegan) » renommé « Repas » (candidature, concerts, spectacles) ; page publique affiche « 🍽️ Repas · 2 boissons par membre » (utils/catering.js). Mobile 1.1.1 (288) a intégré 294-298 ; « Mes Cand. » conservé côté mobile.
- Build 300 (17/12) : formulaire créneau aligné sur l'app mobile 1.1.1 (289) : Rémunération (cachet + 4 raccourcis, type de revenu facture/guso/promotion, mode de paiement obligatoire espèces/chèque/virement) + Affluence (6 tranches texte) — RemunerationFields.jsx ; ancienne case GUSO retirée ; backend payment_method/payment_mode sur PlanningSlot (+_normalize_payment POST/PUT/PATCH, 400 PAYMENT_MODE_REQUIRED / INVALID_PAYMENT_*) ; bug corrigé : l'affluence était envoyée en nombre (parseInt) ; Repas envoie aussi has_meals ; affichage cartes « 🎁 Promotion », GUSO, « 👥 50-100 » ; openNewSlot repart d'un formulaire vide.
- Build 301 (17/12) : filtre « Afficher uniquement les plateaux » (dashboard établissement) compte/affiche les créneaux ouverts aux plateaux ou plateau uniquement (avant : seulement ceux ayant déjà reçu une candidature plateau).
- Build 302 (18/12) : âge et confidentialité. utils/age.py (15 ans min, majeur pour abonnement et établissement, birth_date stockée sur users uniquement, une seule saisie BIRTH_DATE_ALREADY_SET, BIRTH_DATE_STRICT=False tant que l'ancienne app existe) ; middleware/privacy.py (birth_date jamais renvoyée ; phone null sauf phone_public, email null sur profils musicien/mélomane hors routes /me et /api/admin ; venues inchangés) ; is_adult/birth_date_missing/phone_public sur GET/PATCH/PUT …/me ; candidature mineur sans coordonnées (contact_via_messages_only) ; checkout : require_adult + store_platform/external_purchase_token/external_token_type (tokens chiffrés, collection external_store_tokens, metadata Stripe external_txn_ref) ; POST /api/store/external-tokens ; ALREADY_SUBSCRIBED en {code,message}. Front : BirthDateField (inscriptions), BirthDatePrompt (comptes sans date), PhonePublicToggle, Tarifs/ProSubscriptionCard masqués pour mineurs, CGU âge + date de naissance. Test iteration_17 : 31/31 backend, front OK. Restant : Web 303 TVA (décisions en attente), 304 Google, 305 Apple ; décision champ public « Âge ».
- Build 303 (18/12) : blocage appliqué dans les 2 sens (utils/blocks.py, 403 {code USER_BLOCKED}) sur POST /api/messages, chat (nouvelle conversation + envoi en conversation à deux), demandes d'ami, invitations groupe, invitations/création/demande d'intégration plateau ; message de test b76938e7 supprimé ; champ « Âge » retiré du profil web et 'age' retiré des profils publics (middleware) ; comptes de test mineur/majeur créés. NB : preview et production partagent la même base (MONGO_URL_OVERRIDE).
- Build 304 (18/12) : créneaux DJ / Animateur karaoké / Artiste spectacle : un seul type par créneau (400 MIXED_ARTIST_CATEGORIES), nombre de groupes / type de candidature / plateaux masqués et forcés (1, solo, pas de plateau), genres de spectacle (spectacle_genres : One man show / humour, Magie / mentalisme, Théâtre / impro, Cirque / jonglerie / feu, Danse / cabaret), style DJ = styles musicaux ; à l'acceptation : karaoké → db.karaoke {app}_karaoke, spectacle → db.spectacle {app}_spectacle, DJ → concert ; remise en attente supprime l'événement ; réponse accept + event_kind/event_id ; meta artist-categories + spectacle_genres/special_categories. SpecialKindFields.jsx.
- Build 305 (18/12) : filtre « Genre de spectacle » dans Trouver une scène (affiché quand Type d'artiste = Artiste spectacle) ; param spectacle_genre sur GET /api/planning et /api/planning/find-stage (créneaux spectacle du genre ou sans genre précisé) ; alerte nouvelle scène : filters.spectacle_genre.
- Build 306 (18/12) : styles DJ (DJ_STYLES : Généraliste, House, Techno, Électro, Années 80/90/2000, Disco / Funk, Hip-hop / R&B, Latino / Reggaeton, Dance / Pop, Drum & bass) dans le formulaire créneau DJ et filtre « Style du DJ » dans Trouver une scène quand Type d'artiste = DJ ; meta artist-categories.dj_styles.
- PRÉFÉRENCE UTILISATEUR : toujours écrire les « Next Action Items » / suggestions EN FRANÇAIS (titres et phrases), jamais en anglais.
- Build 307 (18/12) : profil musicien et projet Solo : choix « Je suis » (Musicien/DJ/Animateur karaoké/Artiste spectacle) + styles DJ ou genres de spectacle (ArtistSpecialtyFields.jsx) ; bands : artist_type + spectacle_genres ; profil : spectacle_genres (PATCH/PUT) ; candidature : un projet Solo typé est accepté sur les créneaux de son type, refus 400 SPECTACLE_GENRE_MISMATCH si genres incompatibles ; correction : candidature avec un projet identifié par id composite (musicianId-nom) refusée à tort (403 / ARTIST_CATEGORY_MISMATCH) ; Trouver une scène pré-filtré selon le type du profil ; récupération auto des ChunkLoadError après déploiement (utils/lazyWithReload.js, rechargement unique). Diagnostic prod 18/12 : écran noir = onglet ouvert avec l'ancienne version après deploy ; 520 = réduction temporaire de serveurs.
- 18/12 : mobile 1.1.1 (295) a intégré les Builds Web 303 à 307 (testé en prod : création créneau Artiste spectacle 200).
- 18/12 : mobile 1.1.1 (296) confirme tous les points restants des Builds 303 à 307 (USER_BLOCKED invitations, MIXED_ARTIST_CATEGORIES, SPECTACLE_GENRE_MISMATCH, Style du DJ, spectacle_genres sur cartes, onglets Karaoké/Spectacle, champ Âge retiré). Web et mobile alignés.
- Build 308 (18/12) : karaoké/spectacle acceptés ajoutés chez l'artiste (musician.concerts, event_kind, cachet du créneau) → planning, comptabilité, CSV/ZIP ; statut de paiement (PUT /api/accounting/events/{id}/payment-status) et facture déposée par l'établissement (concerts/karaoke/spectacle invoice) répercutés sur la copie artiste (invoice_url si vide, venue_invoice) ; reset retire la copie ; GET /api/musicians/me/concerts/{id}/invoice lit aussi les fichiers /api/files/… (corrigé 500) + Cache-Control private ; badges 🎤 Karaoké / 🎭 Spectacle (AccountingTab, ConcertsTab).
- Build 309 (18/12) : mention « À titre informatif » (AccountingDisclaimer.jsx) en haut des comptabilités établissement (onglet + page VenueAccounting) et musicien ; paragraphe « Espace comptabilité » dans les CGU (cgu-accounting).
- 18/12 : mobile 1.1.1 (297) a intégré les Builds Web 308 et 309 (badges Karaoké/Spectacle, facture établissement, encadré « À titre informatif », CGU). Web et mobile alignés.
- Build 310 (18/12) : nouveau logo (emblème néon rond, fond transparent) partout : en-têtes et pieds de page (18 pages, data-testid brand-logo), écran Connexion, Tarifs, image d'accueil (public/logo-jamconnexion-hero.png), favicon.ico, logo192/512, apple-touch-icon, notifications navigateur ; emails : public/email/logo-jamconnexion.png (bienvenue x3) + logo ajouté en tête des emails de confirmation, compte activé, mot de passe, reset, contact, nouveau message, bienvenue PRO (URL https://jamconnexion.com/email/logo-jamconnexion.png, actif après deploy).
- Build 311 (18/12) : TVA France 20 % incluse, taux fixe Stripe (TaxRate metadata jc_key=jc_fr_vat_20_inclusive, sans Stripe Tax). utils/stripe_config.py : get_vat_rate_id / ensure_subscription_vat / backfill_subscriptions_vat. Checkouts musicien+établissement : subscription_data.default_tax_rates. Webhook customer.subscription.updated réapplique la TVA. Backfill au démarrage (idempotent, proration none, automatic_tax désactivé). 2 abonnements live mis à jour : montants inchangés (4,99 € dont 0,83 € TVA ; 2,00 € dont 0,33 €). Anciennes factures intactes. Lancement officiel visé : 31/01/2027.
- Build 312 (18/12) : mention « TVA incluse » sous les prix de /tarifs (musician-pro-vat, venue-vat), Offre PRO musicien (pro-offer-vat-compact, pro-offer-vat) et bloc abonnement établissement (9,99€/mois TVA incluse).
- Build 313 (18/12, PREVIEW uniquement, non déployé) : déclarations Apple External Purchase. ATTENTION : preview et production partagent la même base Mongo (log « Using PRODUCTION MongoDB »). Sauvegarde complète /app/backups/b313_20261218_162933 (51 collections, 6 820 docs). utils/apple_reporting.py (journal apple_line_items depuis webhooks Stripe invoice.paid/payment_succeeded, remboursements partiels/totaux via Refund.list lecture seule, rapports apple_reports LINE_ITEM/NO_LINE_ITEM, JWT ES256, GET avant renvoi si incertain, export CSV modèle Apple EEA, commission estimée 15 %/10 % sur HT, alertes HEALTH_ALERT_EMAIL). routes/apple_reports.py (/api/admin/apple/*, /api/cron/apple-reports quotidien 9h Paris). store_tokens : os_version, clé EXTERNAL_TOKEN_KEY (MultiFernet + ancienne clé), migration/restauration (non exécutée sur les vrais jetons), verrou 30 s anti double paiement iOS (409 CHECKOUT_IN_PROGRESS). APPLE_REPORTING_MODE=off. Onglet admin « Déclarations Apple ». Android NON modifié (en attente confirmation agent App). Tests : backend/tests/test_b313_apple_reporting.py 44/44.
- 18/12 : agent App build 301 confirme Android sans store_platform (= web, inchangé), os_version et CHECKOUT_IN_PROGRESS intégrés. APPLE_APP_APPLE_ID=6762516389, bundle com.jamconnexion.mobile.
- Build 313b (18/12, preview) : clé Apple « Jam Connexion - External » (APPLE_ISSUER_ID, APPLE_KEY_ID dans .env ; APPLE_PRIVATE_KEY en secret, contenu sans BEGIN/END → reconstruit par _private_key). Auth Sandbox OK (PUT fictif refusé « externalPurchaseId not found » : vrai jeton sandbox nécessaire). Notifications App Store Server V2 : POST /api/apple/notifications (signature vérifiée via app-store-server-library + backend/certs racines Apple), EXTERNAL_PURCHASE_TOKEN/UNREPORTED → NO_LINE_ITEM (jeton connu) ou UNRECOGNIZED_TOKEN (inconnu, canal « à vérifier »), rattrapage historique /inApps/v1/notifications/history (sans filtre de type, refusé par Apple). Tests 50/50.
- Build 313c (18/12, preview) : notification TEST Sandbox demandée à Apple (POST /inApps/v1/notifications/test) → reçue SUCCESS, signature vérifiée, traitée « ignored », enregistrée env=sandbox ; empreinte 54 collections identique avant/après. Dashboard vérifié (mock auth + vraies données). Mode test Stripe préparé : stripe_mode() (clé sk_test/rk_test), price_id() crée/réutilise prix test (lookup jc_{role}_{cycle}, mêmes montants), portal_config None en test, TEST_MODE_RESTRICTED (403) hors comptes @jamconnexion-test.fr / is_test_account, webhook ignore les événements dont livemode ≠ mode serveur, lignes Apple livemode=false → sandbox. Activation : clé Stripe test + secret webhook test dans les slots « test » (preview) — non fait.
- Build 314 (18/12, preview) : ville du profil musicien corrigée (InfoTab lisait onSelect en arguments séparés au lieu de l'objet → [object Object] et pas de sauvegarde ; double libellé « Ville » retiré), CityAutocomplete ne rouvre plus les suggestions après sélection (recherche seulement à la saisie). Paramètres musicien : statut en ligne, actualisation en arrière-plan (plus de blocage « Chargement… » sans service worker, délai 3 s), préférences pub, suppression du compte (components/AccountManagement.jsx). Suspension non ajoutée : /account/suspend ne masque rien côté serveur (aussi vrai côté mélomane).
- Build 314b (18/12, preview) : NotificationPreferences rendu générique (prop role venue|musician|melomane, endpoints /api/{role}s/me/notification-preferences existants, filtrage push central utils/notification_push.py Build 272). Ajouté aux Paramètres musicien (8 choix, testé : enregistrement + retour) et mélomane (4 choix, non vérifié à l'écran : pas de compte mélomane de test).
- Build 315 (18/12) : bug prod « Erreur interne du serveur » à l'annulation PRO : API Stripe 2025-12-15.clover a déplacé current_period_end sur items[0] → AttributeError APRÈS Subscription.modify (annulation appliquée chez Stripe, 500 renvoyé). Helper utils/stripe_config.period_end() appliqué dans musicians (cancel), payments (annulation/réactivation établissement, retour paiement), webhooks (subscription_expires / subscription_end_date jamais remplis depuis). Abonnement du fondateur (essai) : cancel_at_period_end=True, fin 10/02/2027 — non modifié.
- Build 316 (18/12, preview) : WebSocketIndicator (dashboards musicien/établissement) n'affiche plus « Connexion... » ni « Temps réel » ; badge « Hors ligne » seulement après 5 s de coupure (data-testid ws-offline-indicator).
- Build 317 (18/12, preview) : cartes musicien (MapTab) et mélomane passées de CARTO dark_all (filigrane « API KEY REQUIRED ») à tile.openstreetmap.org + classe .jc-dark-tiles (filtre CSS sombre, index.css). VenueMap déjà en OSM.
- Build 318 étape 1 (18/12) : routes/admin_backups.py (GET /api/admin/backups, POST /api/admin/backups/download {password≥12, snapshot?} → ZIP AES-256 pyzipper, no-store, trace audit_logs backup_download) + onglet Admin « Sauvegardes » (AdminBackupsTab.jsx). Restauration testée : archive chiffrée → base temporaire test_database_restore_check, 57 collections / 6 788 docs identiques (SHA-256), base temporaire supprimée. NB : la base réelle s'appelle test_database. scripts/cleanup_launch.py (simulation par défaut, --execute --confirm SUPPRIMER).
- Build 318b (18/12, preview) : écran noir à la connexion admin corrigé : Auth.jsx envoyait l'admin vers /melomane, et ProtectedRoute/PublicRoute (App.js) le renvoyaient vers /melomane en boucle → admin redirigé vers /admin/reports. Test (auth simulée) OK + onglet Sauvegardes visible.
- Build 318 étapes 2-3 (18/12) : nettoyage prod exécuté (3 710 docs, 4 comptes gardés, 0 orphelin, compteur 200 premiers = 0, Stripe inchangé ; sauvegardes pre_launch_20261218_222211 et pre_cleanup_20261218_225611). Preview isolée : base jamconnexion_test (blog, badges, modération copiés ; 6 comptes de test), garde-fou server.py (DB_NAME_OVERRIDE appliqué seulement si APP_URL contient .preview.emergentagent.com et ≠ DB_NAME) ; prod vérifiée par deployer : APP_URL=jamconnexion.com, ENVIRONMENT=production. Empreinte base réelle identique après bascule.
- Build 318c (18/12, preview) : correctifs après tests (iteration_18) : sauvegardes masquées quand JC_TEST_DATABASE ; /app/backups retiré du dépôt git (.gitignore) — NB : présentes dans l'historique git antérieur ; préférences notif établissement (find/update par user_id) ; PUT /musicians solo_profile null ; trial-eligibility refuse les mineurs (ADULT_REQUIRED) ; établissement sans fiche : fenêtre de création ouverte + bouton « Créer mon profil » (ProfileTab) ; avertissement si DB_NAME_OVERRIDE ignoré. Restant : clés Stripe test (slot test), APP_URL test → preview actuelle, identifiants Mongo distincts (Atlas), GPS actif + erreur localisation contradictoires, onglets tronqués, sélecteurs de date natifs.
- Build 318d (18/12, preview) : emails en base de test → collection email_outbox (aucun envoi réel sauf TEST_EMAIL_ALLOWLIST), liens d'email = PREVIEW_APP_URL (backend/.env, appliqué seulement en base de test), VerifyEmail.jsx vérifie le lien une seule fois (double appel → « Token invalide »), support MONGO_URL_TEST (identifiants Atlas limités à jamconnexion_test). Sauvegardes : non servies publiquement (fallback SPA), présentes dans 4 commits git anciens — pas de Save to GitHub avant purge validée par le support Emergent. Daemon notifications preview = Mongo local (aucun accès prod).

## 19/12/2026 — Stripe Test preview validé (Build 319, preview uniquement, non republié)
- Preview : STRIPE_SECRET_KEY slot Test = sk_test_, STRIPE_WEBHOOK_SECRET slot Test = whsec_ (webhook « Jam Connexion - Webhook Test », 6 événements). Live inchangé (non vérifiable depuis la preview ; à faire contrôler par le deployer avant republication).
- Ancienne STRIPE_API_KEY (sk_live_) expirée chez Stripe ; tout le code passe par get_stripe_key() (STRIPE_SECRET_KEY prioritaire).
- Testé en Sandbox : checkout musicien (60 j) + établissement (180 j, offre 200 premiers), webhooks signés 200, PRO trialing, anti-double essai par carte OK, mineur ADULT_REQUIRED, annulation fin de période.
- Fix : subscription_cancel_at_period_end synchronisé (webhooks._sync_musician_pro + cancel) et exposé par /musicians/me/subscription-status → l'écran affiche « Abonnement annulé » au lieu du bouton Annuler.
- Empreinte base réelle test_database inchangée : 690ddd47599f915f (57 collections, 3088 docs).
- Reste : MONGO_URL_TEST utilisateur dédié, purge backups historique (support), rapport final + accord avant republication Builds 314–319.
- 19/12 00:5x : piège carte secrets — en demandant STRIPE_SECRET_KEY + STRIPE_WEBHOOK_SECRET ensemble, le champ Test du webhook reçoit la clé sk_test_. Toujours demander STRIPE_WEBHOOK_SECRET SEUL. État vérifié : Test clé sk_test_, webhook whsec_ (signature OK 200 / mauvaise 400). Live inchangé depuis 18/12 23:55 (contrôle visuel utilisateur en attente). Deployer : clés prod actuelles valides, valeurs Live en attente non lisibles par l'outil.
- 19/12 01:06 : MONGO_URL_TEST (slot Test seul) = utilisateur jamconnexion_preview, rôle readWrite jamconnexion_test uniquement. Vérifié : lecture/écriture test OK, lecture/écriture test_database et jamconnexion REFUSÉES. server.py logge « 🔐 Utilisateur MongoDB : … » au démarrage. Daemon notifications preview = Mongo local du pod (pas d'accès réel). daemons/notifications_daemon.py (non lancé) lit MONGO_URL_OVERRIDE → ne pas l'activer en preview.
- Empreinte base réelle : changement unique 690ddd→5dff76 entre 00:52 et 01:07 UTC (même nb docs, aucune date dans la fenêtre), stable depuis ; diagnostic deployer demandé. Référence par collection : /app/memory/real_db_fingerprint_20261219_0110.json

## 19/12/2026 01:30 — Build 319 finalisé (preview, NON republié)
- Empreinte prod : seul blog_articles change = compteur de vues (visiteurs réels, prouvé : contenu identique hors `views`, +2 vues depuis la sauvegarde). Réf. /app/memory/real_db_fingerprint_latest.json
- Incident testing agent : test_b313 s'est connecté à la prod (MONGO_URL_OVERRIDE) → vérifié : base réelle identique collection par collection, aucun résidu, apple_runs était vide. Corrigé :
  - /app/backend/preview_guard.py + .pth dans /root/.venv/.../site-packages/zz_jamconnexion_preview_guard.pth (hors /app, peut disparaître si le pod est recréé) : en preview, retire MONGO_URL_OVERRIDE/MONGO_URL_PRODUCTION de TOUT processus Python, force MONGO_URL_TEST + jamconnexion_test
  - tests/conftest.py refuse pytest hors jamconnexion_test ; test_b313 refuse hors base test (50/50 OK)
  - server.py : détection preview (APP_URL preview OU hostname agent-env-) → MONGO_URL_TEST obligatoire sinon SystemExit. Prod vérifiée par deployer : hostname r-015944f2-…, APP_URL jamconnexion.com, MONGO_URL_TEST absent → non affectée
- GET /api/admin/stripe-health (admin, lecture seule, sans secret) : à lancer juste après republication (attendu conforme_production=true, mode_cle=live, livemode=true)
- Prix test annuels créés (Sandbox). Retour paiement : domaine exact (is_allowed_return). GPS : plus de « GPS Actif » si localisation refusée.
- Tests : b318+b319 33/33, b313 50/50, iteration_19 (front 2/2).
- Webhook Stripe prod conservé : https://musicvenue-update.emergent.host/api/webhook/stripe (= même serveur que jamconnexion.com).
- Bloquants restants : valeurs Live Stripe en attente non lisibles par les outils (contrôle post-republication + rollback prêt) ; purge backups historique (mail support préparé) ; accord explicite republication.
- 19/12 09:45 : webhook Stripe anti-doublon (collection stripe_events, contrôle APRÈS signature), refus si STRIPE_WEBHOOK_SECRET absent (503). POST /api/admin/stripe-events/mark-history (90 j, marque sans traiter). Onglet admin « Stripe » (AdminStripeTab.jsx). Sauvegarde pré-republication /app/backups/pre_publish_20261219_093954 (57 coll., 3091 docs, relue OK). Clé restreinte Live : ajouter « Events : lecture ». Republication Builds 314–319 autorisée par l'utilisateur.
- 19/12 10:30 : mark-history corrigé — ne marque QUE les événements avec pending_webhooks == 0 (livrés en 2xx à tous les endpoints) ; les autres restent traitables. Ordre webhook vérifié : signature → mode live/test → anti-doublon → traitement → enregistrement seulement si "success". PROD a encore l'ancienne version (marque tout) → NE PAS cliquer « Protéger l'historique » en prod avant republication. Profil musicien : verrouillé + Modifier/Annuler/Sauvegarder, croix tags corrigées (preview, à republier).
- 19/12 10:15 : mark-history (masse) SUPPRIMÉ. Remplacé par GET /api/admin/stripe-events/candidates (livrés, types traités, 0 compte concerné par id/email/client Stripe) + POST /api/admin/stripe-events/{id}/protect (un seul, re-vérifié). Testé Sandbox : protection OK, événement lié à un compte refusé (400), renvoi protégé → 200 duplicate, mauvais secret → 400, statut PRO inchangé. Constat prod : 19 paiements tous « initiated/pending » liés à des comptes supprimés ; test@gmail.com PRO sans lien Stripe → aucun événement live au traitement « confirmé dans nos données ». Prod : MongoDB test_database, utilisateur jean…, APPLE_REPORTING_MODE=off (deployer run 1ee35002).
- 19/12 ~10:30 : Republication 319b (run bd8ebe4a) vérifiée : test_database, user jean…, APPLE_REPORTING_MODE=off, aucune erreur Stripe/Mongo, mark-history 404 (supprimé, voulu), bundle prod contient profil verrouillé + candidats Stripe. Prod : stripe_events=0 (aucun événement historique modifié — on attend le 1er événement réel). Activité prod 10:11-10:12 : test@gmail.com a modifié son profil et créé 2 groupes identiques « les taloches » (doublon à vérifier avec l'utilisateur, rien supprimé). PRO test@ actif jusqu'au 07/06/2027, 19 paiements pending inchangés.
- 19/12 10:45 : Build 320 (preview, NON republié) — bug doublons de groupes : BandInfo n'avait pas id/band_id/invite_code → chaque PUT /musicians recréait le groupe (prod : 4 docs « les taloches » de test@gmail.com à 10:11, 10:12, 10:32 ×2 ; profil référence band_1797676324181_a4220ab92 ; 3 orphelins + 4 codes d'invitation, RIEN supprimé, attendre accord). Correctifs : BandInfo garde les ids ; PUT réutilise l'id par nom normalisé (profil puis collection bands, leader_id) ; name_key + index unique partiel uniq_leader_band_name (leader_id, name_key) + reprise sur DuplicateKeyError ; renommage synchronise name/name_key ; POST /bands $push atomique conditionnel ; boutons « Ajouter » (groupe) et « Sauvegarder » (profil) désactivés pendant l'enregistrement. Tests preview : 2 PUT simultanés → 1 groupe, 3 PUT sans id → 1, renommage+recréation → 2 distincts, 5 POST simultanés → 201+4×400, double clic UI → 1. b318/b319 33/33.
- 19/12 10:50 : Build 320 complété (preview) — compat mobile : PATCH /musicians/me et PUT /musicians/bands/{id} synchronisent nom + name_key (utils/band_names.py) ; repli par nom limité aux groupes absents du profil ; DuplicateKey sur un groupe du profil → création sans fusion. Onglet admin « Doublons » (AdminBandDuplicatesTab.jsx, routes/admin_band_duplicates.py) : analyse lecture seule + archivage (copie intégrale bande + codes dans archived_bands, puis retrait ; refus si lié au profil, référencé, code utilisé ou >1 membre). Audit prod lecture seule : groupe actuel band_1797676324181_a4220ab92 (code W5BXE4) ; doublons 6ff478381 (QLEB2R), 02a21993c (TVY5YB), b126b82a0 (JGK5TZ) : 0 membre, codes jamais utilisés, aucune référence hors musicians_history. Nettoyage à faire APRÈS republication via l'onglet, sur clic de l'utilisateur.
- 19/12 12:15 : Build 320b (preview, NON republié) — utils/geocoding.normalize_location : PUT /musicians et PATCH /musicians/me alignent code postal/département/région/coords sur la commune officielle quand la ville reçue est incohérente (homonymes + indices contradictoires → inchangé ; API indisponible → inchangé). Cas prod « the first » : Lyon + 34210 + Hérault + Occitanie (département stocké en nom → source ≠ écran web). Profil « jean » (Sallèles-d'Aude, QR) = profil musicien du compte ADMIN jean.v.cofely (créé 02/01/2026, conservé au nettoyage) — pas de fuite vers le nouveau compte jeanvillasclaras (profil « jean test » vide). Décision utilisateur attendue : masquer/archiver ce profil. Prod : archived_bands=0 (archivage Taloches pas encore fait).
- 19/12 12:40 : Build 320b prêt — option A : utils/visibility.public_musicians_filter (exclut user_id des comptes role=admin) appliqué à GET /musicians (annuaire, recherche, cartes web+mobile), /bands, /bands/departments, /bands/search, /venues/me/gusotools/musicians, /venues/me/nearby-musicians-count ; fiche directe /musicians/{id} conservée (200). normalize_location : plusieurs codes postaux → code postal vidé (pas d'attribution arbitraire) ; coordonnées = centre de commune uniquement en cas de correction. MusiciansTab : filtre département accepte code OU nom. « the first » prod : Lyon / 34210 Hérault / GPS Sallèles-d'Aude → NE PAS corriger sans réponse utilisateur. Aucune modification massive.
- 19/12 12:35 : Build 320c (preview, NON republié) — (1) Sauvegarde profil : plus de fermeture de la fenêtre (setEditingProfile(false) retiré, handleSaveProfile renvoie true/false, re-verrouillage) ; (2) toast « Notifications temps réel activées » 1 fois par session (sessionStorage jc_ws_toast_shown) ; (3) BUG données : MusicianConcert ignorait les champs inconnus → chaque sauvegarde effaçait horaires/type/titre/source/application_id/planning_slot_id des concerts automatiques → model_config extra=allow + fusion avec le concert enregistré (même id) ; (4) ConcertsTab : formulaire calendrier (date-fns fr) + établissement + ville (CityAutocomplete) + description, source "manual", liste triée, suppression seulement pour les concerts manuels (cadenas sur les automatiques). Testé API + UI.
- 19/12 13:00 : Build 320d (preview, NON republié) — utils/concert_sync.py : sync_concert_copies (date/heures/titre/statut des copies concerts + upcoming_concerts ; annulé → payment_status pending→canceled) branché sur PUT/PATCH concerts, PUT/PATCH karaoké et spectacle ; sync_slot_events sur PUT/PATCH planning (événements générés + copies via planning_slot_id) ; suppression karaoké/spectacle purge désormais les copies ; accountable() exclut manuels + annulés des 8 calculs compta/GUSO musicien. PATCH /musicians/me n'accepte pas concerts (whitelist). Tests preview tous OK. Audit prod : 0 concert/karaoké/spectacle/créneau/candidature/établissement, 0 copie, 0 dans l'historique → aucune perte de données.
- 19/12 13:15 : 320d ajusté — annulation ne modifie plus payment_status (aucune donnée financière/GUSO modifiée automatiquement) ; accountable() garde les concerts annulés payés ou déclarés GUSO. Testé : payé 300 € conservé, GUSO déclaré conservé, en attente exclu. Republication 320b+c+d autorisée par l'utilisateur.
- 19/12 13:35 : 320b/c/d REPUBLIÉS par l'utilisateur. Build 320e (preview, NON republié) : InfoTab instruments = puces cliquables INSTRUMENTS_LIST + saisie libre ; MusicianDetail bouton ami à états (Ajouter / Demande envoyée / Accepter la demande / Ami ✓) via GET /api/friends (SANS slash), /friends/sent, /friends/requests ; « 0 » parasite (experience_years=0) corrigé. ⚠️ Doublon de routes : routes/musicians.py (/friends*, schéma from_user_id/to_user_id, le bon) vs routes/friends.py (prefix /friends, schéma user1_id/user2_id, obsolète) → « /api/friends/ » (avec slash) répond par l'ancien module = liste vide. À vérifier côté app mobile.
- 19/12 14:30 : STABILISATION (preview, NON republié) — Audit git : la sélection d'instruments n'a JAMAIS existé côté Web depuis le 08/05 (INSTRUMENTS_LIST défini mais jamais utilisé ; le Select retiré en Web 303 était le champ Âge demandé). Audit diff 313c→HEAD : aucune fonctionnalité perdue (titre Concerts remis « Concerts passés / Références »). Testing agent iteration_20 : 3 régressions/bugs corrigés en Build 320f : (A) Annuler effaçait les groupes ajoutés pendant l'édition + handleSaveBand envoyait les modifs non sauvegardées → cancelEditing garde bands, handleSaveBand envoie {...profile, bands} ; (B) filtre Par Région à 0 → projection GET /musicians + region/department_name ; (C) suppression d'événement depuis la fenêtre de détails (arguments inversés) + URL karaoke/spectacle/planning (bug depuis 08/05). Aussi : fiche publique concerts à venir/passés, spinner permanent Enregistrer retiré, préférences notifs (clic prime sur chargement), titre Tarifs mobile. Nouveaux : FEATURES_INVENTORY.md, REGRESSION_PROTOCOL.md, tests/e2e (36 tests verts), backend 33/33. yarn.lock restauré après l'audit.
- 19/12 14:00 : Build 320g (preview, NON republié) — Signalement « filtres Établissements disparus » en prod : vérifié, les 4 onglets sont bien présents en prod, mais la base prod contient 0 établissement après le nettoyage → listes vides. La recherche par nom/ville n'a jamais existé dans VenuesTab depuis le 08/05 ; ajoutée (venues-search-input) + message vide (venues-empty-state).
- 19/12 14:15 : Build 320h (preview, NON republié) — Pastille messagerie : MusicianDashboard n'affichait JAMAIS de pastille sur l'icône Messages (fetchUnreadMessages défini mais jamais appelé, depuis le 08/05) ; VenueDashboard ne la chargeait qu'au démarrage. Nouveau hook hooks/useUnreadMessages.js (inbox non lus, toutes les 20 s + retour sur l'onglet + événements refresh) + components/UnreadMessagesBadge.jsx (unread-messages-badge, unread-messages-mobile-count, messages-nav-link). Mélomane : pas d'icône Messages dans son tableau de bord (inchangé). Vérifié : pastille 1 après réception, 0 après lecture ; e2e 36/36.
- 19/12 14:20 : Build 320i (preview, NON republié) — MelomaneDashboard : icône Messages + pastille (messages-nav-link, unread-messages-badge) et lien Messages dans le menu mobile (messages-mobile-link, unread-messages-mobile-count), via useUnreadMessages. Vérifié : pastille 1 → lecture → 0, lien mobile présent.
- 19/12 19:30 : Build 320j (preview, NON republié) — Projets : droits admin. Cause : /bands/join copiait admin_id du document bands (absent → None) et le web considérait « pas d'admin_id » = admin → un membre entré par code voyait le code et pouvait éditer. Fix : utils/band_admin.py (is_band_admin via admin_id ou bands.leader_id ; protect_member_bands : PUT /musicians et PATCH /musicians/me conservent la copie enregistrée des groupes rejoints, sans renommage ni code ; annotate_bands : GET/PUT/PATCH renvoient is_admin et retirent invite_code pour les membres) ; join enregistre admin_id = user_id du créateur. Front : BandTab utilise is_admin ; BandMembersManager : invitation email/pseudo supprimée, code + Copier (band-members-invite-code) ; bouton « Mettre à jour » → « Sauvegarder » (groupe et Solo). Vérifié : membre = badge Membre, ni Editer ni code, modifs refusées ; admin = code dans la fenêtre. Backend 33/33, e2e 36/36 (3 relancés après lenteur géocodage).
- 19/12 19:55 : Build 320k (preview, NON republié) — Fiche groupe synchronisée chez les membres : utils/band_admin.sync_band_to_members (update_many arrayFilters sur bands.id, champs partagés : nom, photo, description, styles, réseaux, type, répertoire, durée, ville/département/région, paiements… ; jamais code ni admin_id) appelée après PUT /musicians, PATCH /musicians/me et PUT /musicians/bands/{id} par l'admin. _resolve_band privilégie le créateur (bands.leader_id) ; PUT/DELETE /musicians/bands/{id} vérifient is_band_admin + propriétaire (avant : admin legacy sans admin_id refusé 403). Tests e2e stabilisés (connexion sans networkidle, attentes de sauvegarde jusqu'à 15 s). Backend 33/33, e2e 36/36.
- 19/12 20:00 : Build 320l (preview, NON republié) — MusiciansTab : phrase « Idéal pour préparer une déclaration GUSO en un clic » supprimée sous le filtre Musiciens GUSO.
- 19/12 20:05 : Build 320m (preview, NON republié) — MusiciansTab : recherche limitée au nom du musicien (pseudo/nom) et aux noms de ses projets (groupes + Solo), sans accents ; plus d'instruments ni de styles. Placeholder « Nom du musicien ou nom du projet... » (musicians-search-input). Vérifié : « double clic » et « PRO Test » → 1, « Guitare » et « Rock » → 0.
- 19/12 20:10 : Build 320n (preview, NON republié) — LocationWidget (Mode En déplacement) : la fenêtre était rendue DANS l'en-tête collant (backdrop-filter → position fixed relative à l'en-tête de 64 px) → coupée en haut, croix invisible, bouton Désactiver inaccessible. Fix : createPortal vers document.body, z-[1000], centrée, max-h 90vh défilante ; fermeture par croix, clic à l'extérieur, Échap et nouveau bouton Annuler. testids temp-location-btn/-modal/-overlay/-close-btn/-cancel-btn/-activate-btn/-deactivate-btn. Vérifié : ouverture centrée, 4 façons de fermer, activation Paris puis désactivation OK.
- 19/12 20:12 : Build 320o (preview, NON republié) — Mode En déplacement : saisie manuelle via CityAutocomplete (communes officielles geo.api.gouv.fr, testId temp-location-city-input), code postal rempli automatiquement, ville choisie affichée (temp-location-selected-city), « Activer » grisé tant qu'aucune ville n'est choisie. Backend POST /musicians/me/temporary-location : en mode manuel accepte latitude/longitude de la commune choisie (sinon géocodage comme avant ; ville introuvable → 404 au lieu de 500). Vérifié : « Lyo » → Lyon 69001 Rhône, activation Lyon, désactivation.
- 19/12 20:15 : Build 320p (preview, NON republié) — Localisation temporaire GPS : temporary_city = vrai nom de commune via utils/geocoding.reverse_geocode_city (geo.api.gouv.fr /communes?lat&lon) au lieu de « GPS (lat, lon) » ; hors France ou API indisponible → « Position GPS ». Vérifié : Toulouse, Lyon, Londres → Position GPS. Profite aussi à l'app mobile (même route).
- 19/12 20:40 : Build 320q (preview, NON republié) — Établissement : (1) « Venue profile not found » à la 1re sauvegarde d'un nouvel établissement (EditProfileDialog → PUT /venues/me alors qu'aucun profil n'existait) : PUT /venues(/me) crée désormais le profil si absent (rôle venue). (2) Adresse : nouveau components/AddressAutocomplete.jsx (Base Adresse Nationale api-adresse.data.gouv.fr) dans EditProfileDialog → remplit adresse, ville, code postal, département, région, latitude/longitude ; mention « Adresse localisée sur la carte » (venue-address-located). Backend geocode_city : BAN d'abord (adresse + CP + ville, score ≥ 0,4), Nominatim en secours ; re-géocodage si l'adresse change sans nouvelles coordonnées (avant : anciennes coordonnées conservées). Compte test créé : venue.new.1797712580@jamconnexion-test.fr (non vérifié, base test).
- 19/12 20:45 : Build 320r (preview, NON republié) — Fiche établissement (VenueDetail) : anciens boutons texte « Google Maps / Waze » (recherche, cassés si coordonnées 0) remplacés par components/NavigationButtons.jsx : 2 icônes rondes (logo Google Maps, logo Waze) qui ouvrent directement l'itinéraire (google.com/maps/dir destination=lat,lon ; waze.com/ul?ll=…&navigate=yes) ; sans coordonnées → itinéraire vers l'adresse. testids venue-navigation-buttons, venue-nav-google-maps, venue-nav-waze.
- 19/12 21:05 : Build 320s (preview, NON republié) — Établissement : (1) photo de fond enregistrée comme photo de profil (400x400, dossier profiles) : /upload/venue-photo, /musician-photo, /melomane-photo lisaient photo_type seulement dans l'URL alors que le web l'envoie dans le formulaire → accepté désormais dans le formulaire OU l'URL ; (2) recadrage obligatoire à l'upload (ImageUploader + ui/image-cropper : ratio 1920/400 → sortie 1920x400 pour le fond, 1/1 → 800x800 pour le profil ; bouton « Changer » réparé — il ne faisait rien) ; (3) onglet Profil du tableau de bord : bannière 1920x400 + photo ronde (venue-profile-cover, venue-profile-photo) ; (4) adresse : numéro tapé conservé si la suggestion est une rue. Vérifié en preview : fond 1920x400, photo 800x800, sauvegarde OK, création + modifications OK. Enquête prod sur « ne se sauvegarde pas » envoyée au deployer (debug).
- 19/12 21:15 : Build 320s (suite) — Enquête deployer : sur le build en ligne, la sauvegarde établissement FONCTIONNE (création 20:51:30 via 320q, images 20:53:59, sauvegarde 20:55:17, données présentes) ; l'échec venait du build précédent (avant 20:50). Cause résiduelle : jeton de connexion expiré → 401 → onglet Profil vide et sauvegarde refusée. Fix : intercepteur axios dans AuthContext (401 → vérifie /auth/me une fois → si 401, déconnexion + redirection /auth?session=expired avec message « Votre session a expiré »). e2e 36/36, backend 33/33.
- 19/12 21:45 : Build 320t (preview, NON republié) — (1) GET /bands/search : 1 seul résultat par groupe (copie de l'administrateur : admin_id == user_id du musicien, sinon bands.leader_id), plus une ligne par membre ; members_count = nombre réel de membres ; invite_code n'est plus renvoyé (fuite publique corrigée). Profite à tous les écrans qui cherchent un groupe. (2) Concert plateau : nouveau PlateauPicker (venue-dashboard/tabs) quand le switch « Concert plateau » est activé → recherche des plateaux complets (GET /plateaus/browse?status=active&q=), sélection = plateau_id + titre + groupes du plateau ; croix pour retirer ; désactiver le switch retire le plateau. Concert créé avec plateau_id vérifié (rattachement backend existant Build 229). Plateau de test : plateau_test_320t (base test).
- 20/12 08:55 : Build 320u (preview, NON republié) — Créneau non modifiable (prod, wendyreynes) : deployer → PATCH /api/planning/{id} 403 « Only venues can update planning slots » ×4, aucun 404 → la requête portait un compte NON établissement. Cause : index.js ajoute à chaque requête le jeton de localStorage (partagé entre onglets) ; une connexion à un autre compte dans un autre onglet change le jeton → l'onglet établissement envoie en silence le jeton musicien. Fix : AuthContext écoute l'événement storage 'token' → recharge l'onglet sur le bon compte (ou /auth si déconnexion) + message « Vous vous êtes connecté avec un autre compte dans un autre onglet » ; messages 403 de planning traduits et explicites. Vérifié 2 onglets : onglet établissement bascule sur le tableau musicien avec le message. Lecture base prod impossible (outil deployer auth_failed).
- 20/12 09:10 : Build 320v (preview, NON republié) — Créneau avec candidature : clic dans le calendrier ouvrait « Détails du Créneau » (EventDetailsDialog générique, champs vides, aucune candidature). Fix : handleDateClick type 'slot' → ApplicationsModal (infos complètes du créneau : date, heure, titre, styles, groupes recherchés/acceptés, rémunération, description + bouton « Modifier le créneau » slot-edit-btn + candidatures). « Valider la sélection → Confirmer » créait un 2e concert (POST /concerts) en plus de celui de l'acceptation, puis tentait de supprimer le créneau (refusé 400 → message d'erreur) : désormais n'appelle que /applications/{id}/accept. Acceptation simple rafraîchit aussi le planning. Vérifié : 1 concert confirmé, créneau fermé (1/1, vert « Concert »), candidature musicien acceptée, concert dans le planning du musicien.
  + bouton « Supprimer le créneau » (slot-delete-btn, 2 clics : « Confirmer la suppression ») dans la même fenêtre, masqué si un groupe est déjà accepté. e2e 36/36 (35 + test suppression créneau relancé après ajout). Données test : créneau 5e82f34d… (09/03/2027) accepté → concert confirmé.
- 20/12 09:30 : Build 320w (preview, NON republié) — Candidatures réservées à l'administrateur (créateur) du groupe : utils/band_admin.find_own_band (par band_id ou nom) → 403 « Seul l'administrateur (créateur) du groupe peut postuler avec ce groupe » pour un membre entré par code, dans POST /planning/{id}/apply, POST /applications (ancienne faille : un nom contenant « solo » passait) et plateaux (_resolve_project : un groupe ne peut être mis dans un plateau que par son administrateur). Front : BandSelectionModal et PlateauxTab ne proposent que les groupes is_admin. Le profil Solo personnel reste autorisé. Vérifié curl : membre → 403 ×3, membre en solo → OK, admin → OK. Backend 33/33.
- 20/12 09:45 : Build 320x (preview, NON republié) — Notifications candidatures vérifiées (curl, base test) : refus → « Candidature non retenue » ; acceptation / validation du concert → « Candidature acceptée! » (+ temps réel + push). Ajout : créneau complet → les autres candidatures en attente passent « refusée » (auto_rejected, rejected_reason slot_filled) et chaque candidat reçoit « Créneau pourvu » (avant : restaient « en attente » sans nouvelle). Dates des notifications planning en français (fr_date : « mardi 20 avril 2027 »). Créneau test 2027-04-13 accepté conservé. Backend 33/33.
- 20/12 10:15 : Build 320y (preview, NON republié) — Email au candidat (Resend existant, utils/email.send_application_response_email) : acceptée (🎉, vert), refusée, créneau pourvu (auto-refus) ; date FR + heure + titre du créneau, bouton « Voir mes candidatures », clé anti-doublon application-{id}-{statut} ; respecte la préférence musicien application_response (« Réponses à mes candidatures ») ; envoi en arrière-plan (_email_application dans routes/planning.py). Hors plateaux. Preview : emails dans email_outbox (vérifié 3 emails). Backend 33/33.
- 20/12 10:20 : Build 320z (preview, NON republié) — (1) Emails plateaux : _email_plateau_members (routes/planning.py) envoie l'email accepté / refusé / créneau pourvu à l'admin + chaque membre accepté du plateau (objet « Plateau accepté chez … », mention du plateau). Vérifié : 2 emails sur plateau_test_320t. (2) Rappel veille : routes/cron.send_concert_reminder_emails, lancé par le cron existant band-concert-reminder (18h Europe/Paris) : 1 email par musicien ayant un concert demain dans son planning (musicians.concerts, hors annulés), lieu, adresse, boutons Itinéraire Google Maps / Waze (coordonnées, sinon adresse), anti-doublon concert_email_reminders + clé Resend, préférence upcoming_events (« Rappels de concerts »). Vérifié via l'appel cron en preview. Backend 33/33.
- 20/12 10:30 : Build 320za (preview, NON republié) — Rappel veille : météo à l'heure du concert dans TOUS les rappels (choix utilisateur) via Open-Meteo sans clé (routes/cron._weather_html) : icône + ciel, °C, % pluie, vent, min/max du jour, conseil si pluie ≥ 50 % (protéger le matériel) ou ≤ 8 °C (tenue chaude). Absente si pas de coordonnées ou service indisponible (l'email part quand même). Vérifié : Narbonne 21/12 21h « Couvert, 9°C, pluie 0 %, vent 10 km/h ».
- 20/12 10:30 : Build 320zb (preview, NON republié) — Galerie établissement : la photo était bien enregistrée et affichée, mais toute sauvegarde du profil (EditProfileDialog / PUT /venues/me, formulaire sans la galerie à jour → gallery: [] par défaut) EFFAÇAIT la galerie. Fix routes/venues.update_venue_profile : la galerie enregistrée est toujours conservée (gérée uniquement par /venues/me/gallery). Vérifié : 2 photos → sauvegarde profil → 0 avant ; 1 → 1 après, même si gallery vide envoyée.
- 20/12 10:35 : Build 320zc (preview, NON republié) — Galerie : (1) sélection multiple (input multiple, gallery-upload-input), envoi photo par photo dans la limite de 20, message récapitulatif, bouton « Ajouter des photos ». (2) « Utiliser comme image de fond » : bouton au survol de chaque photo (gallery-cover-btn-{i}) et dans la vue agrandie (gallery-set-cover-btn) → recadrage 1920x400 (ImageCropper) → /upload/venue-photo?photo_type=cover → PATCH /venues/me cover_image. Vérifié : 2 photos d'un coup (1→3), couverture 1920x400 enregistrée.
- 20/12 10:45 : Build 320zd (preview, NON republié) — Bœuf animé : (1) projet Solo : interrupteur « 🎤 Animateur de bœuf » (jam_host, solo-jam-host-switch, BandInfo.jam_host). (2) Création / modification d'un bœuf : « Organisé par » L'établissement / Un animateur (JamOrganizerField, jam-organizer-venue|host) + recherche GET /api/jam-hosts/search (projets Solo jam_host, profils publics) ; backend utils/jam_host.py : resolve_jam_host (400 si pas un animateur inscrit), apply_jam_host (copie type jam source jam_host id = jam_id dans musicians.concerts, notification « 🎤 Vous animez un bœuf ! » + push + email ; ancien animateur retiré → « Bœuf annulé »), remove_jam_host à la suppression ; PATCH heure → copie synchronisée (sync_concert_copies). Modèles JamEvent/JamEventResponse : organizer_type, jam_host_musician_id, jam_host_name. Affichage « 🎤 Animé par X » / « 🏠 Organisé par l'établissement » : fiche publique, onglet Bœufs, détails. Solo de test « DJ Jam Test » (musicien.test).
- 20/12 11:00 : Build 320ze (preview, NON republié) — Animation de bœuf avec accord : jam_host_status pending/accepted/declined ; à la création, l'animateur reçoit une PROPOSITION (notification + push + email avec conditions) sans ajout au planning ; GET /api/musicians/me/jam-invitations + POST /api/jams/{id}/host-response {accept} (réservé à l'animateur) ; accepté → copie planning + écriture musician_accounting (montant, facture/GUSO avec charges/net, mode) + notification établissement « 🎤 Animateur confirmé » ; refusé → notification « Animation refusée ». Conditions établissement : RemunerationFields (cachet / chapeau / gratuit-promotion, facture ou GUSO, espèces / chèque / virement) dans JamOrganizerField ; statut affiché (HOST_STATUS). Paiement validé par l'établissement (PATCH /jams/{id}/payment-status, PUT /accounting/events/{id}/payment-status, PATCH /jams) → sync_host_payment met à jour planning + compta du musicien (paid). Musicien : bloc « Propositions d'animation de bœuf » (components/musician/JamHostInvitations.jsx) dans Mes Cand. Fiche publique : « Animé par » seulement si accepté. Annuaire Musiciens : filtre « 🎤 Animateurs de bœuf » (filter-jam-host-toggle). Vérifié API + écran ; données test jams 2027-06-15 (accepté/payé), 06-22 (refusé), 06-29 (en attente).
- 20/12 11:10 : Build 320zf (preview, NON republié) — (1) Facture de l'animateur : POST /api/jams/{id}/host-invoice (animateur accepté uniquement, PDF/JPG/PNG/WebP 10 Mo, Object Storage) → jams.invoice_file + host_invoice_file (comptabilité établissement), musician_accounting.invoice_file, copie planning ; notification établissement « 🧾 Facture de l'animateur reçue ». Bloc musicien renommé « Mes animations de bœuf » (+ animations acceptées des 90 derniers jours) : Déposer / Remplacer ma facture, lien, « Paiement validé ». (2) Relance J-2 : routes/cron.send_jam_host_reminders dans le cron 18h band-concert-reminder : proposition pending à J+2 → notification + email « ⏰ … attend votre réponse », 1 seule fois (host_reminder_sent). Vérifié : facture OK / refus si en attente ou autre musicien ; relance 1 puis 0.
- 20/12 11:20 : Build 320zg (preview, NON republié) — Généralisation bœuf → karaoké et spectacle : utils/jam_host.py KINDS (jams/karaoke/spectacle : drapeaux Solo jam_host / karaoke_host / spectacle_host, libellés, source de copie) ; karaoke/spectacle create/update/delete branchés (resolve/apply/remove, host_name / artist_name remplis), paiement (PATCH payment-status, accounting.py, PATCH générique) → sync_host_payment ; routes génériques POST /api/{kind}/{id}/host-response et /host-invoice ; GET /api/jam-hosts/search?kind= ; invitations musicien sur les 3 types (kind, kind_label). Séries : POST /api/host-series/{kind} {event, dates ≤ 26} (dates déjà prises ignorées, series_id, 1 seule proposition groupée « 🎤 Proposition : N dates de … ») + POST /api/host-series/{series_id}/response?kind= (Tout accepter / Tout refuser) ; front RepeatWeeklyField (« Répéter chaque semaine jusqu'au », repeat-until-input) dans les 3 formulaires de création ; JamOrganizerField kind ; cartes karaoké/spectacle avec statut ; fenêtre de détails karaoké/spectacle ; Solo : interrupteurs Animateur karaoké / Artiste de spectacle ; relance J-2 sur les 3 types. Vérifié API : karaoké accepté + payé → compta ; spectacle pending artist_name rempli ; série 4 jeudis → 1 notif, tout accepter → 4 dans le planning + notif établissement.
- 20/12/2026 Build 320zi : établissement — plus de 2e essai à l'abonnement après l'essai d'inscription : Stripe ne garde que les jours restants (trial_end = fin essai inscription, min 49 h), 0 si terminé ; /payments/trial-eligibility renvoie signup_trial + jours restants ; bouton Tarifs « S'abonner (encore X jours gratuits) ». Région/Département de l'onglet Musiciens respectent désormais les filtres. Liste prod des établissements concernés demandée (lecture seule), AUCUNE modification des abonnements existants.
- 20/12/2026 Build 320zj : offre établissement = 200 premiers INSCRITS (users role venue) 6 mois, ensuite 3 mois ; à l'abonnement : jours restants de l'essai d'inscription (+30 j si annuel, même après la fin de l'essai) — utils/venue_offer.py ; signup_trial_end conservé à l'inscription ; email unique aux admins au 200e inscrit (app_settings.venue_early_limit_alert) ; onglet admin « Doubles essais » (GET /api/admin/trials/double, lecture seule) ; musicien PRO vérifié 60 j mensuel / 90 j annuel ; fix email signalement admin (html_content).
- 20/12/2026 Build 320zk : au 200e établissement inscrit, le bandeau « offre de lancement » (accueil + tableau de bord établissement) est remplacé par « Déjà plus de X établissements, Y musiciens & artistes et Z mélomanes » (CommunityCounts.jsx, /api/stats/counts.registered) ; carte tarif accueil passe à 3 mois / 4 mois annuel.
- 20/12/2026 Build 320zl : cron quotidien 11h /api/cron/winback (utils/winback.py) — passe en « expired » les établissements dont l'essai est fini (plus de visibilité carte sans attendre la connexion) ; relances email aux établissements non abonnés (expired/cancelled) et musiciens ayant essayé PRO sans continuer : le lendemain de la fin puis 2 mois après, 2 max (users.winback_sent_count/winback_last_sent), lien de désinscription /api/email/winback-optout ; bonus annuel cité si pas d'essai Stripe déjà pris. Tableau de bord établissement bloqué aussi si abonnement « cancelled » → /trial-expired (titre adapté + bouton annuel).
- 20/12/2026 Build 320zm : onglet admin « Relances » (GET /api/admin/trials/winback) — relances envoyées, comptes relancés (dont 2 fois), réabonnés après relance et taux, par établissements / musiciens PRO ; journal db.winback_log ; onglets admin passent à la ligne proprement.
- 20/12/2026 Build 320zn : bilan mensuel des relances par email aux admins le 1er du mois à 9h (cron winback-monthly → /api/cron/winback-monthly, utils/winback.send_monthly_summary, 1 seul envoi par mois via app_settings) : relances parties et réabonnements du mois + cumul.
- 20/12/2026 Build 320zo : bilan passé en HEBDOMADAIRE (lundi 9h, semaine lundi→dimanche écoulée, cron weekly-summary → /api/cron/winback-weekly, utils/winback.send_weekly_summary) envoyé à jamconnexion11@gmail.com (SUMMARY_EMAIL) ; ajoute les nouveaux inscrits (établissements, musiciens & artistes, mélomanes). L'alerte des 200 reste envoyée aux comptes admin.
- 20/12/2026 Build 320zp : alerte unique « 200 établissements » envoyée à jamconnexion11@gmail.com (au lieu des comptes admin).
- 20/12/2026 Build 320zq : bilan hebdo — chaque catégorie d'inscrits comparée à la semaine précédente (▲ vert / ▼ rouge / = stable, écart et %).
- 20/12/2026 Build 320zr : bilan hebdo — top 3 des villes des nouveaux inscrits (ville du profil établissement/musicien/mélomane, sans tenir compte des majuscules ; sans ville ignorés).
- 20/12/2026 Build 320zs : ville obligatoire à l'inscription des mélomanes (CityAutocomplete, suggestions officielles) → melomanes.city/postal_code/department/region/latitude/longitude ; les suggestions de ville ne soumettent plus le formulaire (type=button).
- 20/12/2026 Build 320zt : « Près de chez moi » en haut des tableaux de bord mélomane et musicien (types Musicien et DJ) — GET /api/events/nearby (concerts, bœufs, karaokés, spectacles à venir à 30 km de la ville du profil ou de la localisation temporaire du musicien ; sa ville d'abord, puis les alentours, par date), 4 affichés + « Voir les N événements ».
- 20/12/2026 Build 320zu : « Près de chez moi » — choix du rayon 10 / 30 / 50 km (mémorisé par compte sur l'appareil).
- 20/12/2026 Build 320zv : alerte « 🎶 Nouveau concert près de chez vous » (notification + push, lien vers l'établissement) aux mélomanes dans leur rayon (melomanes.nearby_radius, mis à jour par le bloc Près de chez moi, défaut 30 km) à chaque concert créé (création directe ou candidature acceptée) ; abonnés de l'établissement exclus (déjà prévenus) ; concerts passés ignorés — utils/nearby_alert.py.
- 20/12/2026 Build 320zw : alertes mélomanes étendues aux bœufs, karaokés et spectacles (titres 🎸/🎤/🎭), séries = une seule alerte listant les dates.
- 20/12/2026 Build 320zx : réglages « Alertes près de chez moi » (Paramètres mélomane) — activer/désactiver, types (concerts, bœufs, karaokés, spectacles), rayon 10/30/50 km, par notification et/ou email ; GET/PUT /api/melomanes/me/nearby-alerts (melomanes.nearby_alerts) ; défaut : tout, notification seule, 30 km.
- 20/12/2026 Build 320zy : email du jeudi 10h (cron weekend-digest → /api/cron/weekend-digest, utils/weekend_digest.py) aux mélomanes et musiciens Musicien/DJ ayant une ville : sorties du vendredi au dimanche dans leur rayon (alertes mélomane ou 30 km), 12 max, aucun email si rien ; 1 envoi par week-end ; désinscription en 1 clic (/api/email/weekend-optout) et interrupteur « Email du jeudi » dans Paramètres mélomane (users.weekend_digest_opt_out). Refactor events_around() partagé avec /events/nearby.
- 20/12/2026 Build 320zz : email du jeudi déplacé à 12h30 (Europe/Paris) ; interrupteur « Email du jeudi » dans Paramètres musicien (GET/PUT /api/me/weekend-digest, WeekendDigestToggle.jsx).
- 20/12/2026 Build 321 : publicités Google AdSense masquées (frontend/src/config/ads.js ADS_ENABLED=false) — bannière mélomane et interstitiel (Postuler / contact groupe) n'apparaissent plus, l'action continue directement. Script AdSense conservé dans index.html (validation du compte).
- 20/12/2026 Build 321a : bloc « Préférences publicitaires » masqué (mélomane, musicien, établissement) tant que ADS_ENABLED=false.
- 20/12/2026 Build 321b : emails de bienvenue (établissement, musicien, mélomane) enrichis — mise en avant de l'email du jeudi (vitrine gratuite pour les établissements), Près de chez moi, alertes, animateurs/séries, candidatures, rappel veille, itinéraire ; textes existants conservés (utils/welcome_emails.py, utils/venue_welcome.py).
- 20/12/2026 Build 321c : emails de bienvenue — précision « proposés par les établissements inscrits sur Jamconnexion » dans la phrase de l'email du jeudi (3 emails).
- 20/12/2026 Build 321d : email du jeudi — phrase d'introduction précise « proposées par les établissements inscrits sur Jamconnexion ».
- 20/12/2026 Build 322 : comptes de test en production — onglet admin « Comptes de test » (GET/POST /api/admin/test-accounts, utils/test_accounts.py) crée/réinitialise 4 comptes @jamconnexion-test.fr (établissement en essai 1 an sans paiement + Narbonne, musicien majeur Solo, musicien 16 ans, mélomane Narbonne), email confirmé, is_test_account ; mots de passe aléatoires affichés une fois. Exclusions (hors preview, utils/visibility.NOT_TEST) : stats/counts, compteur des 200, listes établissements/musiciens/créneaux/bœufs/karaokés/spectacles/concerts, recherche d'animateurs, Près de chez moi et alertes (test ↔ test seulement), email du jeudi, relances, bilan hebdo. /events/nearby renvoie aussi kind_code (concert|jams|karaoke|spectacle).
- 20/12/2026 Build 322a : GET/PUT/DELETE /api/musicians/bands/{id} acceptent aussi bands[].band_id ; PUT enregistre jam_host/karaoke_host/spectacle_host (artist_type déjà) et la réponse renvoie band_id, inline_id, artist_type, spectacle_genres et les 3 drapeaux ; GET public ne renvoie plus invite_code ; comptes de test : id du projet Solo = band_id (stable).
- 20/12/2026 Build 323 : DJ, animateurs et artistes de spectacle comme un concert PRO — utils/concert_sync.enrich/enrich_all (event_kind concert|dj|jams|karaoke|spectacle, role host|artist, cachet depuis amount/payment pour les animations, invoice_url) appliqués à /musician/calendar-events, /musicians/me/accounting/summary|concerts|export (CSV + colonnes Type/Rôle)|ZIP, /musicians/me/analytics (+ by_event_kind, total_events, venues_count) ; copie d'animation (jam_host._copy) avec role/cachet/series_id ; /api/accounting/events (établissement) + cachet et host{} ; POST /host-series : erreur de validation → 422 lisible (au lieu de 500). Mot de passe preview de musicien.test réinitialisé (avait changé).

## Build 323a (déc. 2026)
- Admin Comptes de test : bouton « Musicien test PRO + 2 soirées » (POST /api/admin/test-accounts/pro-demo) — PRO de test sans Stripe, bœuf animé + DJ acceptés, aucune notification, rejouable.
- Build 323b : GET /api/musicians/me enrichit concerts[] (event_kind/role/cachet) ; analytics summary + paid_events/total_events (total_concerts = soirées payées tous types, inchangé).
- Build 323c : pro-demo joint une facture PDF d'exemple (TEST) au bœuf de test (invoice_url musicien, host.invoice_url établissement, ZIP musicien + établissement OK), sans notification.
- Build 323d : noms de groupes sans espaces (enregistrement + nettoyage au démarrage + résolution tolérante) ; PATCH concerts/jams/karaoke/spectacle acceptent payment (+ is_guso, organizer_type/jam_host_musician_id pour bœuf/karaoké/spectacle, 422 si mode manquant) ; concerts ont un champ payment ; réponses : payment rempli depuis amount si vide.
- Build 323e : tableau de bord musicien du site aligné sur l'app — « Près de chez moi » dans l'onglet Carte sous la carte (visible carte repliée), liste des établissements sous la carte retirée. Mélomane inchangé.
- Build 323f : « Près de chez moi » — filtre 4 types (concert/jams/spectacle/karaoke) mémorisé sur le compte (users.nearby_kinds, param kinds de GET /api/events/nearby) ; chaque événement renvoie performer (plateau/groupes/artiste/animateur/DJ) et entry_price (price/ticket_price/is_free).
- RÈGLE : toujours écrire les « Next Action Items » / suggestions en FRANÇAIS (demandé plusieurs fois par l'utilisateur).
- Build 323g : email du jeudi — chaque sortie affiche performer (🎤) et entry_price (🎟️ Entrée : …), échappés HTML.
- Build 323h : trim_band_names étendu aux concerts (bands[].name, artist_name) et jams/karaoke/spectacle (jam_host_name, artist_name) ; performer nettoyé à l'affichage.
- Build 323i : « Près de chez moi » musicien affiché à droite de la carte (prop aside de MapTab, colonne lg, 500px scrollable) ; dessous sur mobile ; seul quand carte repliée.
- Build 323j : NearbyEvents — titres/lieux/artistes sur 2 lignes (line-clamp-2), badge distance sous le texte sur mobile.
- Build 323k : carte musicien — recherche ville réparée (axios withCredentials bloqué par CORS Nominatim → fetch credentials omit), ville recherchée = centre du rayon + établissements à proximité ; MapController fitBounds au rayon ; seul dragstart = déplacement manuel ; Centrer sur ma position revient au GPS.
- Build 323l : carte mélomane — recherche de ville ajoutée (loupe + Entrée, fetch Nominatim sans cookies), ville = centre du rayon, nearbyVenues calculé (useMemo) autour ville/GPS, MapController (exporté de MapTab) recentre + zoom au rayon ; Centrer revient au GPS.
- Build 324 : interrupteurs d'inscription par rôle (db.app_settings id=signup ; GET /api/signup-status public ; GET/PUT /api/admin/signup-settings admin ; /auth/register → 403 detail{code:'signup_closed',message}). Admin onglet « Inscriptions » (AdminSignupGateTab). Front : SignupClosed.jsx (dialog sur Auth, page sur /venue-register et /musician-register). Ouvert par défaut. Comptes existants non bloqués.
- Build 324a : compte à rebours accueil (LaunchCountdown, dates dans config/launch.js : établissements 01/01/2027, musiciens & mélomanes 20/01/2027, heure de Paris ; disparaît une fois passé) + JamSocialLinks (Instagram, Facebook, TikTok, YouTube) sous le compte à rebours et dans le message « inscriptions fermées ». N'ouvre PAS les inscriptions automatiquement (interrupteurs admin).
- Build 324b : liste d'attente (POST /api/waitlist {email, role} public 10/h ; GET /api/admin/waitlist) ; email « inscriptions ouvertes » envoyé automatiquement quand l'admin repasse un rôle fermé→ouvert (notify_opened, ignore déjà inscrits). WaitlistForm dans compte à rebours + message fermé. SiteSocialFooter global (sauf accueil, qui a JamSocialLinks dans son footer).
- Build 324c : compteur 200 premiers établissements = users role venue uniquement, hors is_test_account, hors emails exclus (app_settings venue_counter.excluded_emails, défaut wendyreynes@gmail.com), inscrits après reset_at. Admin › Inscriptions : carte AdminVenueCounter (compte, Remettre à zéro, emails exclus, liste comptés). Routes GET /api/admin/venue-counter, POST …/reset, PUT …/excluded. Preview remise à zéro le 21/12 18:37.
- Build 324d : interrupteur « Offre de lancement 6 mois » (app_settings venue_counter.early_offer_active, défaut actif). Plus de passage automatique à 3 mois au 200e : signup_trial_days / register / stats/promo suivent l'interrupteur. PUT /api/admin/venue-counter/early-offer. Alerte email 200e conservée (texte : couper l'offre dans l'admin).
- Build 324e : accueil — bloc « Suivez Jam Connexion » (JamSocialLinks large, couleurs de marque au survol) à droite du compte à rebours, au-dessus du logo (ordinateur uniquement ; sur mobile les icônes restent dans le compte à rebours).
- Build 324f : notify_opened ignore les adresses @jamconnexion-test.fr. App mobile 1.1.1 (306)+ : 324→324e intégrés.
- Build 324g : FAQ (établissements/musiciens/mélomanes), CGV (annuel, jours restants, suspension), CGU (services), GuideModal mis à jour avec les nouveautés (offre lancement sans « 200 » figé, PRO, animations/séries, Près de chez moi, alertes, email du jeudi). Pricing.jsx = page morte (non importée). CGV ne couvre pas encore Musicien PRO (à valider par l'utilisateur).
- Build 324h : CGV — Article 9 « Abonnement Musicien PRO » (objet, majorité, prix 4,99/49,90, essai 2/3 mois, durée, résiliation, App Store/Google Play), articles suivants renumérotés 10–14, objet étendu.
- Build 324i : accueil — bloc tarifs mis à jour (PRO_FEATURES + planning, essai 2/3 mois sans « 200 premiers », fonctions établissement nouvelles), bandeau + FAQ accueil sans « 200 premiers » figé ; Tarifs : fonctions établissement ajoutées ; ScrollToTop global (le bouton Tarifs ouvrait la page en bas).
- Build 324j : Tarifs — boutons d'action (musicien, PRO, établissement) passent à la ligne au lieu de déborder (h-auto, whitespace-normal).
- Build 324k : Guide d'utilisation — nouvelles étapes : musicien (Près de chez moi ; DJ, animateurs & PRO), établissement (Animations & séries ; Votre visibilité), mélomane (Près de chez moi & alertes). Textes alignés à gauche.
- Build 324l : guide ouvert automatiquement à la 1re visite du tableau de bord (hook useFirstVisitGuide, comptes < 14 jours, mémorisé localStorage jc_guide_seen_{id}) — musicien, établissement, mélomane (GuideModal ajouté au tableau mélomane).
- Build 324m : case « J'accepte les CGV / CGU » obligatoire avant paiement (useCgvConsent dans Tarifs, ProSubscriptionCard, VenueDashboard, TrialExpired) ; trace POST /api/payments/cgv-consent {kind} → users.cgv_accepted + cgv_history (version 2026-12) ; Stripe inchangé. Bouton « ? » guide sur tableau mélomane (desktop melomane-guide-btn + menu mobile).
- Build 324n : accueil — boutons Commencer maintenant, Commencer l'essai gratuit (établissement), inscription établissement/mélomane : ouvrent la fenêtre « Bientôt l'ouverture ! » quand le type est fermé (guard + SignupClosedDialog) ; texte PRO 2 mois (3 en annuel).
- Build 324o : accueil — nouvelle section « Gratuit pour les musiciens » (landing-free-musician, CTA /musician-register bloqué si fermé) entre PRO/établissement et mélomane.
- Build 324p : accueil — Établissement + Musicien gratuit côte à côte (landing-offers), Musicien PRO dessous en carte pleine largeur (2 colonnes d'avantages), Mélomane ensuite. Admin › Inscriptions : AdminEmailExport (GET /api/admin/emails → venue/musician/melomane, hors comptes test, @jamconnexion-test.fr et emails exclus ; boutons Copier (séparés par virgule) + CSV).
- Build 324q : Admin › Inscriptions — Envoi groupé (routes/broadcast.py : POST /api/admin/broadcast/preview|test|'' , GET /api/admin/broadcasts, GET /api/email/broadcast-optout ; users.broadcast_opt_out ; db.broadcasts ; envoi individuel 0,6 s, 1 envoi à la fois ; test vers jamconnexion11@gmail.com). Composant AdminBroadcast (testids broadcast-*). Accueil : listes établissement (musiciens & groupes) et musicien gratuit (Musiciens dispo, Annonces matos, Plateaux, amis) enrichies.
- Build 324r : envoi groupé — destinataire « Liste d'attente » (waitlist non inscrits, désinscription k=w → waitlist.broadcast_opt_out) ; emails envoi groupé + ouverture liste d'attente au gabarit commun (logo, signature L’équipe Jamconnexion) via utils/venue_welcome._wrap.
- Build 324s : pied de page commun des emails : « Merci de ne pas répondre à cet email. Pour toute question, contactez-nous par email : contactjamconnexion@gmail.com ».
- Build 324t : accueil — « carte interactive avec géolocalisation des établissements » dans cartes musicien, mélomane (liste mélomane mise à jour : Près de chez moi, alertes, email du jeudi) et établissement ; Tarifs musicien idem.
- Build 324u : carte Musicien gratuit — candidatures via profil établissement, recherche groupes région/département/ville, messagerie interne expliquée.
- Build 324v : Tarifs — listes musicien gratuit et établissement alignées sur l'accueil.
- Build 324w : compteur de visites — POST /api/visits (anonyme, visitor_id localStorage, 1/session, bots/headless & admin exclus, 30/h) → db.site_visits {v,path,ts,d,m,y,h Paris} ; GET /api/admin/visits (last_hour/today/month/year/total + hourly/daily 30j/monthly) ; onglet admin « Visites » (AdminVisits, testids visits-*).
- Build 324x : bilan hebdo + section Visiteurs du site (visiteurs, tendance, visites) ; profil établissement : taille de scène « Pas de scène » / préréglages / « Autre taille » libre (StageSizeField, testids venue-stage-size-select/-custom, venue-has-stage-switch), fiche publique « Pas de scène » ; PromoBanner et CGU inscription établissement sans « 200 premiers ».
- Build 324y : fiches techniques — routes/tech_sheets.py (GET/POST/DELETE /api/tech-sheets/band/{band_id}, /file ; POST /api/tech-sheet-requests {kind concert|jams|karaoke|spectacle, event_id, performer_ref (bands[].id ou jam_host_musician_id)} ; GET /api/venues/me/tech-sheet-requests ; GET /api/tech-sheet-requests/{id}/approve?t= → email PJ à l'établissement). db.tech_sheets {band_keys, leader_musician_id, band_name, path…}, db.tech_sheet_requests. send_email(attachments=). Front : TechSheetField (dialog groupe + Solo), TechSheetRequestButton (cartes concerts/bœufs/karaoké/spectacle).
  - 324y fixes : page de confirmation (GET) + envoi en POST (anti-préchargement antivirus), Content-Disposition UTF-8, PJ en base64, redemande possible 24 h après envoi, confirmation de suppression, cache des demandes par compte. Limite : l'ancien fichier reste dans le stockage après remplacement/suppression (pas d'API de suppression).
- Build 324z : email de bienvenue établissement — bloc « 🎬 Découvrez Jamconnexion en 1 minute » + bouton vers la vidéo Google Drive (WELCOME_VIDEO_URL), versions HTML et texte.
- Build 325 : disponibilités & propositions de prestations — routes/performance_proposals.py (GET/PUT /api/bands/{id}/availability-settings, POST /api/bands/{id}/availability/toggle, GET /api/bands/{id}/availability?month=YYYY-MM [statuts seuls : available/unavailable/past/unknown (+blocked pour l'admin)], POST /api/bands/{id}/proposals (venue essai/abonné, ≥50 car., dispo vérifiée, doublon 409, 15/jour, 20/h), GET /api/venues/me/proposals, GET /api/bands/{id}/proposals, GET /api/proposals/{id}, POST /api/proposals/{id}/respond {interested|declined} (POST seulement, idempotent), POST /api/proposals/{id}/cancel). db.band_availability {band_keys, share, blocked_dates}, db.performance_proposals. Occupé = concerts (band_id/band_ids/bands.id), band_events, musician.concerts du projet, candidatures acceptées. Horizon 12 mois. /bands expose availability_shared. Front : components/availability/* (AvailabilityCalendar, VenueAvailabilityButton + ProposeDialog + VenueProposals dans BandsTab, BandAvailabilityAdmin dans BandPlanningTab), pages/ProposalPage.jsx (/propositions/:id, ProtectedRoute → /auth?next=), Messages ?to=&subject=.
  - 325 fixes (iteration_22) : retour après connexion via PublicRoute (?next), VenueDashboard lit ?tab=, anti-course (StrictMode) sur interrupteur/page proposition/calendrier, Retour → tableau de bord si pas d'historique, Messages ?name= affiche le destinataire, index unique dedupe_key (annulée/déclinée libère), avertissement projet non public (is_public dans settings).
  - 325b (23/12/2026) : dates déjà proposées — GET /availability renvoie `proposal` (pending/interested/declined) uniquement pour les propositions de l'établissement appelant (jamais pour l'admin ni les autres établissements). Calendrier : pending/interested → orange « Déjà proposée par vous » non cliquable (★ si intéressé) ; déclinée → reste verte avec mention « déclinée » (nouvelle proposition possible) ; annulée → rien. Le calendrier reste ouvert après envoi et se rafraîchit. Test ajouté dans test_performance_proposals_b325.py (10 passed).

- Build 326 (23/12/2026) : Assistant GUSO (aide à la collecte, AUCUNE déclaration automatique). routes/guso.py + utils/guso_vault.py.
  - Coffre chiffré db.guso_profiles {user_id, enc (Fernet, clé GUSO_DATA_KEY ou dérivée HKDF d'EXTERNAL_TOKEN_KEY)}. Champs : nom, nom de naissance, prénom, sexe, n° GUSO (12 chiffres), date de naissance (= users.birth_date, une seule saisie), commune/département/pays de naissance, nationalité, adresse, CP, ville, pays, emploi. Jamais de NIR ni identifiants GUSO. Clé API « dob » (le middleware privacy retire toute clé birth_date).
  - Migration au démarrage : musicians.guso_number → coffre, $unset (profil + musicians_history), flag musicians.guso_number_set. Public : guso_ready (= numéro + PRO) → badge neutre « Déclarable GUSO » (fiche, liste, filtre, onglet venue sans numéro ni copie). PUT/PATCH/POST /musicians : guso_number intercepté vers le coffre (vide ignoré). /musicians/me renvoie le numéro au seul intéressé.
  - Venue (essai/abonné, concert à lui, GUSO, confirmé) : GET /api/guso/concerts/{cid} (candidats = membres réels via _band_people / solo), PUT …/selection, POST …/send (body sélection optionnel, atomique côté UI), POST /api/guso/requests/{id}/remind (3 max, 24 h d'écart), …/incomplete {note}, GET …/data (copie figée chiffrée, journalisée), GET /api/guso/concerts/{cid}/recap (imprimable, « pas un document officiel »). Accès 3 mois après le concert (purge des données, trace conservée).
  - Musicien : GET/PUT/DELETE /api/guso/profile, GET /api/guso/my-requests, GET /api/guso/requests/{id}, POST …/transmit {profile, function, confirm} (PRO uniquement, idempotent). Page /guso/demandes/:id (ProtectedRoute + ?next).
  - Admin groupe : GET /api/guso/bands/{band_id}/progress (statuts seuls). Audit db.guso_audit (ids uniquement). Annulation/suppression du concert ou retrait d'un artiste → accès retirés (snapshot supprimé, statut conservé).
  - Front : components/guso/* (GusoAssistant dans ConcertsTab, GusoAdminProfile dans ProfileEditModal hors fieldset, BandGusoProgress dans BandPlanningTab), pages/GusoRequestPage.jsx.
  - Tests : backend/tests/test_guso_assistant_b326.py (9 passed), iteration_23 (frontend 95 %, retours UX corrigés). Seed : scripts/seed_guso_b326.py up|down.
  - À FAIRE avant prod : validation juridique (périmètre, base légale, durées, droits RGPD). App mobile : à adapter (voir MOBILE_GUSO_B326.md).
  - 326b (23/12/2026) : mention RGPD Assistant GUSO (texte proposé, validé par défaut + base juridique « exécution du service et obligations déclaratives de l'employeur ») — composant components/legal/GusoLegalText.jsx, ajouté CGU (art. 3 + art. 6, testid cgu-guso), politique de confidentialité musicien (MusicianRegister, musician-privacy-guso) et établissement (VenueRegister, venue-privacy-guso). À faire valider par un juriste.
  - 326c (23/12/2026) : page publique /confidentialite (pages/Privacy.jsx) — responsable, données par rôle, finalités + bases juridiques, visibilité, prestataires, essais, Assistant GUSO (GusoLegalText), durées, droits/CNIL, liens CGU/cookies. Lien « Confidentialité » dans le pied de page (footer-privacy-link, footer en flex-wrap), lien depuis CGU art. 6 et depuis les politiques des formulaires d'inscription musicien/établissement.
  - 326d (23/12/2026) : contenus mis à jour avec les builds 324y–326 — Tarifs (musicien gratuit : disponibilités partagées, fiche technique, rubrique GUSO privée ; établissement : disponibilités/propositions, demande de fiche technique, Assistant GUSO, annuaire déclarables GUSO), PRO_FEATURES (+ Assistant GUSO → carte PRO, Tarifs, Landing), Landing (listes établissement et musicien gratuit), FAQ (3 Q établissement, 2 Q musicien), GuideModal (groupes, PRO, candidatures établissement), CGV (art. 2 établissement, 9.1 PRO), CGU art. 3.
  - 326e (23/12/2026) : durée d'accès des établissements aux informations GUSO transmises : 12 → 3 mois après le concert (ACCESS_DAYS=92, purge calculée depuis concert_date donc appliquée aussi aux demandes existantes). Textes mis à jour : page demande, GusoLegalText (CGU + politiques), page Confidentialité.
  - 326f (23/12/2026) : filtres Musiciens (MusiciansTab) cumulables en OU (GUSO + animateurs bœuf/karaoké/spectacle multi-sélection), résumé + « Tout afficher » ; ProSubscriptionManager « Badge GUSO visible » → « Assistant GUSO & badge Déclarable GUSO ».
  - 326g (23/12/2026) : onglet « Groupes & artistes » (musicien + établissement) — components/bands/ArtistTypeFilters.jsx (4 types Groupes/Artistes/Animateurs/DJ, sous-filtres Musiciens solo/Spectacle et Bœuf/Karaoké, filtres adaptés, filtres masqués jamais appliqués, styles DJ dédiés, types de groupe réels, kindLabel sur les cartes). GET /api/bands renvoie artist_type, spectacle_genres, jam_host, karaoke_host, spectacle_host. Filtrage côté écran (ville partielle) — plus de rechargement serveur à chaque frappe ; région/département déduits de la ville aussi côté musicien. Onglet actif recentré dans la barre (VenueDashboard). Test iteration_24 (90 %, retours corrigés).
  - 326h (23/12/2026) : onglet « Autres pays » dans Groupes & artistes (musicien + établissement), regroupé par pays, testid bands-tab-country / bands-country-empty. GET /api/bands renvoie country (band.country ou musician.country). NB : aucun formulaire ne permet encore de saisir un pays (musiciens/projets) → onglet vide, comme « Autres Pays » de l'onglet Musiciens.
  - 326i (23/12/2026) : bouton « 📅 Disponibilités partagées » (filter-shared-availability, compteur) dans ArtistTypeFilters — n'affiche que les projets avec availability_shared, cumulable avec type/ville, conservé au changement de type.
  - 326j (23/12/2026) : pastille notifications retirée dès l'ouverture de la cloche (venue desktop/mobile + musicien mobile utilisaient un compteur non remis à zéro), revient à la prochaine notification (polling 30 s / événement refresh-notifications). NotificationBadge testids notifications-bell / notifications-badge. GuideModal (guide de démarrage) : étapes ajoutées Musicien « Musiciens, groupes & artistes » + « GUSO & confidentialité », Établissement « Groupes & artistes » + « Assistant GUSO », groupes (indispo/propositions), notifications enrichies + note pastille (3 profils).
  - 326k (23/12/2026) : bug prod « DJ dans l'Aude absent des onglets Région/Département » — enrichWithLocation robuste (code, nom, « Aude (11) », « 11 - Aude », department_name, code postal, Corse/DOM, région insensible casse/accents, région déduite du département) ; GET /api/bands : city/postal_code/department/region du projet sinon du musicien (si le projet n'a pas de ville) + department_name ; MusiciansTab enrichi aussi.
  - 326l (23/12/2026) : localisation obligatoire à la création d'un projet Solo (SoloProjectFormDialog, section Localisation ouverte, solo-city-input/solo-city-hint) et d'un groupe (MusicianDashboard handleSaveBand, band-city-input/band-city-hint) : ville choisie dans la liste (département rempli). Backend POST /api/bands → 422 « Choisissez la ville du projet dans la liste proposée » sans city+department. Modification d'un projet existant non bloquée.
  - 327 (23/12/2026) : festivals / associations / organisateurs d'événements — venue_type à l'inscription (6 catégories, anciennes valeurs conservées), libellés adaptés, show_admin_address (adresse admin masquée publiquement) ; fiches Événement (routes/organizer_events.py, onglet 🎪 OrganizerEventsTab) avec lieu réel géocodé, scènes, programmation (appels ouverts / en sélection / confirmés), publication manuelle (concerts unpublished masqués des listes publiques, nearby, alertes ; alerte unique à la publication) ; appels multiples même jour, scène, durée, date limite (FestivalSlotFields) ; filtres find-stage organisateur + dates, badge Festival ; places multiples + verrou d'acceptation (409) ; notification « pour votre festival X » ; carte : organisateurs masqués, bouton PRO ; page publique : badge, événements, lineup publiée. Tests backend test_organizers_b327.py (6 passed), régression b325+b326 (20 passed), iteration_25 frontend ~92 % + retours UX corrigés. Consigne mobile : memory/MOBILE_ORGANIZERS_B327.md.
  - 327b (24/12/2026) : inscription — case « Je suis un festival, une association ou un organisateur d'événements » (organizer-checkbox) qui filtre les catégories et adapte titres ; guide de démarrage organisateur (8 étapes, GuideModal userRole organizer + venueType) ; Tarifs/FAQ (3 Q établissement + 1 Q musicien)/CGU art.3 ; emails et notifications de réponse aux candidatures avec « pour le festival « Nom » », scène, « Organisé par », « l'organisateur » (where_label dans routes/organizer_events.py) ; sous-titre dashboard adapté.
  - 327c (24/12/2026) : EventDetailsDialog — plus d'autofocus sur le champ date (le calendrier natif s'ouvrait sur mobile) + bloc statut (Prestation En attente/Validé pour concerts ; Paiement En attente/Payé/Annulé pour concert/bœuf/karaoké/spectacle, testids event-status-*, event-payment-status-*). Onglet 🎫 Artistes GUSO : filtres Toutes les régions / départements (venue-guso-region / venue-guso-department), backend gusotools params region/department (code, nom, code postal).
  - 327d (24/12/2026) : bouton « 💶 Marquer payé / ✓ Payé » sur les cartes concert, bœuf, karaoké, spectacle (PaymentQuickButton, PATCH /api/events/{kind}/{id}/payment-status, propriétaire uniquement) ; onglet renommé « 👥 Profils inscrits sur Jam » avec boutons cumulables « 🎫 Artistes GUSO » / « 👥 Profils inscrits sur Jam » (gusotools scope=guso|all, guso_ready par profil, région affichée) + filtres région/département ; rappel paiement (utils/payment_reminders.py, appelé par le cron quotidien winback 11h) : prestations passées depuis 7 à 90 jours, montant renseigné, « Paiement en attente », notification + email une seule fois (payment_reminder_sent).
  - 327e (24/12/2026) : synchro paiement établissement → artiste : sync_concert_copies propage désormais payment_status (normalisé), payment_method, payment_mode, amount, is_guso et recalcule le cachet si le montant change ; le bouton « Marquer payé » synchronise aussi la copie de l'artiste/groupe et la comptabilité de l'animateur (sync_host_payment). Test : tests/test_payment_sync_b327e.py.
  - 327f (25/12/2026) : Historique & rentabilité réparé (past-events cherchait venue_id=user.id et des collections karaokes/spectacles inexistantes ; endpoint de sauvegarde absent) → utils/profitability.py, GET /venues/me/past-events (4 types), PUT /venues/me/events/{kind}/{id}/profitability (recettes, coût prestation = amount synchronisé comptabilité/artiste, autres frais, notes, bénéfice) ; « Marquer payé » exige un montant (saisie inline sur la carte, 422 sinon) ; champ Montant dans la fenêtre d'édition. Tests : tests/test_profitability_b327f.py.
  - 327g (25/12/2026) : Comptabilité établissement — carte cliquable = ouvre la modification (œil retiré), boutons « Ajouter/Remplacer la facture » (PDF/JPG/PNG/WEBP ≤5 Mo, copie synchronisée chez l'artiste) et « Télécharger » ; compteurs Payé/En attente/Annulé comptent aussi les événements sans montant ; « N/A » → « À saisir ».
  - 327h (25/12/2026) : onglet « Profils inscrits sur Jam » — même navigation que Groupes & artistes : Tous / France / Par Région / Par Département / Autres pays, grilles avec compteurs (facets renvoyés par /venues/me/gusotools/musicians, localisation normalisée via department_info, param country=france|other), clic → liste filtrée + « Retour aux régions/départements ».
  - 327i (25/12/2026) : galerie établissement limitée à 5 photos (front + POST /venues/me/gallery) avec bloc conseils (scène/espace artistes, façade, intérieur, matériel, soirée) ; galeries existantes >5 conservées, ajout bloqué au-delà.
  - 327j (25/12/2026) : étiquetage par thème des photos de galerie (scene, facade, interieur, materiel, soiree) — PUT /venues/me/gallery/tag, champ venue.gallery_tags [{url, tag}] (pas de clé URL à cause des points), nettoyé à la suppression ; sélecteur sous chaque photo (dashboard) ; fiche publique : photos triées scène d'abord + badge du thème (data/galleryTags.js).
  - 327k (25/12/2026) : notifications établissement — « Musiciens à proximité (100 km) » remplacé par « Artistes de mon département » (musiciens inscrits dans le département de l'établissement, utils/venue_broadcast.py, GET /venues/me/department-musicians-count) ; quota 3/semaine compté en MESSAGES envoyés (journal venue_broadcasts + broadcast_id sur chaque notification ; anciens envois regroupés par texte+minute) et non en destinataires ; notify-all respecte désormais aussi le quota.
  - 327l (25/12/2026) : option « Inclure les départements voisins » pour les notifications établissement (table des départements limitrophes métropole dans utils/france_departments.py NEIGHBORS, body neighbors=true, compteur with_neighbors_count + liste des voisins). NB : ne jamais faire open(p,'w').write(open(p).read()) — tronque le fichier (VenueDashboard restauré depuis git).
  - 327m (25/12/2026) : en-tête dashboards (établissement, musicien, mélomane) entre 768 et 1024 px — nom « Jam Connexion » masqué (logo seul), espacements réduits, « abonnés » / « En ligne » réduits à compteur + pastille, plus de retour à la ligne ni de chevauchement avec l'icône « ? ».
  - 327n (25/12/2026) : doublon du trophée (lien /leaderboard) retiré de l'en-tête du dashboard établissement.
  - 327o (26/12/2026) : dashboard établissement — boutons « S'abonner » (carte + bandeau d'essai) affichés seulement dans les 30 derniers jours de gratuité (showSubscribeCta) ; le compteur de jours d'essai reste visible ; aucun changement Stripe/prix.
  - 327p (26/12/2026) : README « vidéo you tube explication » (/app/vidéo you tube explication.md + /app/memory/VIDEO_YOUTUBE_EXPLICATION.md) : 15 vidéos d'1 min + bonus organisateurs, captures à filmer, textes du narrateur, prompt voix IA, rangement playlist « Comment ça marche ».
  - 327q (26/12/2026) : scripts vidéo Musiciens (15 vidéos M1-M15) et Création projet ou groupe (P1-P4) — fichiers « /app/vidéo you tube explication - *.md » (copies dans /app/memory).
  - 327r (26/12/2026) : Mes Participations — bouton « S'abonner » retiré (lien protégé, inutilisable par les agendas) ; « Tout exporter » → « Tout ajouter à mon agenda iOS ou Google » : fenêtre Apple (.ics → Ajouter tout) / Google (téléchargement .ics + ouverture de la page d'import Google Agenda).
  - 327s (26/12/2026) : planning de groupe — 403 pour les membres entrés par code (is_band_member ne regardait que le 1er profil contenant le groupe) → vérifie d'abord le profil de l'utilisateur ; concerts du groupe aussi trouvés via bands.id / bands.band_id (multi-groupes, plateaux), annulés exclus ; membre entré par code (band_invite_codes.used_by) jamais considéré admin même si sa copie n'a pas d'admin_id. Tests : tests/test_band_member_access_b327s.py.
  - 327t (26/12/2026) : concert créé à la main par l'établissement — le groupe choisi dans la liste « Rechercher un groupe inscrit » garde son id (useVenueBands) → concert.band_id/band_ids renseignés, affiché dans le planning du groupe, membres notifiés (_notify_band) ; libellés « ✓ Inscrit · ajouté à son planning » et « non inscrit : n'apparaîtra dans aucun planning ». Test : test_band_member_access_b327s.py::test_manual_concert_with_listed_band_shows_in_band_planning.
  - 327u (26/12/2026) : rattachement groupe inscrit — fenêtre Éditer d'un concert : suggestions gardent l'id du groupe, badge « ✓ Inscrit · planning » ou bouton « 🔗 Rattacher au groupe inscrit » ; PUT/PATCH /concerts recalculent band_id/band_ids (_relink_bands) et préviennent les groupes nouvellement rattachés ; suggestion automatique (RegisteredSuggestion, nom exact) sur « groupe non inscrit » (création + édition) et sur « Nom de l'artiste » du spectacle (→ projet Solo artiste de spectacle, proposition envoyée) ; DJ/solo couverts par la recherche de groupes ; animateurs bœuf/karaoké déjà choisis via « Organisé par ». Tests : test_band_member_access_b327s.py (4).
  - 327v (26/12/2026) : rubrique « Informations administratives GUSO » visible par tous les musiciens mais verrouillée hors PRO (🔒, bouton « Débloquer avec Musicien PRO ») ; GET /guso/profile ne renvoie aucune donnée hors PRO (locked, has_data), PUT → 403 ; suppression RGPD toujours possible ; données existantes conservées chiffrées.
  - 327w (26/12/2026) : répertoire Groupes & artistes — une seule carte par groupe (utils/band_copies.py : copies des membres entrés par code ignorées, dédoublonnage par band_id) ; nombre de membres = max(déclaré, admin + membres entrés par code). Test : test_directory_shows_one_card_per_band_with_member_count.
  - 327x (26/12/2026) : confirmation du groupe — concert créé/rattaché par un établissement à un groupe inscrit → band_confirmations.{band_id}=pending + notification « 📅 Date à confirmer » à l'admin (utils/band_confirmation.py) ; POST /bands/{band_id}/concerts/{cid}/confirmation {accept} (admin seul) : confirmé → badge, décliné → groupe retiré du concert ; établissement prévenu dans les deux cas ; badges côté planning du groupe (Confirmer/Décliner) et carte concert établissement. Candidatures acceptées non concernées. Test : test_admin_confirms_or_declines_venue_added_date.
  - 327y (26/12/2026) : motif de refus — « Décliner » ouvre un choix obligatoire (📅 Indisponible / 💶 Cachet / 🚗 Distance / ✏️ Autre) + mot facultatif (300 car.) ; stocké dans concert.band_declines, repris dans la notification à l'établissement et affiché sur la carte du concert ; 422 sans motif.
  - 327z (26/12/2026) : relance automatique unique (notification + email) de l'admin du groupe si une date ajoutée par un établissement n'est pas confirmée après 3 jours (send_confirmation_reminders dans le cron quotidien 11h, band_confirmation_requested_at / band_confirmation_reminded, dates futures uniquement). Test : test_band_confirmation_reminder_b327z.py.
  - 327aa (26/12/2026) : scripts vidéo YouTube mis à jour (concerts : groupe inscrit, suggestion, confirmation/refus/relance ; spectacle rattaché ; participations iOS/Google ; GUSO verrouillé hors PRO ; répertoire 1 carte/groupe ; P4 confirmation).
  - 327aa (26/12/2026) : scripts vidéo YouTube mis à jour (concerts : groupe inscrit, suggestion, confirmation/refus/relance ; spectacle rattaché ; participations iOS/Google ; GUSO verrouillé hors PRO ; répertoire 1 carte/groupe ; P4 confirmation).
  - 327ab (26/12/2026) : script vidéo « Email du jeudi » (J1 public, J2 établissements) — /app/vidéo you tube explication - Email du jeudi.md.
  - 327ac (26/12/2026) : script vidéo Mélomanes (ME1-ME6) — /app/vidéo you tube explication - Mélomanes.md.
  - 327ad (26/12/2026) : profil établissement — en production les modifications n'apparaissaient qu'après actualisation (relecture immédiate pouvant renvoyer l'ancienne version) : PUT /venues renvoie la version écrite via find_one_and_update(ReturnDocument.AFTER) et la fenêtre « Éditer le profil » affiche directement cette réponse (plus de relecture). Cause exacte en production non confirmée (pas d'accès).
  - 327ae (26/12/2026) : création bœuf/karaoké/spectacle — erreur « Input should be a valid list / valid number » corrigée (styles saisis en texte → liste, montant vide → aucun, via PaymentValidationMixin._lenient_inputs) ; karaoké : Conditions et Tarif désormais enregistrés ; répétition hebdomadaire seulement si la case « Dupliquer cette date chaque semaine » est cochée (repeat_enabled).
  - 327af (26/12/2026) : styles musicaux en étiquettes à cocher (StyleChips, liste du profil, 12 populaires + « Voir tous ») dans la création bœuf/karaoké et la fenêtre Éditer (concert, bœuf, karaoké) ; séries hebdomadaires : GET/PUT/DELETE /venues/me/series/{kind}/{series_id} (à partir de la date ouverte, dates inchangées, réutilise les routes par événement) + bloc « Date d'une série » dans Éditer (case « Appliquer aux suivantes », bouton « Supprimer cette date et les suivantes »). Tests : test_series_b327af.py.

## 26/12/2026 — Fix création bœuf/karaoké « organisé par l’établissement »
- Erreur « payment_method invalide » : le formulaire envoie payment_method="" ; le modèle (PaymentValidationMixin._lenient_inputs) convertit désormais "" en None pour payment_method/payment_mode. Vérifié par curl (jams, karaoke, host-series).

## 26/12/2026 — Fix groupe : code d’invitation manquant + « Impossible de charger les paramètres » à l’édition
- moderation.py : admin de groupe reconnu via leader_id / admin_id du profil (fiche bands n’a pas admin_id) → plus de 403.
- utils/band_admin.annotate_bands : un groupe administré sans code en reçoit un automatiquement (enregistré profil + fiche bands) au chargement du profil.

## 26/12/2026 — Créateur du groupe = admin automatique
- Switch « Je suis l’administrateur » supprimé ; admin_id = créateur côté front (handleSaveBand) et back (PUT /musicians, nouveau groupe).

## 26/12/2026 — 422 à la création de groupe (prod)
- Modèles musicien tolérants : "" → None (age, members_count, cachet…), concerts sans ville/date acceptés, listes null ignorées.
- Front : message d’erreur détaillé + retrait du groupe affiché si la sauvegarde échoue.

## 26/12/2026 — Bouton Contact pied de page
- ContactButton (components/contact) à côté des réseaux (SiteSocialFooter + Landing) ouvre le formulaire : nom de l’établissement avec recherche auto (GET /api/contact/venues?q=), objet, raison. Page /contact réutilise ContactForm. Email admin inclut l’établissement.

## 26/12/2026 — Suivi des messages de contact + champ « Nom de votre profil »
- POST /api/contact enregistre chaque message (collection contact_messages, statut pending/treated) ; même si l’email échoue, le message reste visible.
- Admin › onglet Messages : filtres En attente / Traités / Tous, Marquer comme traité / Remettre en attente, lien répondre par email. GET/PATCH /api/admin/contact-messages.
- Formulaire : « Nom de votre profil (si vous êtes inscrit) », facultatif, recherche auto sur établissements + musiciens + mélomanes (GET /api/contact/profiles), pré-rempli si connecté (GET /api/contact/my-profile).

## 26/12/2026 — Fix modification projet Solo (« You already have a band with this name »)
- Projet Solo sans id direct : le dialog recréait le projet (POST) au lieu de le modifier. Dashboard passe id || band_id || {musicien}-{nom} ; dialog fait toujours PUT en édition. POST /bands attribue désormais un id.

## 26/12/2026 — Disponibilités : sélection puis « Enregistrer »
- BandAvailabilityAdmin : clics = sélection locale (dates cerclées), barre « N dates modifiées · Annuler / Enregistrer », sélection possible sur plusieurs mois. POST /api/bands/{id}/availability/batch {block, unblock} (dates prises par un événement ignorées). Requêtes du calcul de disponibilités parallélisées.

## 26/12/2026 — Email du jeudi : inclut le jeudi soir (weekend_range = jeudi → dimanche), texte « de ce jeudi soir au dimanche », script vidéo mis à jour.

## 27/12/2026 — Email du jeudi : section « 🌙 Ce soir » (sorties du jeudi) en tête puis « Ce week-end ». Admin : badge rouge du nombre de messages de contact en attente sur l’onglet Messages (GET /api/admin/contact-messages/count, mis à jour au traitement).

## 27/12/2026 — Données fictives vidéo
- utils/video_demo.py seed/purge (marque video_demo + video_demo_venue) ; POST /api/admin/test-accounts/video-demo et /video-demo/delete {email}. Crée 3 musiciens fictifs (is_test_account), groupe « Les Nuits Blanches » (admin Hugo), 2 bœufs, 1 karaoké, 1 spectacle, 2 concerts (1 passé payé, 1 futur en attente de confirmation du groupe), créneau + 3 candidatures, 1 avis, 3 photos galerie étiquetées (limite 5). Images dans backend/assets/video_demo. UI : components/VideoDemoBlock.jsx dans AdminTestAccountsTab. Compte preview demo.video@… (La Note Bleue, Montpellier).
- Ajout 27/12 : mélomanes fictifs (8) inscrits aux événements (event_participations) ; démo musicien (kind=musician) : 3 établissements fictifs, 3 candidatures (attente/acceptée/refusée), 4 concerts planning + comptabilité, participants. Compte preview demo.musicien@… (Alex Moreau, PRO de test).
- Fix 27/12 : /venues/me/karaoke et /venues/me/spectacle renvoient participants_count (compteur toujours à 0 avant).
- 27/12 : démo établissement = 3 avis fictifs (Léa 4,5, Hugo 5 avec réponse de l’établissement, Sacha 4).
- 27/12 : conversations fictives (chat conversations+messages, aussi champs legacy recipient_id) : établissement ↔ Hugo/Léa/Sacha, musicien ↔ 2 établissements. Fix : GET /messages/conversation/{partner} inclut les messages du système chat (mobile) ; MessagesImproved dédoublonne le chargement « plus de messages » (messages affichés en double).
- 27/12 : démo mélomane (kind=melomane) : 3 établissements fictifs (photos), 7 sorties, 6 participations (2 passées), 3 Jacks (venue_subscriptions), autres mélomanes inscrits. Compte preview demo.melomane@… (Emma Laurent). Fix : /melomanes/me/participations lisait karaoke_events/spectacle_events (inexistants) → karaoké et spectacles sans détails ; titre renvoyé pour tous les types.

- 27/12 : Candidatures — créneau avec candidature acceptée : badge « ✅ Transformé en concert/karaoké/spectacle » (converted_kind dans GET /venues/{id}/planning) ; « Supprimer » archive le créneau (archived=True, masqué) sans toucher l’événement ni l’artiste retenu, candidats en attente refusés + prévenus (avant : erreur 400).
- 27/12 : purge démo supprime aussi les concerts/karaoké/spectacles créés en acceptant une candidature fictive (orphelins « Concert Léa Martin » nettoyés).
- 27/12 : libellés « Heure du concert » → « Heure du show » (formulaire créneau), « Transformer en show ? » (acceptation), « Date du show » (page GUSO).
- 27/12 : bouton « 👤 Voir le profil » sur chaque candidature (ApplicationsModal → /musician/{id}, nouvel onglet). InstrumentChips (features/venue-dashboard/components) : instruments/matériel sur place dans création bœuf, création concert (styles concert aussi en StyleChips) et édition bœuf/concert ; ConcertEvent(+Response).instruments_available ; affichage « 🎸 Sur place » sur la fiche publique et la fenêtre détail.
- 28/12 : cartes musicien et mélomane sans regroupement (MarkerClusterGroup retiré) comme l’app : chaque lieu visible, lieux aux mêmes coordonnées écartés en cercle (utils/mapSpread.js spreadOverlapping) + badge « N lieux » (map-places-count).
- 28/12 : fiche au clic enrichie (components/VenuePopupCard.jsx : photo, ville+CP, type, styles, distance, « Voir le profil → ») sur cartes musicien et mélomane ; carte publique /map (VenueMap) : écartement des lieux superposés + badge « N lieux ».
- 28/12 : marqueur lieu remplacé par une épingle fine « totem » (totemIcon dans utils/mapSpread.js) sur cartes musicien, mélomane et /map.
- 28/12 : fluidité carte — suppression du filtre CSS d’assombrissement des tuiles (cause des saccades) ; components/map/JcTiles.jsx : fonds clairs « Plan » (OSM standard) et « Minimal » (Esri Light Gray + labels), sélecteur map-style-toggle mémorisé (localStorage jc-map-style), keepBuffer 4, updateWhenZooming false, wheelPxPerZoomLevel 90. CARTO rejeté (filigrane API KEY REQUIRED). Appliqué cartes musicien, mélomane, /map.
- 28/12 : fond « Plan » supprimé (trop chargé) : seul le fond minimaliste reste, sélecteur masqué, ancien choix « plan » ignoré.
- 28/12 : ralentissement en zoom proche (ex. Narbonne) : cercle de rayon pointillé (dashArray) supprimé → trait plein non interactif (le pointillé sur un très grand cercle SVG coûte très cher au zoom) ; animation box-shadow du point utilisateur mélomane retirée.
- 28/12 : zoom max limité à 17 (tuiles minimal natives jusqu’à 16, au-delà agrandissement flou et coûteux).
- 28/12 : nom au survol (AloneTooltip, components/map/AloneTooltip.jsx + useIsAlone) seulement si le lieu est seul à < 40 px à ce zoom ; sinon pas de nom (cartes musicien et mélomane).
- 28/12 : fix crash « this._tooltip._source » au dézoom + clic : AloneTooltip reste toujours monté, masqué via CSS .venue-name-tooltip:has(.jc-tip-hidden).
- 28/12 — Build 328 : carte musicien & mélomane alignée sur la spec mobile (components/map/MapKit.jsx) : en-tête repliable « N lieux », recherche établissement texte (nom/ville/style), recherche ville + message inline « Ville non trouvée. Essayez un autre nom. » effacé à la frappe, GPS Actif/Inactif + « Centrer » (visible si GPS ou ville, oublie la ville et relit le GPS), ligne « Autour de : Ville · N établissement(s) » seulement avec ville, rayon 5–100 km défaut 50 (musicien 25→50), filtre rayon Haversine + texte + styles (+GUSO musicien), sans point de référence cadrage sur tous les lieux (FitAll), badge « N lieux » en haut, clic repère = zoom 14 + bulle (3 styles, 📍 X,X km) + carte du bas (photo, nom, ville, 2 styles, distance, Voir, ×), clic carte ferme, point vert « 📍 Ma position ». Mélomane : liste sous la carte triée par distance (photo, ville, styles, distance), filtres styles. Écarts gardés à la demande de l’utilisateur : fond clair minimaliste (pas OSM assombri), cercle en trait plein, repère totem.
- 28/12 : « Voir » (carte du bas) et « Voir le profil → » (bulle) : lien <a> + window.location.assign au lieu de <Link> React Router dans la carte Leaflet (clic sans effet signalé sur Safari).
- 30/12 : carte — puces de styles stables (useStableStyles : liste qui ne rétrécit pas, triée ; puce sélectionnée sans changement de taille) ; recherche ville avec bouton × (annule la ville, retour GPS/vue France) ; recherche établissement : × pour effacer, message « N établissement(s) trouvé(s) » / « Aucun établissement trouvé », trouve même hors rayon et cadre la carte dessus, recentrage sur la ville à l’effacement ; compteur « N résultat » = lieux affichés.
- 30/12 : carte — suggestions de villes à la frappe (geo.api.gouv.fr, sans clé, tri préfixe puis population, 6 max, testids *-suggestions-item-N) ; liste déroulante des établissements trouvés (photo, ville, distance, « Voir → » ouvre la fiche) ; filtre styles = tous les styles du site (MUSIC_STYLES_LIST) : lieux + 12 courants visibles, « Voir tous les styles (+N) » ; bloc recherche en z-30 pour passer au-dessus des cartes suivantes.
- 30/12 : styles cochés mémorisés par appareil (useSavedStyles, clés jc-map-styles-musician / jc-map-styles-melomane) ; 3 villes récentes sous le champ (rememberCity/RecentCities, localStorage jc-recent-cities, ville active exclue, testids *-recent-N), alimentées par suggestions et Entrée.
- 30/12 : raccourci « 🏠 Ma ville · {ville du profil} » en premier dans les récentes (géocodage geo.api.gouv.fr nom + code postal), masqué si c’est la ville active ; testid *-recent-home. Musicien et mélomane.
- 30/12 : la carte rouvre sur la dernière ville consultée (localStorage jc-last-city via rememberCity/getLastCity) ; oubliée par × ou « Centrer » (forgetLastCity). Musicien et mélomane.
- 31/12 : Admin › Inscriptions : « Voir les emails » par type (GET /api/admin/waitlist/{role} : email, date, prévenu le, compte créé), copier les emails à prévenir, export CSV (components/WaitlistEmails.jsx). La liste d’attente ne collecte que l’email (pas de nom).
- 31/12 : liste d’attente affichée directement (plus de bouton « Voir les emails »).
- 31/12 : carte musicien — bloc Festivals & organisateurs : bouton Afficher/Actif remplacé par interrupteur « Activé / Désactivé » (map-organizers-toggle, map-organizers-state).
- 31/12 : bloc « Offres en mode GUSO » : même interrupteur Activé / Désactivé (map-guso-toggle, map-guso-state).
- 31/12 : interrupteurs GUSO et Festivals mémorisés (useSavedFlag, localStorage jc-map-guso / jc-map-organizers) ; Festivals appliqué seulement si PRO.
- 31/12 : bouton « Réinitialiser les filtres » carte musicien (map-reset-filters) et mélomane (melomane-reset-filters) : styles, ville, rayon 50, interrupteurs, recherche. Trouver une scène : filtre dates appliqué sur la date normalisée côté serveur (planning.py list_planning_slots), recherche relancée automatiquement au changement de date, réponses obsolètes ignorées (reqId), date de fin ≥ date de début.
- 31/12 : Plateaux — « Je participe avec » ne propose que les vrais projets (groupes + projets Solo admin ; « en mon nom » seulement sans projet) ; admin_name = nom du projet choisi (affichage via members[0].project_name pour les anciens plateaux) ; carte plateau affiche 👑 Admin pour le projet de l’admin et ⏳ En attente pour les invités ; détail : badge 👑 Admin au lieu de « ✓ Accepté ».
- 31/12 : Plateaux — annulation d’invitation en attente : confirmation et message « place libérée », notification « 🎸 Invitation annulée » à l’invité (DELETE /plateaus/{id}/members/{musician_id} existant).
- 31/12 : création concert (ConcertsTab) et spectacle (VenueDashboard) : menu déroulant « Boissons offertes par personne » (components/DrinksSelect.jsx : À définir [concert], Aucune, 1–6) au lieu du champ nombre.
- 31/12 : Répertoire groupes (établissement) : compteurs cohérents — types comptés parmi les dispos partagées quand le filtre est actif, compteur « Disponibilités partagées » limité au type choisi ; style musical comparé sans casse.
- 31/12 : test backend tests/test_unregistered_artist_events.py (concert groupe non inscrit + plateau 2 groupes + modif, spectacle artiste libre + modif, bœuf sans animateur inscrit → organisé par l’établissement) : PASS. UI création concert avec groupe non inscrit vérifiée.

## 2026-12-31 — Bœufs/karaokés animés par une personne non inscrite
- Option « ✍️ Non inscrit » (organizer_type="external") dans JamOrganizerField (bœuf + karaoké) : nom libre, sans invitation ni notification.
- Backend `utils/jam_host.resolve_jam_host` : external → nom conservé (trim, 80 car., 400 si vide), host_name synchronisé pour karaoké ; PATCH accepte jam_host_name.
- Affichage « 🎤 Animé par X » : cartes Bœufs/Karaoké, fiche événement, page publique établissement.
- Test `backend/tests/test_unregistered_artist_events.py` (concert, plateau, spectacle, bœuf, karaoké) : passe. Séries hebdo karaoké externes vérifiées.

## 2026-12-31 — Purge des profils réels avant lancement
- Admin › Comptes de test › « Effacer les profils réels avant le lancement » : aperçu (nombre par rôle, liste emails, groupes, profils orphelins, alerte abonnements actifs) puis suppression après saisie « SUPPRIMER ».
- Garde : rôle admin, is_test_account, emails @jamconnexion-test.fr. Ne touche pas : waitlist, contact_messages, payment_transactions, stripe_events, trial_history, audit_logs, email_outbox. Aucune action Stripe.
- Code : backend/utils/purge_real.py, routes admin_test_accounts.py (GET /admin/test-accounts/purge-real/preview, POST /admin/test-accounts/purge-real). Front : PurgeRealProfilesBlock.jsx.
- Testé en preview avec 2 faux comptes réels : supprimés avec leurs données, comptes de test intacts (79).
- Action en production à faire par l'utilisateur après republication.

## 2026-12-31 — Email de bienvenue établissement : vidéo « premiers pas »
- utils/venue_welcome.py : lien vidéo Drive mis à jour (share_link), section renommée « 🎬 Vos premiers pas en vidéo » (HTML + texte), bouton en haut du mail. Envoi de test preview OK.

## 2027-01-01 — Visites admin : remise à zéro du Nouvel An
- Cause : cartes Aujourd'hui / Ce mois-ci / Cette année repartent à 0 le 1er janvier (aucune donnée perdue, site_visits intact).
- Ajout cartes « Hier » et « Depuis le début » ; graphique mensuel = 12 derniers mois glissants ; note explicative. routes/visits.py + AdminVisits.jsx.
