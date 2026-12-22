"""Phase 0 stub for LabService: list methods return sample records."""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import uuid4

from backend.business_logic.interfaces import LabService
from backend.utils import utc_now_iso


class StubLabService(LabService):
    """Placeholder kept for compatibility; real service replaces it."""

    def ping(self) -> bool:
        return True

    def list_alat(self) -> list[dict[str, Any]]:
        return [
            {
                "id": 1,
                "nama": "Laptop ASUS VivoBook 14",
                "kategori": "Laptop",
                "stok_total": 10,
                "stok_tersedia": 10,
                "deskripsi": "Laptop untuk praktikum pemrograman.",
            },
            {
                "id": 2,
                "nama": "PC Desktop Lab",
                "kategori": "Komputer",
                "stok_total": 20,
                "stok_tersedia": 20,
                "deskripsi": "Komputer desktop untuk praktikum.",
            },
        ]

    def list_peminjaman(self) -> list[dict[str, Any]]:
        return [
            {
                "id": 1,
                "nim": "2410000001",
                "nama": "Contoh Mahasiswa",
                "ruang_lab": "LAB_A",
                "tanggal": date.today().isoformat(),
                "jam_ke": 1,
                "alat_id": 1,
                "jumlah": 1,
                "keperluan": "Praktikum pemrograman",
                "status": "menunggu",
                "token": uuid4().hex,
                "created_at": utc_now_iso(),
            }
        ]

    def get_alat(self, alat_id: int) -> dict[str, Any]:
        raise NotImplementedError

    def create_alat(self, data: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    def update_alat(self, alat_id: int, data: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    def delete_alat(self, alat_id: int) -> None:
        raise NotImplementedError

    def get_peminjaman(self, peminjaman_id: int) -> dict[str, Any]:
        raise NotImplementedError

    def create_peminjaman(self, data: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    def change_status(self, peminjaman_id: int, new_status: str) -> dict[str, Any]:
        raise NotImplementedError

    def evaluate(self, peminjaman_id: int) -> dict[str, Any]:
        raise NotImplementedError
