"""Abstract data-access contract for the lab repository."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ILabRepository(ABC):
    """Persistence operations used by the business logic layer."""

    @abstractmethod
    def initialize(self) -> None:
        """Create schema and seed empty tables."""

    @abstractmethod
    def ping(self) -> bool:
        """Check database connectivity."""

    @abstractmethod
    def list_alat(self) -> list[dict[str, Any]]:
        """Return all tools."""

    @abstractmethod
    def get_alat(self, alat_id: int) -> dict[str, Any] | None:
        """Return one tool or None."""

    @abstractmethod
    def create_alat(self, data: dict[str, Any]) -> dict[str, Any]:
        """Insert a tool and return it."""

    @abstractmethod
    def update_alat(self, alat_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        """Update a tool and return it, or None if missing."""

    @abstractmethod
    def delete_alat(self, alat_id: int) -> bool:
        """Delete a tool; raise ToolInUseError when loans reference it."""

    @abstractmethod
    def tool_has_loans(self, alat_id: int) -> bool:
        """Return whether any loan references the tool."""

    @abstractmethod
    def list_peminjaman(self) -> list[dict[str, Any]]:
        """Return all loans newest first."""

    @abstractmethod
    def get_peminjaman(self, peminjaman_id: int) -> dict[str, Any] | None:
        """Return one loan or None."""

    @abstractmethod
    def create_peminjaman(self, record: dict[str, Any]) -> dict[str, Any]:
        """Atomically reserve stock and insert a loan."""

    @abstractmethod
    def transition_peminjaman(
        self,
        peminjaman_id: int,
        from_status: str,
        new_status: str,
        restore_stock: bool,
    ) -> bool:
        """Atomically change status and optionally restore stock."""

    @abstractmethod
    def has_schedule_conflict(self, ruang: str, hari: str, jam: int) -> bool:
        """Return whether a class schedule matches room, day, and period."""
