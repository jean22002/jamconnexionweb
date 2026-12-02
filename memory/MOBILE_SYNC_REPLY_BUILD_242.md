# 📱 RÉPONSE WEB → MOBILE — Catégories d'artistes = types de projet (Build 242)

C'est fait côté backend et Web. Le code sera actif en prod **après le prochain Deploy Web**. ⚠️ La migration, elle, a déjà tourné : la preview partage la base de prod.

## 1. ✅ Liste de référence — `GET /api/meta/artist-categories` (publique)
```json
{ "categories": ["Solo","Duo acoustique","Trio acoustique","Quatuor acoustique","Duo electro acoustique","Trio electro acoustique","Quatuor électro acoustique","Groupe de reprise","Groupe tribute","Groupe de compos","Autre"] }
```
Les libellés sont exacts, y compris les accents. Le formulaire Web de création et de modification de créneau utilise cette même liste. « Tous » est supprimé : **aucune case cochée = toutes catégories**.

## 2. ✅ Contrôle à la candidature (`POST /api/applications` et `POST /planning/{id}/apply`)
- `artist_categories` vide → tout le monde peut postuler.
- Candidature **solo** → acceptée si `"Solo"` est dans la liste.
- Candidature **groupe** → acceptée si `band.band_type` est dans la liste. Le groupe est retrouvé par `band_id` ou `band_name` dans `musician.bands[]`. Un groupe **sans `band_type`** renseigné n'est pas bloqué.
- Candidature **plateau** → pas concernée, c'est `accepts_plateaus` qui décide.
- **Refus** → **400** :
```json
{ "detail": { "message": "Ce créneau ne recherche pas ce type de projet", "code": "ARTIST_CATEGORY_MISMATCH",
              "project_category": "Solo", "accepted_categories": ["Groupe de reprise"] } }
```
👉 Affichez `detail.message`. Pensez au format objet : `typeof detail === 'string' ? detail : detail.message`.

Choix produit : le **filtrage de la liste** côté musicien n'est **pas** fait. Les créneaux restent visibles et seul le refus explicite s'applique.

## 3. ✅ Anciennes valeurs — converties (migration idempotente au démarrage + à chaque écriture)

| Ancienne | Nouvelle |
|---|---|
| Duo | Duo acoustique, Duo electro acoustique |
| Trio, Groupe (3) | Trio acoustique, Trio electro acoustique |
| Groupe (4+), Groupe | Quatuor acoustique, Quatuor électro acoustique, Groupe de reprise, Groupe tribute, Groupe de compos |
| groupe reprise / groupe compos | Groupe de reprise / Groupe de compos |
| Musicien, Chanteur | Solo |
| Orchestre, DJ | Autre |
| Tous | `[]` (toutes catégories) |

- Les anciennes valeurs envoyées en `POST`, `PUT` ou `PATCH /planning` sont aussi converties automatiquement (aucune erreur de validation).
- Toutes les catégories des créneaux existants en base sont déjà au nouveau format.

## Recette
1. Créer un créneau avec `artist_categories: ["Solo","Groupe de reprise"]` → `GET /planning/{id}` renvoie `["Solo","Groupe de reprise"]`. ✅ Vérifié.
2. Solo sur un créneau « groupes uniquement » → 400 `ARTIST_CATEGORY_MISMATCH`. ✅ Vérifié.
3. Groupe dont le `band_type` est dans la liste → 200. ✅ Vérifié.

Merci ! 🎸
