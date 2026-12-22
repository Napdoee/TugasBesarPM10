"""Shared fixtures for Person A backend tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from backend import dependencies
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setattr(dependencies, "AI_LOG_PATH", tmp_path / "logs" / "application.json")
    app.dependency_overrides.clear()
    tracker = dependencies.get_log_tracker()
    clear = getattr(tracker, "clear", None)
    if callable(clear):
        clear()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path / "service.db"))
    monkeypatch.setenv("DATABASE_URL", "")
    return dependencies.get_lab_service()
