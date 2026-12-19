# Protocole anti-régression Jam Connexion (obligatoire avant toute republication)
1. Correction ciblée uniquement (search_replace sur les lignes concernées). Ne jamais réécrire un composant entier si une modification locale suffit.
2. Avant de modifier un écran : relire `FEATURES_INVENTORY.md` et vérifier dans `git log -p` les fonctionnalités du fichier.
3. Avant chaque republication, lancer, dans le preview uniquement :
   - `cd /app && python3 -m pytest -q tests/e2e/test_ui_regression.py` (interfaces, formulaires, boutons, parcours)
   - `cd /app/backend && python3 -m pytest -q -p no:xdist tests/test_b318_preview_test_db.py tests/test_b319_stripe_preview.py`
   Tout doit être vert. Une fonctionnalité nouvelle = un test ajouté au fichier e2e + une ligne dans l'inventaire.
4. Les tests n'utilisent que les comptes `@jamconnexion-test.fr` et la base `jamconnexion_test` ; ils refusent de tourner ailleurs.
5. Aucune modification Stripe / Apple / Google / MongoDB / abonnements / tarifs / offres sans accord explicite.
