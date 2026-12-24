"""Shared fixtures for backend tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from backend import dependencies
from backend.main import app
from tests.helpers import (
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    TEST_SECRET,
    bearer,
    login_token,
)


def _configure_env(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SECRET_TOKEN", TEST_SECRET)
    monkeypatch.setenv("ADMIN_USERNAME", ADMIN_USERNAME)
    monkeypatch.setenv("ADMIN_PASSWORD", ADMIN_PASSWORD)
    monkeypatch.setattr(
        dependencies, "AI_LOG_PATH", tmp_path / "logs" / "application.json"
    )
    app.dependency_overrides.clear()
    tracker = dependencies.get_log_tracker()
    clear = getattr(tracker, "clear", None)
    if callable(clear):
        clear()


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Authenticated admin client backed by a fresh SQLite database."""
    _configure_env(tmp_path, monkeypatch)
    with TestClient(app) as test_client:
        token = login_token(test_client, ADMIN_USERNAME, ADMIN_PASSWORD)
        test_client.headers.update(bearer(token))
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def anon_client(tmp_path, monkeypatch):
    """Unauthenticated client sharing the same test database path."""
    _configure_env(tmp_path, monkeypatch)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.setenv("LAB_DB_PATH", str(tmp_path / "service.db"))
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SECRET_TOKEN", TEST_SECRET)
    monkeypatch.setenv("ADMIN_USERNAME", ADMIN_USERNAME)
    monkeypatch.setenv("ADMIN_PASSWORD", ADMIN_PASSWORD)
    return dependencies.get_lab_service()
