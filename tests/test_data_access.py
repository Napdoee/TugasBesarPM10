"""Tests for SQLite schema, constraints, seed, and atomic operations."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
import sqlite3

import pytest

from backend.data_access.database import Database
from backend.data_access.schema import initialize_schema
from backend.exceptions import (
    InsufficientStockError,
    InvalidStatusError,
    ToolInUseError,
)
from tests.helpers import sample_loan


def test_seed_is_exact_and_idempotent(service, tmp_path):
    alat = service.list_alat()
    assert len(alat) == 6
    assert [item["nama"] for item in alat] == [
        "Laptop ASUS VivoBook 14",
        "PC Desktop Lab",
        "Proyektor Epson EB-X06",
        "Router MikroTik RB750",
        "Arduino Uno R3",
        "Osiloskop Digital",
    ]
    assert [item["stok_total"] for item in alat] == [10, 20, 4, 6, 15, 3]
    assert all(item["stok_tersedia"] == item["stok_total"] for item in alat)
    assert alat[0]["kategori"] == "Laptop"
    assert alat[0]["deskripsi"] == "Laptop untuk praktikum pemrograman."
    assert alat[0]["gambar_url"] == "/images/laptop.svg"
    assert all(item["gambar_url"].startswith("/images/") for item in alat)

    db = Database(tmp_path / "service.db")
    with db.transaction() as conn:
        initialize_schema(conn)
    with db.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM alat").fetchone()[0] == 6
        assert conn.execute("SELECT COUNT(*) FROM jadwal").fetchone()[0] == 3
        rows = conn.execute(
            "SELECT matkul, ruang, hari, jam FROM jadwal ORDER BY id"
        ).fetchall()
    assert [tuple(row) for row in rows] == [
        ("Pemrograman Lanjut", "LAB_A", "Senin", 1),
        ("Basis Data", "LAB_B", "Selasa", 3),
        ("Jaringan Komputer", "LAB_C", "Rabu", 5),
    ]


def test_foreign_keys_enabled_columns_and_check_constraints(service, tmp_path):
    db = Database(tmp_path / "service.db")
    with db.connection() as conn:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(alat)")}
        assert columns == {
            "id",
            "nama",
            "kategori",
            "stok_total",
            "stok_tersedia",
            "deskripsi",
            "gambar_url",
        }
        loan_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(peminjaman)")
        }
        assert {"akun_id", "nama_kelas"} <= loan_columns
        akun_columns = {row["name"] for row in conn.execute("PRAGMA table_info(akun)")}
        assert akun_columns == {
            "id",
            "username",
            "password_hash",
            "role",
            "nama_kelas",
            "created_at",
        }
        feedback_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(umpan_balik)")
        }
        assert feedback_columns == {
            "id",
            "alat_id",
            "akun_id",
            "nama_kelas",
            "kondisi",
            "pesan",
            "status",
            "created_at",
        }
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO alat (nama, kategori, stok_total, stok_tersedia, deskripsi) "
                "VALUES ('Rusak', 'X', -1, 0, '')"
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO alat (nama, kategori, stok_total, stok_tersedia, deskripsi) "
                "VALUES ('Rusak', 'X', 2, 3, '')"
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO peminjaman (nim, nama, ruang_lab, tanggal, jam_ke, "
                "alat_id, jumlah, keperluan, status, token, created_at) "
                "VALUES ('2410000001', 'Budi', 'LAB_A', ?, 9, 1, 1, 'Tugas', "
                "'menunggu', 'tok-invalid', ?)",
                (date.today().isoformat(), "2026-01-01T00:00:00+00:00"),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO peminjaman (nim, nama, ruang_lab, tanggal, jam_ke, "
                "alat_id, jumlah, keperluan, status, token, created_at) "
                "VALUES ('2410000001', 'Budi', 'LAB_A', ?, 2, 1, 0, 'Tugas', "
                "'menunggu', 'tok-invalid2', ?)",
                (date.today().isoformat(), "2026-01-01T00:00:00+00:00"),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO peminjaman (nim, nama, ruang_lab, tanggal, jam_ke, "
                "alat_id, jumlah, keperluan, status, token, created_at) "
                "VALUES ('2410000001', 'Budi', 'LAB_A', ?, 2, 999, 1, 'Tugas', "
                "'menunggu', 'tok-invalid3', ?)",
                (date.today().isoformat(), "2026-01-01T00:00:00+00:00"),
            )


def test_foreign_key_restrict_blocks_direct_delete(service, tmp_path):
    service.create_peminjaman(sample_loan())
    db = Database(tmp_path / "service.db")
    with db.connection() as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM alat WHERE id = 1")


def test_delete_tool_with_loans_raises_tool_in_use(service):
    loan = service.create_peminjaman(sample_loan())
    with pytest.raises(ToolInUseError):
        service.delete_alat(1)
    service.change_status(loan["id"], "ditolak")
    with pytest.raises(ToolInUseError):
        service.delete_alat(1)


def test_concurrent_loans_on_last_item_only_one_succeeds(service):
    alat = service.create_alat(
        {
            "nama": "Kamera Terakhir",
            "kategori": "Kamera",
            "stok_total": 1,
            "deskripsi": "",
        }
    )
    workers = 6
    barrier = Barrier(workers)

    def attempt(index: int):
        barrier.wait()
        try:
            loan = service.create_peminjaman(
                sample_loan(
                    nim=f"24100000{index:02d}",
                    nama=f"Mahasiswa {index}",
                    alat_id=alat["id"],
                    jumlah=1,
                )
            )
            return ("ok", loan)
        except InsufficientStockError as exc:
            return ("stock", exc)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        outcomes = list(pool.map(attempt, range(workers)))

    successes = [item for item in outcomes if item[0] == "ok"]
    failures = [item for item in outcomes if item[0] == "stock"]
    assert len(successes) == 1
    assert len(failures) == workers - 1
    assert service.get_alat(alat["id"])["stok_tersedia"] == 0
    loans = [loan for loan in service.list_peminjaman() if loan["alat_id"] == alat["id"]]
    assert len(loans) == 1


def test_double_return_restores_stock_exactly_once(service):
    loan = service.create_peminjaman(sample_loan(jumlah=2))
    assert service.get_alat(1)["stok_tersedia"] == 8
    service.change_status(loan["id"], "disetujui")
    assert service.get_alat(1)["stok_tersedia"] == 8
    returned = service.change_status(loan["id"], "dikembalikan")
    assert returned["status"] == "dikembalikan"
    assert service.get_alat(1)["stok_tersedia"] == 10
    with pytest.raises(InvalidStatusError):
        service.change_status(loan["id"], "dikembalikan")
    assert service.get_alat(1)["stok_tersedia"] == 10


def test_concurrent_returns_restore_stock_exactly_once(service):
    loan = service.create_peminjaman(sample_loan(jumlah=3))
    service.change_status(loan["id"], "disetujui")
    barrier = Barrier(2)

    def do_return(_: int) -> str:
        barrier.wait()
        try:
            service.change_status(loan["id"], "dikembalikan")
            return "ok"
        except InvalidStatusError:
            return "invalid"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(do_return, range(2)))

    assert sorted(results) == ["invalid", "ok"]
    assert service.get_alat(1)["stok_tersedia"] == 10
