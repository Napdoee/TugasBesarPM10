"""SQL repository for SQLite and PostgreSQL (Supabase-compatible)."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.data_access.database import Database, PostgresDatabase
from backend.data_access.interfaces import IAuthRepository, ILabRepository
from backend.data_access.schema import initialize_schema
from backend.exceptions import (
    DuplicateAccountError,
    InsufficientStockError,
    ToolInUseError,
    ToolNotFoundError,
)
from backend.security import hash_password
from backend.utils import utc_now_iso

_ALAT_COLUMNS = (
    "id, nama, kategori, stok_total, stok_tersedia, deskripsi, gambar_url"
)
_PEMINJAMAN_COLUMNS = (
    "id, nim, nama, ruang_lab, tanggal, jam_ke, alat_id, akun_id, nama_kelas, "
    "jumlah, keperluan, status, token, created_at"
)
_AKUN_PUBLIC_COLUMNS = "id, username, role, nama_kelas, created_at"
_FEEDBACK_COLUMNS = (
    "u.id, u.alat_id, a.nama AS alat_nama, a.gambar_url, u.akun_id, "
    "u.nama_kelas, u.kondisi, u.pesan, u.status, u.created_at"
)


def _row_to_dict(row: Any) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def _is_integrity_error(exc: BaseException) -> bool:
    if isinstance(exc, sqlite3.IntegrityError):
        return True
    try:
        import psycopg
    except Exception:
        return False
    return isinstance(exc, psycopg.IntegrityError)


class LabRepository(ILabRepository, IAuthRepository):
    """Data access layer backed by SQLite or PostgreSQL."""

    def __init__(
        self,
        database: Database | PostgresDatabase,
        admin_username: str = "admin",
        admin_password: str = "admin123",
    ) -> None:
        self._database = database
        self._dialect = database.dialect
        self._admin_username = admin_username
        self._admin_password = admin_password

    def _sql(self, query: str) -> str:
        if self._dialect == "postgres":
            return query.replace("?", "%s")
        return query

    def _execute(self, conn: Any, query: str, params: tuple[Any, ...] = ()) -> Any:
        return conn.execute(self._sql(query), params)

    def initialize(self) -> None:
        with self._database.transaction() as conn:
            initialize_schema(conn, self._dialect)
            admin = self._execute(
                conn, "SELECT id FROM akun WHERE role = 'admin' LIMIT 1"
            ).fetchone()
            if admin is None:
                self._execute(
                    conn,
                    "INSERT INTO akun "
                    "(username, password_hash, role, nama_kelas, created_at) "
                    "VALUES (?, ?, 'admin', '', ?)",
                    (
                        self._admin_username,
                        hash_password(self._admin_password),
                        utc_now_iso(),
                    ),
                )

    def ping(self) -> bool:
        with self._database.connection() as conn:
            row = self._execute(conn, "SELECT 1 AS ok").fetchone()
        return row is not None and row["ok"] == 1

    # ------------------------------------------------------------- alat

    def list_alat(self) -> list[dict[str, Any]]:
        with self._database.connection() as conn:
            rows = self._execute(
                conn, f"SELECT {_ALAT_COLUMNS} FROM alat ORDER BY id ASC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_alat(self, alat_id: int) -> dict[str, Any] | None:
        with self._database.connection() as conn:
            row = self._execute(
                conn, f"SELECT {_ALAT_COLUMNS} FROM alat WHERE id = ?", (alat_id,)
            ).fetchone()
        return _row_to_dict(row)

    def create_alat(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._database.transaction() as conn:
            inserted = self._execute(
                conn,
                "INSERT INTO alat "
                "(nama, kategori, stok_total, stok_tersedia, deskripsi, gambar_url) "
                "VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
                (
                    data["nama"],
                    data["kategori"],
                    data["stok_total"],
                    data["stok_tersedia"],
                    data.get("deskripsi", ""),
                    data.get("gambar_url", ""),
                ),
            ).fetchone()
            row = self._execute(
                conn,
                f"SELECT {_ALAT_COLUMNS} FROM alat WHERE id = ?",
                (inserted["id"],),
            ).fetchone()
        return dict(row)

    def update_alat(self, alat_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        with self._database.transaction() as conn:
            cur = self._execute(
                conn,
                "UPDATE alat SET nama = ?, kategori = ?, stok_total = ?, "
                "stok_tersedia = ?, deskripsi = ?, gambar_url = ? WHERE id = ?",
                (
                    data["nama"],
                    data["kategori"],
                    data["stok_total"],
                    data["stok_tersedia"],
                    data.get("deskripsi", ""),
                    data.get("gambar_url", ""),
                    alat_id,
                ),
            )
            if cur.rowcount == 0:
                return None
            row = self._execute(
                conn, f"SELECT {_ALAT_COLUMNS} FROM alat WHERE id = ?", (alat_id,)
            ).fetchone()
        return _row_to_dict(row)

    def delete_alat(self, alat_id: int) -> bool:
        try:
            with self._database.transaction() as conn:
                cur = self._execute(conn, "DELETE FROM alat WHERE id = ?", (alat_id,))
                return cur.rowcount > 0
        except Exception as exc:
            if _is_integrity_error(exc):
                raise ToolInUseError() from exc
            raise

    def tool_has_loans(self, alat_id: int) -> bool:
        with self._database.connection() as conn:
            row = self._execute(
                conn,
                "SELECT 1 AS found FROM peminjaman WHERE alat_id = ? LIMIT 1",
                (alat_id,),
            ).fetchone()
        return row is not None

    # -------------------------------------------------------- peminjaman

    def list_peminjaman(self) -> list[dict[str, Any]]:
        with self._database.connection() as conn:
            rows = self._execute(
                conn,
                f"SELECT {_PEMINJAMAN_COLUMNS} FROM peminjaman "
                "ORDER BY created_at DESC, id DESC",
            ).fetchall()
        return [dict(row) for row in rows]

    def list_peminjaman_by_akun(self, akun_id: int) -> list[dict[str, Any]]:
        with self._database.connection() as conn:
            rows = self._execute(
                conn,
                f"SELECT {_PEMINJAMAN_COLUMNS} FROM peminjaman "
                "WHERE akun_id = ? ORDER BY created_at DESC, id DESC",
                (akun_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_peminjaman(self, peminjaman_id: int) -> dict[str, Any] | None:
        with self._database.connection() as conn:
            row = self._execute(
                conn,
                f"SELECT {_PEMINJAMAN_COLUMNS} FROM peminjaman WHERE id = ?",
                (peminjaman_id,),
            ).fetchone()
        return _row_to_dict(row)

    def create_peminjaman(self, record: dict[str, Any]) -> dict[str, Any]:
        with self._database.transaction() as conn:
            cur = self._execute(
                conn,
                "UPDATE alat SET stok_tersedia = stok_tersedia - ? "
                "WHERE id = ? AND stok_tersedia >= ?",
                (record["jumlah"], record["alat_id"], record["jumlah"]),
            )
            if cur.rowcount == 0:
                exists = self._execute(
                    conn, "SELECT 1 AS found FROM alat WHERE id = ?", (record["alat_id"],)
                ).fetchone()
                if exists is None:
                    raise ToolNotFoundError()
                raise InsufficientStockError()
            inserted = self._execute(
                conn,
                "INSERT INTO peminjaman "
                "(nim, nama, ruang_lab, tanggal, jam_ke, alat_id, akun_id, "
                "nama_kelas, jumlah, keperluan, status, token, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                (
                    record["nim"],
                    record["nama"],
                    record["ruang_lab"],
                    record["tanggal"],
                    record["jam_ke"],
                    record["alat_id"],
                    record.get("akun_id"),
                    record.get("nama_kelas", ""),
                    record["jumlah"],
                    record["keperluan"],
                    record["status"],
                    record["token"],
                    record["created_at"],
                ),
            ).fetchone()
            row = self._execute(
                conn,
                f"SELECT {_PEMINJAMAN_COLUMNS} FROM peminjaman WHERE id = ?",
                (inserted["id"],),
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
            row = self._execute(
                conn,
                "SELECT alat_id, jumlah FROM peminjaman WHERE id = ?",
                (peminjaman_id,),
            ).fetchone()
            if row is None:
                return False
            cur = self._execute(
                conn,
                "UPDATE peminjaman SET status = ? WHERE id = ? AND status = ?",
                (new_status, peminjaman_id, from_status),
            )
            if cur.rowcount == 0:
                return False
            if restore_stock:
                self._execute(
                    conn,
                    "UPDATE alat SET stok_tersedia = stok_tersedia + ? WHERE id = ?",
                    (row["jumlah"], row["alat_id"]),
                )
            return True

    def has_schedule_conflict(self, ruang: str, hari: str, jam: int) -> bool:
        with self._database.connection() as conn:
            row = self._execute(
                conn,
                "SELECT 1 AS found FROM jadwal "
                "WHERE ruang = ? AND hari = ? AND jam = ? LIMIT 1",
                (ruang, hari, jam),
            ).fetchone()
        return row is not None

    # ---------------------------------------------------- umpan balik

    def list_umpan_balik(self) -> list[dict[str, Any]]:
        with self._database.connection() as conn:
            rows = self._execute(
                conn,
                f"SELECT {_FEEDBACK_COLUMNS} FROM umpan_balik u "
                "JOIN alat a ON a.id = u.alat_id "
                "ORDER BY u.created_at DESC, u.id DESC",
            ).fetchall()
        return [dict(row) for row in rows]

    def get_umpan_balik(self, feedback_id: int) -> dict[str, Any] | None:
        with self._database.connection() as conn:
            row = self._execute(
                conn,
                f"SELECT {_FEEDBACK_COLUMNS} FROM umpan_balik u "
                "JOIN alat a ON a.id = u.alat_id WHERE u.id = ?",
                (feedback_id,),
            ).fetchone()
        return _row_to_dict(row)

    def create_umpan_balik(self, record: dict[str, Any]) -> dict[str, Any]:
        with self._database.transaction() as conn:
            inserted = self._execute(
                conn,
                "INSERT INTO umpan_balik "
                "(alat_id, akun_id, nama_kelas, kondisi, pesan, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id",
                (
                    record["alat_id"],
                    record.get("akun_id"),
                    record.get("nama_kelas", ""),
                    record["kondisi"],
                    record["pesan"],
                    record["status"],
                    record["created_at"],
                ),
            ).fetchone()
            row = self._execute(
                conn,
                f"SELECT {_FEEDBACK_COLUMNS} FROM umpan_balik u "
                "JOIN alat a ON a.id = u.alat_id WHERE u.id = ?",
                (inserted["id"],),
            ).fetchone()
        return dict(row)

    def update_umpan_balik_status(
        self, feedback_id: int, status: str
    ) -> dict[str, Any] | None:
        with self._database.transaction() as conn:
            cur = self._execute(
                conn,
                "UPDATE umpan_balik SET status = ? WHERE id = ?",
                (status, feedback_id),
            )
            if cur.rowcount == 0:
                return None
            row = self._execute(
                conn,
                f"SELECT {_FEEDBACK_COLUMNS} FROM umpan_balik u "
                "JOIN alat a ON a.id = u.alat_id WHERE u.id = ?",
                (feedback_id,),
            ).fetchone()
        return _row_to_dict(row)

    # ------------------------------------------------------------ akun

    def find_akun_by_username(self, username: str) -> dict[str, Any] | None:
        with self._database.connection() as conn:
            row = self._execute(
                conn,
                "SELECT id, username, password_hash, role, nama_kelas, created_at "
                "FROM akun WHERE lower(username) = lower(?)",
                (username,),
            ).fetchone()
        return _row_to_dict(row)

    def get_akun(self, akun_id: int) -> dict[str, Any] | None:
        with self._database.connection() as conn:
            row = self._execute(
                conn,
                "SELECT id, username, password_hash, role, nama_kelas, created_at "
                "FROM akun WHERE id = ?",
                (akun_id,),
            ).fetchone()
        return _row_to_dict(row)

    def list_akun(self) -> list[dict[str, Any]]:
        with self._database.connection() as conn:
            rows = self._execute(
                conn,
                f"SELECT {_AKUN_PUBLIC_COLUMNS} FROM akun ORDER BY id ASC",
            ).fetchall()
        return [dict(row) for row in rows]

    def create_akun(self, record: dict[str, Any]) -> dict[str, Any]:
        try:
            with self._database.transaction() as conn:
                inserted = self._execute(
                    conn,
                    "INSERT INTO akun "
                    "(username, password_hash, role, nama_kelas, created_at) "
                    "VALUES (?, ?, ?, ?, ?) RETURNING id",
                    (
                        record["username"],
                        record["password_hash"],
                        record["role"],
                        record["nama_kelas"],
                        record["created_at"],
                    ),
                ).fetchone()
                row = self._execute(
                    conn,
                    f"SELECT {_AKUN_PUBLIC_COLUMNS} FROM akun WHERE id = ?",
                    (inserted["id"],),
                ).fetchone()
        except Exception as exc:
            if _is_integrity_error(exc):
                raise DuplicateAccountError() from exc
            raise
        return dict(row)

    def update_akun_password(
        self, akun_id: int, password_hash: str
    ) -> dict[str, Any] | None:
        with self._database.transaction() as conn:
            cur = self._execute(
                conn,
                "UPDATE akun SET password_hash = ? WHERE id = ?",
                (password_hash, akun_id),
            )
            if cur.rowcount == 0:
                return None
            row = self._execute(
                conn,
                f"SELECT {_AKUN_PUBLIC_COLUMNS} FROM akun WHERE id = ?",
                (akun_id,),
            ).fetchone()
        return _row_to_dict(row)

    def delete_akun(self, akun_id: int) -> bool:
        with self._database.transaction() as conn:
            cur = self._execute(
                conn,
                "DELETE FROM akun WHERE id = ? AND role = 'kelas'",
                (akun_id,),
            )
            return cur.rowcount > 0

    def class_exists(self, nama_kelas: str, exclude_id: int | None = None) -> bool:
        with self._database.connection() as conn:
            row = self._execute(
                conn,
                "SELECT 1 AS found FROM akun WHERE role = 'kelas' "
                "AND lower(nama_kelas) = lower(?) AND id <> ? LIMIT 1",
                (nama_kelas, exclude_id or 0),
            ).fetchone()
        return row is not None


# Backwards-compatible alias from the SQLite-only implementation.
SqliteLabRepository = LabRepository
