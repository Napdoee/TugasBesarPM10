"""Application wiring for Person A services and Person B consumers."""

from __future__ import annotations

from backend.ai_evaluator.mock import MockAIEvaluator
from backend.audit_log.interfaces import ILogTracker
from backend.audit_log.tracker import MemoryLogTracker
from backend.business_logic.interfaces import LabService
from backend.business_logic.service import LabServiceImpl
from backend.config import ROOT_DIR, load_settings
from backend.data_access.database import create_database
from backend.data_access.repository import LabRepository
from backend.retry_fallback.resilient import RetryFallbackEvaluator
from backend.websocket.manager import ConnectionManager

AI_LOG_PATH = ROOT_DIR / "logs" / "application.json"

_manager: ConnectionManager | None = None
_tracker = MemoryLogTracker()


def get_lab_service() -> LabService:
    """Build the database-backed lab service for the current settings."""
    settings = load_settings()
    database = create_database(settings.database_url, settings.lab_db_path)
    repository = LabRepository(database)
    repository.initialize()
    evaluator = RetryFallbackEvaluator(
        MockAIEvaluator(), log_path=AI_LOG_PATH
    )
    return LabServiceImpl(repository=repository, evaluator=evaluator)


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
