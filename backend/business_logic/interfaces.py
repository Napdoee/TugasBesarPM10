"""Abstract service contracts for laboratory operations and accounts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class LabService(ABC):
    """Business rules for tools, loans, feedback, and evaluation."""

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
    def list_peminjaman_by_akun(self, akun_id: int) -> list[dict[str, Any]]:
        """Return loans created by one account, newest first."""

    @abstractmethod
    def get_peminjaman(self, peminjaman_id: int) -> dict[str, Any]:
        """Return one loan by id."""

    @abstractmethod
    def create_peminjaman(
        self, data: dict[str, Any], akun: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Create a loan for an account when given."""

    @abstractmethod
    def change_status(self, peminjaman_id: int, new_status: str) -> dict[str, Any]:
        """Apply a loan status transition."""

    @abstractmethod
    def evaluate(self, peminjaman_id: int) -> dict[str, Any]:
        """Return a grading summary for a loan."""

    @abstractmethod
    def create_umpan_balik(
        self,
        alat_id: int,
        data: dict[str, Any],
        akun: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Store user feedback about a tool condition."""

    @abstractmethod
    def list_umpan_balik(self) -> list[dict[str, Any]]:
        """Return all feedback, newest first."""

    @abstractmethod
    def change_umpan_balik_status(
        self, feedback_id: int, new_status: str
    ) -> dict[str, Any]:
        """Mark feedback as handled or new."""


class IAuthService(ABC):
    """Business rules for login and class-account management."""

    @abstractmethod
    def login(self, username: str, password: str) -> dict[str, Any]:
        """Validate credentials and return token plus public user."""

    @abstractmethod
    def authenticate(self, token: str) -> dict[str, Any]:
        """Resolve a bearer token to a public user or raise."""

    @abstractmethod
    def list_akun(self) -> list[dict[str, Any]]:
        """List all accounts without password hashes."""

    @abstractmethod
    def create_akun(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create a shared class account."""

    @abstractmethod
    def reset_password(self, akun_id: int, password: str) -> dict[str, Any]:
        """Replace a class account password."""

    @abstractmethod
    def delete_akun(self, akun_id: int) -> None:
        """Delete a class account."""
