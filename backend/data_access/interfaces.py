"""Abstract data-access contracts for tools, loans, accounts, and feedback."""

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
    def list_peminjaman_by_akun(self, akun_id: int) -> list[dict[str, Any]]:
        """Return loans created by one account, newest first."""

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

    @abstractmethod
    def list_umpan_balik(self) -> list[dict[str, Any]]:
        """Return all user feedback newest first."""

    @abstractmethod
    def get_umpan_balik(self, feedback_id: int) -> dict[str, Any] | None:
        """Return one feedback record or None."""

    @abstractmethod
    def create_umpan_balik(self, record: dict[str, Any]) -> dict[str, Any]:
        """Insert user feedback and return it."""

    @abstractmethod
    def update_umpan_balik_status(
        self, feedback_id: int, status: str
    ) -> dict[str, Any] | None:
        """Update feedback follow-up status and return the record."""


class IAuthRepository(ABC):
    """Persistence operations for accounts used by authentication."""

    @abstractmethod
    def initialize(self) -> None:
        """Create schema and seed the default admin account."""

    @abstractmethod
    def find_akun_by_username(self, username: str) -> dict[str, Any] | None:
        """Return an account including its password hash or None."""

    @abstractmethod
    def get_akun(self, akun_id: int) -> dict[str, Any] | None:
        """Return an account including its password hash or None."""

    @abstractmethod
    def list_akun(self) -> list[dict[str, Any]]:
        """Return all accounts without password hashes."""

    @abstractmethod
    def create_akun(self, record: dict[str, Any]) -> dict[str, Any]:
        """Insert an account and return it without the password hash."""

    @abstractmethod
    def update_akun_password(
        self, akun_id: int, password_hash: str
    ) -> dict[str, Any] | None:
        """Replace an account password hash and return the account."""

    @abstractmethod
    def delete_akun(self, akun_id: int) -> bool:
        """Delete a class account."""

    @abstractmethod
    def class_exists(self, nama_kelas: str, exclude_id: int | None = None) -> bool:
        """Return whether another class account already uses the class name."""
