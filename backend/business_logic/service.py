"""Business rules for tools, loans, status transitions, feedback, and evaluation."""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import uuid4

from backend.ai_evaluator.interfaces import IAIEvaluator
from backend.business_logic.interfaces import LabService
from backend.data_access.interfaces import ILabRepository
from backend.exceptions import (
    FeedbackNotFoundError,
    InvalidFeedbackError,
    InvalidStatusError,
    InvalidStockError,
    InvalidToolNameError,
    LoanNotFoundError,
    ToolInUseError,
    ToolNotFoundError,
)
from backend.utils import utc_now_iso

DEFAULT_GAMBAR_URL = "/images/placeholder.svg"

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

KONDISI_VALID = ("baik", "rusak", "error")
STATUS_FEEDBACK_VALID = ("baru", "ditangani")


def _normalize_gambar_url(raw: Any) -> str:
    value = str(raw or "").strip()
    if not value:
        return DEFAULT_GAMBAR_URL
    if value.startswith("images/"):
        value = "/" + value
    if value.startswith("/") or value.startswith("http://") or value.startswith("https://"):
        return value
    return DEFAULT_GAMBAR_URL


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

    def _validate_alat_payload(
        self, data: dict[str, Any], default_gambar: str = DEFAULT_GAMBAR_URL
    ) -> dict[str, Any]:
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
        gambar_url = data.get("gambar_url")
        if gambar_url is None or str(gambar_url).strip() == "":
            gambar_url = default_gambar
        return {
            "nama": nama.strip(),
            "kategori": kategori.strip(),
            "stok_total": stok_total,
            "deskripsi": deskripsi,
            "gambar_url": _normalize_gambar_url(gambar_url),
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
        payload = self._validate_alat_payload(
            data, default_gambar=existing.get("gambar_url") or DEFAULT_GAMBAR_URL
        )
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

    def list_peminjaman_by_akun(self, akun_id: int) -> list[dict[str, Any]]:
        return self._repository.list_peminjaman_by_akun(akun_id)

    def get_peminjaman(self, peminjaman_id: int) -> dict[str, Any]:
        loan = self._repository.get_peminjaman(peminjaman_id)
        if loan is None:
            raise LoanNotFoundError()
        return loan

    def create_peminjaman(
        self, data: dict[str, Any], akun: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        record = {
            "nim": data["nim"],
            "nama": data["nama"],
            "ruang_lab": data["ruang_lab"],
            "tanggal": data["tanggal"],
            "jam_ke": data["jam_ke"],
            "alat_id": data["alat_id"],
            "akun_id": akun.get("id") if akun else None,
            "nama_kelas": str(akun.get("nama_kelas") or "") if akun else "",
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

    def create_umpan_balik(
        self,
        alat_id: int,
        data: dict[str, Any],
        akun: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self._repository.get_alat(alat_id) is None:
            raise ToolNotFoundError()
        kondisi = data.get("kondisi")
        if kondisi not in KONDISI_VALID:
            raise InvalidFeedbackError(
                "Kondisi harus salah satu dari: baik, rusak, error."
            )
        pesan = str(data.get("pesan") or "").strip()
        if len(pesan) < 3:
            raise InvalidFeedbackError("Pesan umpan balik minimal 3 karakter.")
        record = {
            "alat_id": alat_id,
            "akun_id": akun.get("id") if akun else None,
            "nama_kelas": str(akun.get("nama_kelas") or "") if akun else "",
            "kondisi": kondisi,
            "pesan": pesan,
            "status": "baru",
            "created_at": utc_now_iso(),
        }
        return self._repository.create_umpan_balik(record)

    def list_umpan_balik(self) -> list[dict[str, Any]]:
        return self._repository.list_umpan_balik()

    def change_umpan_balik_status(
        self, feedback_id: int, new_status: str
    ) -> dict[str, Any]:
        if new_status not in STATUS_FEEDBACK_VALID:
            raise InvalidFeedbackError(
                "Status umpan balik harus baru atau ditangani."
            )
        updated = self._repository.update_umpan_balik_status(feedback_id, new_status)
        if updated is None:
            raise FeedbackNotFoundError()
        return updated
