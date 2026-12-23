"""Tests for the WebSocket monitoring endpoint and connection manager."""

from __future__ import annotations

import asyncio
from datetime import datetime

from starlette.websockets import WebSocketDisconnect
import pytest

from backend import dependencies
from backend.websocket.manager import ConnectionManager
from tests.helpers import bearer, login_token, sample_loan


def _token(client) -> str:
    return client.headers["Authorization"].split(" ", 1)[1]


def _ws_path(client) -> str:
    return f"/ws?token={_token(client)}"


def assert_utc_timestamp(value: str) -> None:
    parsed = datetime.fromisoformat(value)
    assert parsed.tzinfo is not None
    assert parsed.utcoffset().total_seconds() == 0


class FakeWebSocket:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.accepted = False
        self.sent: list[dict] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_json(self, payload: dict) -> None:
        if self.fail:
            raise RuntimeError("client is dead")
        self.sent.append(payload)


def test_websocket_welcome_online_ping_and_leave(client):
    manager = dependencies.get_connection_manager()
    old_interval = manager.tick_interval
    manager.tick_interval = 60.0
    try:
        with client.websocket_connect(_ws_path(client)) as first:
            welcome = first.receive_json()
            assert welcome["type"] == "welcome"
            assert welcome["online"] == 1
            assert_utc_timestamp(welcome["timestamp"])
            online = first.receive_json()
            assert online["type"] == "online"
            assert online["online"] == 1

            with client.websocket_connect(_ws_path(client)) as second:
                welcome2 = second.receive_json()
                assert welcome2["type"] == "welcome"
                assert welcome2["online"] == 2
                broadcast_first = first.receive_json()
                broadcast_second = second.receive_json()
                assert broadcast_first["type"] == "online"
                assert broadcast_first["online"] == 2
                assert broadcast_second["type"] == "online"
                assert broadcast_second["online"] == 2

                first.send_json(
                    {"type": "ping", "timestamp": "2026-01-01T00:00:00+00:00"}
                )
                pong = first.receive_json()
                assert pong["type"] == "pong"
                assert_utc_timestamp(pong["timestamp"])

            left = first.receive_json()
            assert left["type"] == "online"
            assert left["online"] == 1
    finally:
        manager.tick_interval = old_interval


def test_websocket_tick_broadcasts_pending_queue_every_interval(client):
    manager = dependencies.get_connection_manager()
    pending = client.post("/api/peminjaman", json=sample_loan(nama="Antrean Satu"))
    assert pending.status_code == 201
    pending2 = client.post("/api/peminjaman", json=sample_loan(nama="Antrean Dua"))
    assert pending2.status_code == 201
    approved = client.post("/api/peminjaman", json=sample_loan(nama="Disetujui"))
    assert approved.status_code == 201
    client.patch(
        f"/api/peminjaman/{approved.json()['id']}/status",
        json={"status": "disetujui"},
    )

    old_interval = manager.tick_interval
    manager.tick_interval = 0.05
    try:
        with client.websocket_connect(_ws_path(client)) as websocket:
            assert websocket.receive_json()["type"] == "welcome"
            assert websocket.receive_json()["type"] == "online"
            tick = websocket.receive_json()
            deadline = 5
            for _ in range(deadline):
                if tick["type"] == "tick":
                    break
                tick = websocket.receive_json()
            assert tick["type"] == "tick"
            assert tick["online"] == 1
            assert_utc_timestamp(tick["timestamp"])
            antrean = tick["antrean"]
            assert [loan["nama"] for loan in antrean] == ["Antrean Dua", "Antrean Satu"]
            assert all(loan["status"] == "menunggu" for loan in antrean)
    finally:
        manager.tick_interval = old_interval


def test_websocket_rejects_missing_or_invalid_token_with_4401(client):
    for path in ["/ws", "/ws?token=", "/ws?token=palsu"]:
        with client.websocket_connect(path) as websocket:
            with pytest.raises(WebSocketDisconnect) as exc_info:
                websocket.receive_json()
            assert exc_info.value.code == 4401


def test_websocket_rejects_class_account_with_4403(client):
    created = client.post(
        "/api/akun",
        json={"username": "ti2a", "password": "rahasia1", "nama_kelas": "TI-2A"},
    )
    assert created.status_code == 201
    token = login_token(client, "ti2a", "rahasia1")
    with client.websocket_connect(f"/ws?token={token}") as websocket:
        with pytest.raises(WebSocketDisconnect) as exc_info:
            websocket.receive_json()
        assert exc_info.value.code == 4403


def test_manager_removes_dead_clients_during_send_and_broadcast():
    async def scenario():
        manager = ConnectionManager()
        failing = FakeWebSocket(fail=True)
        await manager.connect(failing)
        assert manager.online_count == 0

        good = FakeWebSocket()
        await manager.connect(good)
        assert good.accepted is True
        assert manager.online_count == 1
        assert good.sent[0]["type"] == "welcome"
        assert good.sent[1]["type"] == "online"

        good.fail = True
        await manager.tick()
        assert manager.online_count == 0

    asyncio.run(scenario())


def test_manager_tick_filters_and_orders_queue_via_provider():
    class FakeService:
        def list_peminjaman(self):
            return [
                {"id": 2, "status": "menunggu", "nama": "B"},
                {"id": 1, "status": "disetujui", "nama": "A"},
                {"id": 3, "status": "menunggu", "nama": "C"},
            ]

    async def scenario():
        manager = ConnectionManager(lab_service_provider=lambda: FakeService())
        websocket = FakeWebSocket()
        await manager.connect(websocket)
        websocket.sent.clear()
        await manager.tick()
        assert len(websocket.sent) == 1
        payload = websocket.sent[0]
        assert payload["type"] == "tick"
        assert payload["online"] == 1
        assert [item["id"] for item in payload["antrean"]] == [2, 3]

    asyncio.run(scenario())
