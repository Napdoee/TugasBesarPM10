"""WebSocket connection manager with broadcast, tick, and cleanup."""

from __future__ import annotations

import asyncio
from typing import Any, Callable

from fastapi import WebSocket

from backend.business_logic.interfaces import LabService
from backend.utils import utc_now_iso


class ConnectionManager:
    """Track live WebSocket clients and push monitoring events."""

    def __init__(
        self,
        lab_service_provider: Callable[[], LabService] | None = None,
        tick_interval: float = 5.0,
    ) -> None:
        self._connections: set[WebSocket] = set()
        self._lab_service_provider = lab_service_provider
        self._tick_interval = tick_interval
        self._tick_task: asyncio.Task[None] | None = None

    @property
    def online_count(self) -> int:
        return len(self._connections)

    @property
    def tick_interval(self) -> float:
        return self._tick_interval

    @tick_interval.setter
    def tick_interval(self, value: float) -> None:
        self._tick_interval = value

    async def _safe_send(self, websocket: WebSocket, payload: dict[str, Any]) -> bool:
        try:
            await websocket.send_json(payload)
            return True
        except Exception:
            self._connections.discard(websocket)
            return False

    async def broadcast(self, payload: dict[str, Any]) -> None:
        for websocket in list(self._connections):
            await self._safe_send(websocket, payload)

    async def connect(self, websocket: WebSocket) -> int:
        await websocket.accept()
        self._connections.add(websocket)
        online = len(self._connections)
        await self._safe_send(
            websocket,
            {"type": "welcome", "timestamp": utc_now_iso(), "online": online},
        )
        online = len(self._connections)
        await self.broadcast(
            {"type": "online", "timestamp": utc_now_iso(), "online": online}
        )
        self.start_ticker()
        return online

    async def disconnect(self, websocket: WebSocket) -> None:
        if websocket not in self._connections:
            return
        self._connections.discard(websocket)
        await self.broadcast(
            {
                "type": "online",
                "timestamp": utc_now_iso(),
                "online": len(self._connections),
            }
        )

    async def send_pong(self, websocket: WebSocket) -> None:
        await self._safe_send(
            websocket, {"type": "pong", "timestamp": utc_now_iso()}
        )

    def _antrean_snapshot(self) -> list[dict[str, Any]]:
        if self._lab_service_provider is None:
            return []
        try:
            service = self._lab_service_provider()
            loans = service.list_peminjaman()
        except Exception:
            return []
        return [loan for loan in loans if loan.get("status") == "menunggu"]

    async def tick(self) -> None:
        payload = {
            "type": "tick",
            "timestamp": utc_now_iso(),
            "online": len(self._connections),
            "antrean": self._antrean_snapshot(),
        }
        await self.broadcast(payload)

    async def _tick_forever(self) -> None:
        try:
            while True:
                await asyncio.sleep(self._tick_interval)
                try:
                    await self.tick()
                except Exception:
                    pass
        except asyncio.CancelledError:
            return

    def start_ticker(self) -> None:
        loop = asyncio.get_running_loop()
        if (
            self._tick_task is not None
            and not self._tick_task.done()
            and self._tick_task.get_loop() is loop
        ):
            return
        self._tick_task = loop.create_task(self._tick_forever())

    async def stop_ticker(self) -> None:
        task = self._tick_task
        self._tick_task = None
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
