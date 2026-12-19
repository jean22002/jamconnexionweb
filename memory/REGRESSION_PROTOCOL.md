# Protocole anti-régression Jam Connexion (obligatoire avant toute republication)
1. Correction ciblée uniquement (search_replace sur les lignes concernées). Ne jamais réécrire un composant entier si une modification locale suffit.
2. Avant de modifier un écran : relire `FEATURES_INVENTORY.md` et vérifier dans `git log -p` les fonctionnalités du fichier.
3. Avant chaque republication, lancer, dans le preview uniquement :
   - `cd /app && nohup python3 -m pytest -q tests/e2e/ -p no:cacheprovider > /tmp/e2e.log 2>&1 &` puis lire /tmp/e2e.log (~5 min, 36 tests : test_ui_regression.py + test_ui_regression_audit.py)
   - `cd /app/backend && python3 -m pytest -q -p no:xdist tests/test_b318_preview_test_db.py tests/test_b319_stripe_preview.py`
   Tout doit être vert. Une fonctionnalité nouvelle = un test ajouté au fichier e2e + une ligne dans l'inventaire.
4. Les tests n'utilisent que les comptes `@jamconnexion-test.fr` et la base `jamconnexion_test` ; ils refusent de tourner ailleurs.
5. Aucune modification Stripe / Apple / Google / MongoDB / abonnements / tarifs / offres sans accord explicite.
6. Ne jamais laisser un outil de test modifier frontend/yarn.lock ou package.json (vérifier `git status` après les tests).
