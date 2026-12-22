"""Application wiring for Person A services and Person B consumers."""

from backend.audit_log.interfaces import ILogTracker
from backend.audit_log.stub import StubLogTracker
from backend.business_logic.interfaces import LabService
from backend.business_logic.stub import StubLabService


def get_lab_service() -> LabService:
    """Return the active lab service implementation."""
    return StubLabService()


def get_log_tracker() -> ILogTracker:
    """Return the active activity log tracker implementation."""
    return StubLogTracker()
