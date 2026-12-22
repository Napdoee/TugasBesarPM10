"""Abstract contract for the in-memory activity log tracker."""

from abc import ABC, abstractmethod
from typing import Any


class ILogTracker(ABC):
    """Record requests and report activity statistics."""

    @abstractmethod
    def record_log(self, entry: object) -> None:
        """Record one log entry."""

    @abstractmethod
    def get_frequency_by_status(self) -> dict[str, int]:
        """Return request counts keyed by status code."""

    @abstractmethod
    def get_summary(self) -> dict[str, Any]:
        """Return the aggregated activity summary."""
