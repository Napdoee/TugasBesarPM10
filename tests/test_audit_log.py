"""Tests for the in-memory activity log tracker and middleware."""

from __future__ import annotations

import pytest

from backend import dependencies
from backend.audit_log import LogEntry, MemoryLogTracker


def test_log_entry_is_immutable_namedtuple():
    entry = LogEntry(ip_address="10.0.0.1", endpoint="/api/alat", status_code=200)
    assert entry._fields == ("ip_address", "endpoint", "status_code")
    assert entry.ip_address == "10.0.0.1"
    assert entry.endpoint == "/api/alat"
    assert entry.status_code == 200
    with pytest.raises(AttributeError):
        entry.endpoint = "/health"


def test_memory_log_tracker_aggregates_counts_endpoints_and_ips():
    tracker = MemoryLogTracker()
    assert tracker.get_summary() == {
        "total_requests": 0,
        "by_status": {},
        "endpoints_by_status": {},
        "unique_ips": 0,
    }

    entries = [
        LogEntry("10.0.0.1", "/api/alat", 200),
        LogEntry("10.0.0.1", "/health", 200),
        LogEntry("10.0.0.2", "/api/alat", 200),
        LogEntry("10.0.0.3", "/api/alat/999", 404),
        LogEntry("10.0.0.3", "/api/alat/999", 404),
        LogEntry("unknown", "/docs", 200),
    ]
    for entry in entries:
        tracker.record_log(entry)

    frequency = tracker.get_frequency_by_status()
    summary = tracker.get_summary()
    assert frequency == {"200": 4, "404": 2}
    assert summary["by_status"] == frequency
    assert summary["total_requests"] == sum(frequency.values()) == 6
    assert summary["endpoints_by_status"] == {
        "200": ["/api/alat", "/docs", "/health"],
        "404": ["/api/alat/999"],
    }
    assert summary["unique_ips"] == 4

    tracker.clear()
    assert tracker.get_summary()["total_requests"] == 0


def test_middleware_records_http_requests_and_summary_excludes_itself(client):
    tracker = dependencies.get_log_tracker()
    tracker.clear()

    assert client.get("/health").status_code == 200
    assert client.get("/api/alat").status_code == 200
    assert client.get("/api/alat?filter=laptop").status_code == 200
    assert client.get("/docs").status_code == 200
    assert client.get("/api/alat/999").status_code == 404
    assert client.get("/static/missing.css").status_code == 404

    response = client.get("/api/logs/summary")
    assert response.status_code == 200
    data = response.json()
    assert set(data) == {
        "total_requests",
        "by_status",
        "endpoints_by_status",
        "unique_ips",
    }
    assert data["total_requests"] == 6
    assert data["by_status"] == {"200": 4, "404": 2}
    assert data["endpoints_by_status"] == {
        "200": ["/api/alat", "/docs", "/health"],
        "404": ["/api/alat/999", "/static/missing.css"],
    }
    assert data["unique_ips"] == 1
    assert data["total_requests"] == sum(data["by_status"].values())

    second = client.get("/api/logs/summary").json()
    assert second["total_requests"] == 7
    assert second["by_status"]["200"] == 5
    assert "/api/logs/summary" in second["endpoints_by_status"]["200"]


def test_summary_immediately_after_clear_is_empty_then_counts_previous_summary(client):
    tracker = dependencies.get_log_tracker()
    tracker.clear()

    first = client.get("/api/logs/summary")
    assert first.status_code == 200
    assert first.json() == {
        "total_requests": 0,
        "by_status": {},
        "endpoints_by_status": {},
        "unique_ips": 0,
    }

    second = client.get("/api/logs/summary").json()
    assert second == {
        "total_requests": 1,
        "by_status": {"200": 1},
        "endpoints_by_status": {"200": ["/api/logs/summary"]},
        "unique_ips": 1,
    }


def test_middleware_logs_503_responses(client, monkeypatch, tmp_path):
    tracker = dependencies.get_log_tracker()
    tracker.clear()
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path))

    response = client.get("/health")
    assert response.status_code == 503

    # Restore the real test database so the admin-authenticated summary can load.
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path / "test.db"))
    data = client.get("/api/logs/summary").json()
    assert data["total_requests"] == 1
    assert data["by_status"] == {"503": 1}
    assert data["endpoints_by_status"] == {"503": ["/health"]}


def test_websocket_connections_are_not_logged(client):
    tracker = dependencies.get_log_tracker()
    tracker.clear()
    token = client.headers["Authorization"].split(" ", 1)[1]

    with client.websocket_connect(f"/ws?token={token}") as websocket:
        assert websocket.receive_json()["type"] == "welcome"
        assert websocket.receive_json()["type"] == "online"
        data = client.get("/api/logs/summary").json()
        assert data["total_requests"] == 0
        assert data["by_status"] == {}
