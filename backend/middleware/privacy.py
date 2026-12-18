"""Build 302 — coordonnées privées : jamais renvoyées à d'autres utilisateurs.

- birth_date : supprimée de toutes les réponses.
- Profils musicien / mélomane : phone masqué sauf phone_public = true ; email toujours masqué.
Les routes « …/me » (son propre profil) ne sont pas filtrées.
"""
import json

PROFILE_KEYS = ("phone_public", "pseudo", "instruments")
OWN_WRITE_PATHS = {"/api/musicians", "/api/melomanes", "/api/melomanes/"}


def _scrub(obj, contacts=True):
    if isinstance(obj, list):
        return [_scrub(x, contacts) for x in obj]
    if not isinstance(obj, dict):
        return obj
    out = {k: _scrub(v, contacts) for k, v in obj.items() if k != "birth_date"}
    if contacts and any(k in out for k in PROFILE_KEYS):
        if "phone" in out and out.get("phone_public") is not True:
            out["phone"] = None
        if "email" in out:
            out["email"] = None
        out.pop("age", None)  # Build 303 — âge déclaré retiré des profils publics
    return out


def _skip(scope) -> bool:
    path = scope.get("path", "")
    if not path.startswith("/api/"):
        return True
    if "me" in path.split("/"):
        return True
    return scope.get("method") in ("POST", "PUT") and path.rstrip("/") in {p.rstrip("/") for p in OWN_WRITE_PATHS}


class PrivacyMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or _skip(scope):
            return await self.app(scope, receive, send)

        start = {}
        chunks = []

        async def _send(message):
            if message["type"] == "http.response.start":
                headers = dict(message.get("headers") or [])
                ctype = headers.get(b"content-type", b"")
                if b"application/json" not in ctype or headers.get(b"content-encoding"):
                    start["passthrough"] = True
                    return await send(message)
                start["msg"] = message
                return
            if start.get("passthrough"):
                return await send(message)
            chunks.append(message.get("body", b""))
            if message.get("more_body"):
                return
            body = b"".join(chunks)
            if b'"birth_date"' in body or b'"phone"' in body or b'"email"' in body or b'"age"' in body:
                try:
                    admin = scope.get("path", "").startswith("/api/admin")
                    body = json.dumps(_scrub(json.loads(body), contacts=not admin), ensure_ascii=False).encode()
                except ValueError:
                    pass
            msg = start["msg"]
            msg["headers"] = [(k, v) for k, v in msg.get("headers", []) if k != b"content-length"] + [
                (b"content-length", str(len(body)).encode())
            ]
            await send(msg)
            await send({"type": "http.response.body", "body": body})

        await self.app(scope, receive, _send)
