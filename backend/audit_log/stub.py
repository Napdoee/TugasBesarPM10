"""Phase 0 stub for ILogTracker; real implementation lands in feat/audit-log."""

from typing import Any

from backend.audit_log.interfaces import ILogTracker


class StubLogTracker(ILogTracker):
    """Placeholder until the Counter-based tracker replaces it."""

    def record_log(self, entry: object) -> None:
        raise NotImplementedError

    def get_frequency_by_status(self) -> dict[str, int]:
        raise NotImplementedError

    def get_summary(self) -> dict[str, Any]:
        raise NotImplementedError
