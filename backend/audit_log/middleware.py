"""ASGI middleware recording completed HTTP requests."""

from __future__ import annotations

from starlette.types import ASGIApp, Receive, Scope, Send

from backend.audit_log.interfaces import ILogTracker
from backend.audit_log.models import LogEntry


class AuditLogMiddleware:
    """Record every completed HTTP request; ignore WebSocket scopes."""

    def __init__(self, app: ASGIApp, tracker: ILogTracker) -> None:
        self.app = app
        self.tracker = tracker

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        status_code = 500

        async def send_wrapper(message) -> None:
            nonlocal status_code
            if message.get("type") == "http.response.start":
                status_code = int(message.get("status", 500))
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            client = scope.get("client")
            ip_address = client[0] if client else "unknown"
            endpoint = scope.get("path", "")
            self.tracker.record_log(
                LogEntry(
                    ip_address=ip_address or "unknown",
                    endpoint=endpoint,
                    status_code=status_code,
                )
            )
