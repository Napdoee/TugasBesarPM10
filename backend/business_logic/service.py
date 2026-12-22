"""Business rules for tools, loans, status transitions, and evaluation."""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import uuid4

from backend.ai_evaluator.interfaces import IAIEvaluator
from backend.business_logic.interfaces import LabService
from backend.data_access.interfaces import ILabRepository
from backend.exceptions import (
    InvalidStatusError,
    InvalidStockError,
    InvalidToolNameError,
    LoanNotFoundError,
    ToolInUseError,
    ToolNotFoundError,
)
from backend.utils import utc_now_iso

HARI_INDONESIA = (
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
)

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "menunggu": {"disetujui", "ditolak"},
    "disetujui": {"dikembalikan"},
    "ditolak": set(),
    "dikembalikan": set(),
}


class LabServiceImpl(LabService):
    """Implements the laboratory rules using injected collaborators."""

    def __init__(self, repository: ILabRepository, evaluator: IAIEvaluator) -> None:
        self._repository = repository
        self._evaluator = evaluator

    def ping(self) -> bool:
        try:
            return bool(self._repository.ping())
        except Exception:
            return False

    def _validate_alat_payload(self, data: dict[str, Any]) -> dict[str, Any]:
        nama = data.get("nama")
        if not isinstance(nama, str) or len(nama.strip()) < 3:
            raise InvalidToolNameError()
        kategori = data.get("kategori")
        if not isinstance(kategori, str) or len(kategori.strip()) < 1:
            raise ValueError("Kategori minimal 1 karakter.")
        stok_total = data.get("stok_total")
        if (
            not isinstance(stok_total, int)
            or isinstance(stok_total, bool)
            or stok_total < 0
        ):
            raise InvalidStockError()
        deskripsi = data.get("deskripsi")
        if deskripsi is None:
            deskripsi = ""
        if not isinstance(deskripsi, str):
            raise ValueError("Deskripsi harus berupa teks.")
        return {
            "nama": nama,
            "kategori": kategori,
            "stok_total": stok_total,
            "deskripsi": deskripsi,
        }

    def list_alat(self) -> list[dict[str, Any]]:
        return self._repository.list_alat()

    def get_alat(self, alat_id: int) -> dict[str, Any]:
        alat = self._repository.get_alat(alat_id)
        if alat is None:
            raise ToolNotFoundError()
        return alat

    def create_alat(self, data: dict[str, Any]) -> dict[str, Any]:
        payload = self._validate_alat_payload(data)
        payload["stok_tersedia"] = payload["stok_total"]
        return self._repository.create_alat(payload)

    def update_alat(self, alat_id: int, data: dict[str, Any]) -> dict[str, Any]:
        existing = self._repository.get_alat(alat_id)
        if existing is None:
            raise ToolNotFoundError()
        payload = self._validate_alat_payload(data)
        new_available = existing["stok_tersedia"] + (
            payload["stok_total"] - existing["stok_total"]
        )
        if new_available < 0 or new_available > payload["stok_total"]:
            raise InvalidStockError()
        payload["stok_tersedia"] = new_available
        updated = self._repository.update_alat(alat_id, payload)
        if updated is None:
            raise ToolNotFoundError()
        return updated

    def delete_alat(self, alat_id: int) -> None:
        existing = self._repository.get_alat(alat_id)
        if existing is None:
            raise ToolNotFoundError()
        if self._repository.tool_has_loans(alat_id):
            raise ToolInUseError()
        if not self._repository.delete_alat(alat_id):
            raise ToolNotFoundError()

    def list_peminjaman(self) -> list[dict[str, Any]]:
        return self._repository.list_peminjaman()

    def get_peminjaman(self, peminjaman_id: int) -> dict[str, Any]:
        loan = self._repository.get_peminjaman(peminjaman_id)
        if loan is None:
            raise LoanNotFoundError()
        return loan

    def create_peminjaman(self, data: dict[str, Any]) -> dict[str, Any]:
        record = {
            "nim": data["nim"],
            "nama": data["nama"],
            "ruang_lab": data["ruang_lab"],
            "tanggal": data["tanggal"],
            "jam_ke": data["jam_ke"],
            "alat_id": data["alat_id"],
            "jumlah": data["jumlah"],
            "keperluan": data["keperluan"],
            "status": "menunggu",
            "token": uuid4().hex,
            "created_at": utc_now_iso(),
        }
        return self._repository.create_peminjaman(record)

    def change_status(self, peminjaman_id: int, new_status: str) -> dict[str, Any]:
        loan = self._repository.get_peminjaman(peminjaman_id)
        if loan is None:
            raise LoanNotFoundError()
        current = loan["status"]
        if new_status not in ALLOWED_TRANSITIONS.get(current, set()):
            raise InvalidStatusError()
        restore_stock = new_status in ("ditolak", "dikembalikan")
        changed = self._repository.transition_peminjaman(
            peminjaman_id, current, new_status, restore_stock
        )
        if not changed:
            raise InvalidStatusError()
        updated = self._repository.get_peminjaman(peminjaman_id)
        if updated is None:
            raise LoanNotFoundError()
        return updated

    def evaluate(self, peminjaman_id: int) -> dict[str, Any]:
        loan = self._repository.get_peminjaman(peminjaman_id)
        if loan is None:
            raise LoanNotFoundError()
        alat = self._repository.get_alat(loan["alat_id"])
        if alat is None:
            raise ToolNotFoundError()
        weekday = date.fromisoformat(loan["tanggal"]).weekday()
        hari = HARI_INDONESIA[weekday]
        conflict = self._repository.has_schedule_conflict(
            loan["ruang_lab"], hari, loan["jam_ke"]
        )
        loan_for_eval = {**loan, "konflik_jadwal": conflict}
        summary = self._evaluator.evaluate(loan_for_eval, alat)
        if hasattr(summary, "model_dump"):
            return summary.model_dump()
        return dict(summary)
