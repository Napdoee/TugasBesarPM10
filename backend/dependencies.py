"""Application wiring for services, repositories, and WebSocket manager."""

from __future__ import annotations

import threading

from backend.ai_evaluator.mock import MockAIEvaluator
from backend.audit_log.interfaces import ILogTracker
from backend.audit_log.tracker import MemoryLogTracker
from backend.business_logic.auth_service import AuthServiceImpl
from backend.business_logic.interfaces import IAuthService, LabService
from backend.business_logic.service import LabServiceImpl
from backend.config import ROOT_DIR, Settings, load_settings
from backend.data_access.database import create_database
from backend.data_access.repository import LabRepository
from backend.retry_fallback.resilient import RetryFallbackEvaluator
from backend.websocket.manager import ConnectionManager

AI_LOG_PATH = ROOT_DIR / "logs" / "application.json"
FALLBACK_SECRET = "dev-secret-change-me"

_manager: ConnectionManager | None = None
_tracker = MemoryLogTracker()

_cache_lock = threading.Lock()
_service_cache: dict[tuple[str, ...], tuple[object, LabServiceImpl, AuthServiceImpl]] = {}


def _cache_key(settings: Settings) -> tuple[str, ...]:
    return (
        settings.database_url,
        str(settings.lab_db_path),
        settings.admin_username,
        settings.admin_password,
        settings.secret_token,
    )


def _get_services() -> tuple[LabServiceImpl, AuthServiceImpl]:
    """Build the database-backed services once per settings set."""
    settings = load_settings()
    key = _cache_key(settings)
    cached = _service_cache.get(key)
    if cached is not None:
        _, lab_service, auth_service = cached
        return lab_service, auth_service

    with _cache_lock:
        cached = _service_cache.get(key)
        if cached is not None:
            _, lab_service, auth_service = cached
            return lab_service, auth_service

        database = create_database(settings.database_url, settings.lab_db_path)
        repository = LabRepository(
            database,
            admin_username=settings.admin_username,
            admin_password=settings.admin_password,
        )
        repository.initialize()
        evaluator = RetryFallbackEvaluator(
            MockAIEvaluator(), log_path=AI_LOG_PATH
        )
        lab_service = LabServiceImpl(repository=repository, evaluator=evaluator)
        auth_service = AuthServiceImpl(
            repository=repository,
            secret_token=settings.secret_token or FALLBACK_SECRET,
        )
        _service_cache[key] = (database, lab_service, auth_service)
        return lab_service, auth_service


def get_lab_service() -> LabService:
    """Return the cached database-backed lab service for the current settings."""
    return _get_services()[0]


def get_auth_service() -> IAuthService:
    """Return the cached account service for the current settings."""
    return _get_services()[1]


def close_services() -> None:
    """Close pooled database connections and drop cached services."""
    with _cache_lock:
        entries = list(_service_cache.values())
        _service_cache.clear()
    for database, _, _ in entries:
        close = getattr(database, "close", None)
        if callable(close):
            close()


def get_log_tracker() -> ILogTracker:
    """Return the active activity log tracker implementation."""
    return _tracker


def get_connection_manager() -> ConnectionManager:
    """Return the application-wide WebSocket connection manager."""
    global _manager
    if _manager is None:
        _manager = ConnectionManager(
            lab_service_provider=get_lab_service, tick_interval=5.0
        )
    return _manager
