from __future__ import annotations

import time
from collections import defaultdict
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class RateLimiterMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.clients: dict[str, list[float]] = defaultdict(list)

    def _get_client_id(self, request: Request) -> str:
        return getattr(request.state, "user_id", None) or request.client.host if request.client else "unknown"

    def _is_limited(self, client_id: str) -> bool:
        now = time.monotonic()
        window_start = now - self.window_seconds
        self.clients[client_id] = [ts for ts in self.clients[client_id] if ts > window_start]
        if len(self.clients[client_id]) >= self.max_requests:
            return True
        self.clients[client_id].append(now)
        return False

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in {"/health", "/docs", "/openapi.json", "/redoc"}:
            return await call_next(request)

        client_id = self._get_client_id(request)
        if self._is_limited(client_id):
            return JSONResponse(
                status_code=429,
                content={"detail": f"Rate limit exceeded: {self.max_requests} requests per {self.window_seconds}s"},
                headers={"Retry-After": str(self.window_seconds)},
            )
        return await call_next(request)
