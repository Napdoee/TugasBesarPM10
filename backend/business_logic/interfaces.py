"""Abstract service contract for laboratory operations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class LabService(ABC):
    """Business rules for tools and loans. Returned records are dicts."""

    @abstractmethod
    def ping(self) -> bool:
        """Return whether the backing database is reachable."""

    @abstractmethod
    def list_alat(self) -> list[dict[str, Any]]:
        """Return all tools."""

    @abstractmethod
    def get_alat(self, alat_id: int) -> dict[str, Any]:
        """Return one tool by id."""

    @abstractmethod
    def create_alat(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create a tool."""

    @abstractmethod
    def update_alat(self, alat_id: int, data: dict[str, Any]) -> dict[str, Any]:
        """Update a tool."""

    @abstractmethod
    def delete_alat(self, alat_id: int) -> None:
        """Delete a tool."""

    @abstractmethod
    def list_peminjaman(self) -> list[dict[str, Any]]:
        """Return all loans, newest first."""

    @abstractmethod
    def get_peminjaman(self, peminjaman_id: int) -> dict[str, Any]:
        """Return one loan by id."""

    @abstractmethod
    def create_peminjaman(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create a loan."""

    @abstractmethod
    def change_status(self, peminjaman_id: int, new_status: str) -> dict[str, Any]:
        """Apply a loan status transition."""

    @abstractmethod
    def evaluate(self, peminjaman_id: int) -> dict[str, Any]:
        """Return a grading summary for a loan."""
