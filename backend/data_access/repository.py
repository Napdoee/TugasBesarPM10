"""SQLite repository implementing the lab data-access contract."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.data_access.database import Database
from backend.data_access.interfaces import ILabRepository
from backend.data_access.schema import initialize_schema
from backend.exceptions import (
    InsufficientStockError,
    ToolInUseError,
    ToolNotFoundError,
)

_ALAT_COLUMNS = "id, nama, kategori, stok_total, stok_tersedia, deskripsi"
_PEMINJAMAN_COLUMNS = (
    "id, nim, nama, ruang_lab, tanggal, jam_ke, alat_id, jumlah, keperluan, "
    "status, token, created_at"
)


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


class SqliteLabRepository(ILabRepository):
    """Data access layer backed by a local SQLite file."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def initialize(self) -> None:
        with self._database.transaction() as conn:
            initialize_schema(conn)

    def ping(self) -> bool:
        with self._database.connection() as conn:
            row = conn.execute("SELECT 1").fetchone()
        return row is not None and row[0] == 1

    def list_alat(self) -> list[dict[str, Any]]:
        with self._database.connection() as conn:
            rows = conn.execute(f"SELECT {_ALAT_COLUMNS} FROM alat ORDER BY id ASC").fetchall()
        return [dict(row) for row in rows]

    def get_alat(self, alat_id: int) -> dict[str, Any] | None:
        with self._database.connection() as conn:
            row = conn.execute(
                f"SELECT {_ALAT_COLUMNS} FROM alat WHERE id = ?", (alat_id,)
            ).fetchone()
        return _row_to_dict(row)

    def create_alat(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._database.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO alat (nama, kategori, stok_total, stok_tersedia, deskripsi) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    data["nama"],
                    data["kategori"],
                    data["stok_total"],
                    data["stok_tersedia"],
                    data.get("deskripsi", ""),
                ),
            )
            row = conn.execute(
                f"SELECT {_ALAT_COLUMNS} FROM alat WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return dict(row)

    def update_alat(self, alat_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        with self._database.transaction() as conn:
            cur = conn.execute(
                "UPDATE alat SET nama = ?, kategori = ?, stok_total = ?, "
                "stok_tersedia = ?, deskripsi = ? WHERE id = ?",
                (
                    data["nama"],
                    data["kategori"],
                    data["stok_total"],
                    data["stok_tersedia"],
                    data.get("deskripsi", ""),
                    alat_id,
                ),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                f"SELECT {_ALAT_COLUMNS} FROM alat WHERE id = ?", (alat_id,)
            ).fetchone()
        return _row_to_dict(row)

    def delete_alat(self, alat_id: int) -> bool:
        try:
            with self._database.transaction() as conn:
                cur = conn.execute("DELETE FROM alat WHERE id = ?", (alat_id,))
                return cur.rowcount > 0
        except sqlite3.IntegrityError as exc:
            raise ToolInUseError() from exc

    def tool_has_loans(self, alat_id: int) -> bool:
        with self._database.connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM peminjaman WHERE alat_id = ? LIMIT 1", (alat_id,)
            ).fetchone()
        return row is not None

    def list_peminjaman(self) -> list[dict[str, Any]]:
        with self._database.connection() as conn:
            rows = conn.execute(
                f"SELECT {_PEMINJAMAN_COLUMNS} FROM peminjaman "
                "ORDER BY created_at DESC, id DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_peminjaman(self, peminjaman_id: int) -> dict[str, Any] | None:
        with self._database.connection() as conn:
            row = conn.execute(
                f"SELECT {_PEMINJAMAN_COLUMNS} FROM peminjaman WHERE id = ?",
                (peminjaman_id,),
            ).fetchone()
        return _row_to_dict(row)

    def create_peminjaman(self, record: dict[str, Any]) -> dict[str, Any]:
        with self._database.transaction() as conn:
            cur = conn.execute(
                "UPDATE alat SET stok_tersedia = stok_tersedia - ? "
                "WHERE id = ? AND stok_tersedia >= ?",
                (record["jumlah"], record["alat_id"], record["jumlah"]),
            )
            if cur.rowcount == 0:
                exists = conn.execute(
                    "SELECT 1 FROM alat WHERE id = ?", (record["alat_id"],)
                ).fetchone()
                if exists is None:
                    raise ToolNotFoundError()
                raise InsufficientStockError()
            cur = conn.execute(
                "INSERT INTO peminjaman "
                "(nim, nama, ruang_lab, tanggal, jam_ke, alat_id, jumlah, keperluan, "
                "status, token, created_at) "
                "VALUES (:nim, :nama, :ruang_lab, :tanggal, :jam_ke, :alat_id, :jumlah, "
                ":keperluan, :status, :token, :created_at)",
                record,
            )
            row = conn.execute(
                f"SELECT {_PEMINJAMAN_COLUMNS} FROM peminjaman WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
        return dict(row)

    def transition_peminjaman(
        self,
        peminjaman_id: int,
        from_status: str,
        new_status: str,
        restore_stock: bool,
    ) -> bool:
        with self._database.transaction() as conn:
            row = conn.execute(
                "SELECT alat_id, jumlah FROM peminjaman WHERE id = ?",
                (peminjaman_id,),
            ).fetchone()
            if row is None:
                return False
            cur = conn.execute(
                "UPDATE peminjaman SET status = ? WHERE id = ? AND status = ?",
                (new_status, peminjaman_id, from_status),
            )
            if cur.rowcount == 0:
                return False
            if restore_stock:
                conn.execute(
                    "UPDATE alat SET stok_tersedia = stok_tersedia + ? WHERE id = ?",
                    (row["jumlah"], row["alat_id"]),
                )
            return True

    def has_schedule_conflict(self, ruang: str, hari: str, jam: int) -> bool:
        with self._database.connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM jadwal WHERE ruang = ? AND hari = ? AND jam = ? LIMIT 1",
                (ruang, hari, jam),
            ).fetchone()
        return row is not None
