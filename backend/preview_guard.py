"""Build 319 — preview : retire les identifiants MongoDB administrateur de TOUT processus Python (serveur, tests, scripts)."""
import os
import socket


def is_preview() -> bool:
    return (".preview.emergentagent.com" in (os.environ.get("APP_URL") or "")
            or bool(os.environ.get("preview_endpoint"))
            or socket.gethostname().startswith("agent-env-"))


def apply() -> None:
    if not is_preview():
        return
    for k in ("MONGO_URL_OVERRIDE", "MONGO_URL_PRODUCTION"):
        os.environ.pop(k, None)
    test_url = "".join((os.environ.get("MONGO_URL_TEST") or "").split()).rstrip(".")
    if test_url.startswith("mongodb"):
        os.environ["MONGO_URL"] = test_url
        os.environ["DB_NAME"] = "jamconnexion_test"
        os.environ["JC_PREVIEW_GUARD"] = "1"
