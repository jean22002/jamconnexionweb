"""Build 260 — mesure des temps de réponse API (journal des requêtes lentes + statistiques en mémoire)."""
import logging
import time
from collections import defaultdict, deque

logger = logging.getLogger("perf")
SLOW_MS = 1000
STATS: dict = defaultdict(lambda: deque(maxlen=500))


class TimingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope.get("path", "").startswith("/api"):
            return await self.app(scope, receive, send)
        start = time.perf_counter()
        status = {"code": 500}

        async def _send(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
                ms = (time.perf_counter() - start) * 1000
                message.setdefault("headers", []).append((b"server-timing", f"app;dur={ms:.0f}".encode()))
            await send(message)

        try:
            await self.app(scope, receive, _send)
        finally:
            ms = (time.perf_counter() - start) * 1000
            route = scope.get("route")
            key = f'{scope["method"]} {getattr(route, "path", scope["path"])}'
            STATS[key].append(ms)
            if ms >= SLOW_MS:
                logger.warning(f"SLOW {key} {status['code']} {ms:.0f}ms")


def summary(limit: int = 30) -> list:
    rows = []
    for key, values in STATS.items():
        v = sorted(values)
        n = len(v)
        rows.append({"route": key, "count": n, "p50_ms": round(v[n // 2]), "p95_ms": round(v[min(n - 1, int(n * 0.95))]), "max_ms": round(v[-1])})
    return sorted(rows, key=lambda r: r["p95_ms"], reverse=True)[:limit]
