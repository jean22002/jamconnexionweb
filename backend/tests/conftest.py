import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import preview_guard  # noqa: E402

preview_guard.apply()
if preview_guard.is_preview() and os.environ.get("DB_NAME") != "jamconnexion_test":
    raise SystemExit("⛔ Tests refusés : la preview doit utiliser jamconnexion_test (MONGO_URL_TEST)")
