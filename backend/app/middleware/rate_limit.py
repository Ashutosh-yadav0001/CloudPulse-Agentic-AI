import time
from collections import defaultdict
from fastapi.responses import JSONResponse

class RateLimitMiddleware:
    """Simple in‑memory rate limiter per client IP.
    Limits ``limit`` requests per ``window_seconds`` sliding window.
    """
    def __init__(self, app, limit: int = 60, window_seconds: int = 60):
        self.app = app
        self.limit = limit
        self.window = window_seconds
        self.storage = defaultdict(list)  # ip -> list[timestamps]

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            client_ip = scope.get("client", ["unknown"])[0]
            now = time.time()
            timestamps = self.storage[client_ip]
            # Remove timestamps older than the window
            timestamps = [t for t in timestamps if now - t < self.window]
            timestamps.append(now)
            self.storage[client_ip] = timestamps
            if len(timestamps) > self.limit:
                response = JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
